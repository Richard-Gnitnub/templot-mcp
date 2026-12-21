"""Exercise the desktop transport without Docker, Wine or a real program."""

import hashlib
import io
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import templot_desktop as worker
import templot_docker as docker
import templot_mcp as mcp

IMAGE = "sha256:" + "a" * 64
SESSION = "b" * 32
PROGRAM = bytes(range(256)) * 1024
DIGEST = hashlib.sha256(PROGRAM).hexdigest()


class ContainerTest(unittest.TestCase):
    def test_build_only_sends_worker_files(self):
        def build(command, **kwargs):
            folder = Path(command[-1])
            self.assertEqual(
                {f.name for f in folder.iterdir()},
                {"Dockerfile", "templot_desktop.py", "templot_inspect.c"},
            )
            self.assertIn("linux/amd64", command)
            return subprocess.CompletedProcess(command, 0)

        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch.object(docker, "_image_id", return_value=IMAGE),
            patch("subprocess.run", side_effect=build),
        ):
            self.assertEqual(docker.build(), "docker:" + IMAGE)

    def test_container_has_no_host_mounts_or_network(self):
        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch.object(docker, "_image_id", return_value=IMAGE),
            patch.dict(
                os.environ, DOCKER_HOST="tcp://example.invalid", DOCKER_CONTEXT="remote"
            ),
        ):
            command = docker.command("docker:" + IMAGE, DIGEST, len(PROGRAM), SESSION)
            for option in (
                "--network=none",
                "--log-driver=none",
                "--env=HTTP_PROXY=",
                "--env=https_proxy=",
                "--label=templot.session=" + SESSION,
                "--read-only",
                "--cap-drop=ALL",
                "--user=10001",
                "--rm",
                "--pull=never",
                "--platform=linux/amd64",
            ):
                self.assertIn(option, command)
            for flag in ("--mount", "--volume", "-v", "--privileged", "--env-file"):
                self.assertFalse(any(arg.split("=")[0] == flag for arg in command))
            self.assertEqual(command[-3:], [IMAGE, DIGEST, str(len(PROGRAM))])
            self.assertNotIn("DOCKER_HOST", docker.environment())
            self.assertNotIn("DOCKER_CONTEXT", docker.environment())
            with self.assertRaisesRegex(ValueError, "changed"):
                docker.command(
                    "docker:sha256:" + "b" * 64, DIGEST, len(PROGRAM), SESSION
                )

    def test_binary_pipe_then_json(self):
        # This real subprocess also exercises Windows binary pipes and line endings.
        code = """
import json, sys, hashlib
data = sys.stdin.buffer.read(int(sys.argv[1]))
print(json.dumps({'digest': hashlib.sha256(data).hexdigest()}), flush=True)
for line in sys.stdin.buffer:
    print(json.dumps({'request': json.loads(line)}), flush=True)
"""
        desktop = mcp.Desktop()
        with (
            patch.object(
                mcp.config,
                "installation",
                return_value=(PROGRAM, DIGEST, "docker:" + IMAGE),
            ),
            patch.object(docker, "containers", return_value=[]),
            patch.object(
                docker,
                "command",
                return_value=[sys.executable, "-IB", "-c", code, str(len(PROGRAM))],
            ),
        ):
            try:
                self.assertEqual(desktop.call("start", {}), {"digest": DIGEST})
                self.assertEqual(
                    desktop.call("key", {"key": "Down"}),
                    {"request": ["key", {"key": "Down"}]},
                )
                with self.assertRaisesRegex(ValueError, "Already running"):
                    desktop.call("start", {})
            finally:
                desktop.stop()
            self.assertIsNone(desktop.process)

    def test_cleanup_only_removes_one_matching_container(self):
        cid = "e" * 64
        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch.object(docker, "containers", side_effect=[[cid], []]),
            patch("subprocess.run") as remove,
        ):
            docker.cleanup(SESSION)
            self.assertEqual(
                remove.call_args.args[0], ["docker", "container", "rm", "--force", cid]
            )
        for unexpected in ([cid, "a" * 64], ["invalid"]):
            with (
                patch.object(docker, "containers", return_value=unexpected),
                patch("subprocess.run") as remove,
                self.assertRaisesRegex(ValueError, "shutdown"),
            ):
                docker.cleanup(SESSION)
            remove.assert_not_called()

    def test_worker_checks_all_bytes_before_launch(self):
        for data in (PROGRAM, PROGRAM[:-1], b"!" + PROGRAM[1:]):
            with patch("sys.stdin") as stream:
                stream.buffer = io.BytesIO(data)
                if data == PROGRAM:
                    self.assertEqual(worker._program(DIGEST, len(PROGRAM)), PROGRAM)
                else:
                    with self.assertRaises(ValueError):
                        worker._program(DIGEST, len(PROGRAM))


if __name__ == "__main__":
    unittest.main()
