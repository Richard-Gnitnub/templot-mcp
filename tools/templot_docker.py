"""Build locally during setup. Send only the selected bytes to a private desktop."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
TAG = "templot-mcp-desktop:local"


def _client():
    """Select a local socket explicitly, even if the user works with remote hosts."""
    if sys.platform == "win32":
        roots = (
            Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
            / "Programs/DockerDesktop",
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Docker/Docker",
        )
        paths = [root / "resources/bin/docker.exe" for root in roots]
        host = "npipe:////./pipe/docker_engine"
    elif sys.platform == "darwin":
        paths = [
            Path("/Applications/Docker.app/Contents/Resources/bin/docker"),
            Path.home() / ".docker/bin/docker",
            Path("/usr/local/bin/docker"),
        ]
        host = "unix://" + str(Path.home() / ".docker/run/docker.sock")
    else:
        paths = [Path("/usr/bin/docker"), Path("/usr/local/bin/docker")]
        host = "unix:///var/run/docker.sock"
    for path in paths:
        if path.is_absolute() and path.is_file() and os.access(path, os.X_OK):
            return [str(path), "--host", host]
    raise ValueError("Docker not found. Install Docker Desktop or choose menu search.")


def environment():
    # Do not inherit remote daemon or builder overrides.
    return {
        k: v
        for k, v in os.environ.items()
        if not k.upper().startswith(("DOCKER_", "BUILDX_", "BUILDKIT_"))
    }


def _image_id():
    try:
        result = subprocess.run(
            [*_client(), "image", "inspect", "--format", "{{.Id}}", TAG],
            env=environment(),
            capture_output=True,
            timeout=10,
            check=True,
        )
    except subprocess.SubprocessError as error:
        raise ValueError(
            "Start Docker Desktop in Linux mode and run setup again."
        ) from error
    image = result.stdout.decode("ascii").strip()
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise ValueError("Docker did not return a valid image ID.")
    return image


def build():
    """Build only on explicit local selection, never from an MCP request."""
    with tempfile.TemporaryDirectory() as directory:
        for name in ("Dockerfile", "templot_desktop.py", "templot_inspect.c"):
            shutil.copyfile(TOOLS / name, Path(directory) / name)
        result = subprocess.run(
            [*_client(), "build", "--platform", "linux/amd64", "--tag", TAG, directory],
            env=environment(),
            check=False,
        )
        if result.returncode:
            raise ValueError(
                "Build failed. Check Docker Desktop and your connection, then repeat setup."
            )
    return "docker:" + _image_id()


def _proxy_options():
    # Docker can inject these from the user's config even in a networkless run.
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "FTP_PROXY", "NO_PROXY"):
        for key in (name, name.lower()):
            yield f"--env={key}="


def containers(session):
    """Return only full container IDs bearing this launch's random label."""
    if not re.fullmatch("[a-f0-9]{32}", session):
        raise ValueError("Invalid desktop session.")
    result = subprocess.run(
        [
            *_client(),
            "container",
            "ls",
            "--all",
            "--no-trunc",
            "--quiet",
            "--filter",
            "label=templot.session=" + session,
        ],
        env=environment(),
        capture_output=True,
        timeout=8,
        check=True,
    )
    return result.stdout.decode("ascii").splitlines()


def cleanup(session):
    """A terminated docker CLI may leave its worker running. Check the daemon."""
    message = "Could not confirm desktop shutdown. Check Containers in Docker Desktop."
    try:
        found = containers(session)
        if not found:
            return
        if len(found) != 1 or not re.fullmatch("[a-f0-9]{64}", found[0]):
            raise ValueError(message)
        # --rm can also finish between listing and removal. Recheck the label.
        subprocess.run(
            [*_client(), "container", "rm", "--force", found[0]],
            env=environment(),
            capture_output=True,
            timeout=8,
            check=False,
        )
        if containers(session):
            raise ValueError(message)
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(message) from error


def command(runner, digest, size, session):
    """Never share the host desktop, files, environment or network with Wine."""
    image = _image_id()
    if runner != "docker:" + image:
        raise ValueError("The desktop image changed. Run setup again.")
    return [
        *_client(),
        "run",
        "--interactive",
        "--label=templot.session=" + session,
        "--log-driver=none",
        *_proxy_options(),
        "--rm",
        "--init",
        "--pull=never",
        "--platform=linux/amd64",
        "--network=none",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,exec,nosuid,nodev,size=2g,mode=1777",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=256",
        "--user=10001",
        image,
        digest,
        str(size),
    ]
