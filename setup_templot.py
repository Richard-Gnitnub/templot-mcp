"""Start the Templot helper in the virtual environment beside this script."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def project_python():
    folder = ROOT / ".venv"
    if folder.is_symlink() or folder.resolve() != folder:
        raise ValueError("The .venv folder must be inside the helper folder.")
    if not folder.exists():
        try:
            import venv
        except ImportError:
            sys.exit("Python's venv module is missing. See the README for help.")
        print("Creating .venv for this helper...", flush=True)
        # Only the standard library is needed. Skip pip and package downloads.
        venv.EnvBuilder(with_pip=False, symlinks=os.name != "nt").create(str(folder))

    # Do not resolve the interpreter itself. It is usually a symlink on Unix.
    python = folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    config = (folder / "pyvenv.cfg").read_text(encoding="utf-8")
    shared = [
        value.strip().lower()
        for line in config.splitlines()
        for key, _, value in [line.partition("=")]
        if key.strip().lower() == "include-system-site-packages"
    ]
    if shared != ["false"]:
        raise ValueError("This .venv does not isolate Python packages.")
    if not python.is_file():
        raise ValueError("Python is missing from .venv.")
    return python


def main():
    if sys.version_info < (3, 10):  # noqa: UP036 - guide users of older launchers
        sys.exit("Install Python 3.10 or newer and run setup again.")
    try:
        python = project_python()
        script = ROOT / "tools" / "templot_setup.py"
        command = [python, "-IB", script, *sys.argv[1:]]
        return subprocess.run(command, check=False).returncode
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(
            f"Cannot use .venv. {error}\n"
            "Extract the ZIP into a new writable folder and run setup there."
        )
    except KeyboardInterrupt:
        sys.exit("Cancelled.")


if __name__ == "__main__":
    sys.exit(main())
