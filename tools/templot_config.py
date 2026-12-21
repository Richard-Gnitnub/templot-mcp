"""Local installation settings. Only the interactive setup writes these."""

import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

TESTED_SHA256 = "3df2cb480f828876967e5f7b5172111f5a1f1a159529c52a16456ebb627731f5"
MAX_SIZE = 64 * 1024 * 1024
SETTINGS = Path.home() / ".config/templot-mcp/settings.json"
BOTTLES = {
    "flatpak": Path.home() / ".var/app/com.usebottles.bottles/data/bottles",
    "native": Path.home() / ".local/share/bottles",
}


def _drives():
    home = Path.home()
    if sys.platform == "win32":
        yield home
        yield Path("C:/")
        return
    yield home / ".wine/drive_c"
    if sys.platform == "darwin":
        bottles = home / "Library/Application Support/CrossOver/Bottles"
        yield from sorted(bottles.glob("*/drive_c"))
    if sys.platform == "linux":
        yield home / "Templot/Templot/drive_c"
        for root in BOTTLES.values():
            yield from sorted((root / "bottles").glob("*/drive_c"))


def installations():
    """Look only in common installation folders, without scanning home."""
    for drive in _drives():
        for folder in ("TEMPLOT_DEV", "TEMPLOT5", "TEMPLOT"):
            path = drive / folder / "templot_5.exe"
            if path.is_file() and not path.is_symlink():
                yield path


def runners():
    """Only expose individual Wine distributions, never bottle prefixes."""
    for kind, root in BOTTLES.items():
        for directory in sorted((root / "runners").glob("*")):
            if (
                not directory.is_dir()
                or directory.is_symlink()
                or directory.resolve() != directory
            ):
                continue
            if all(
                (directory / "bin" / name).is_file()
                for name in ("wine64", "winegcc", "winebuild", "wineserver")
            ):
                yield f"{kind}/{directory.name}", directory


def read_exe(path):
    if not path.is_absolute() or path.name.lower() != "templot_5.exe":
        raise ValueError("Choose the full path to templot_5.exe.")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Cannot find a regular templot_5.exe file. Run setup again.")
    with path.open("rb") as source:
        data = source.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError("This executable exceeds the 64 MiB limit.")
    offset = int.from_bytes(data[60:64], "little")
    if not data.startswith(b"MZ") or data[offset : offset + 6] != b"PE\0\0\x64\x86":
        raise ValueError("Choose the 64-bit Windows version of templot_5.exe.")
    return data, hashlib.sha256(data).hexdigest()


def save(path, digest, runner):
    SETTINGS.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=SETTINGS.parent, delete=False) as out:
        json.dump({"exe": str(path), "sha256": digest, "runner": runner}, out, indent=2)
        out.write("\n")
    os.replace(out.name, SETTINGS)


def installation():
    """Recheck the complete executable before use. Return these exact bytes."""
    if not SETTINGS.is_file():
        raise ValueError("No settings yet. Run setup_templot.py first.")
    try:
        settings = json.loads(SETTINGS.read_text())
        exe, digest, runner = (settings[key] for key in ("exe", "sha256", "runner"))
        if not all(isinstance(value, str) for value in (exe, digest, runner)):
            raise ValueError
    except (KeyError, TypeError, ValueError, RecursionError) as error:
        raise ValueError("Cannot read settings. Run setup again.") from error
    if (
        runner != "menu"
        and not re.fullmatch(r"docker:sha256:[a-f0-9]{64}", runner)
        and (
            sys.platform != "linux"
            or (runner != "system" and runner not in dict(runners()))
        )
    ):
        raise ValueError("Selected desktop unavailable. Run setup again to choose one.")
    data, actual = read_exe(Path(exe))
    if actual != digest:
        raise ValueError(
            "Templot has changed. Check its source before running setup again."
        )
    return data, digest, runner
