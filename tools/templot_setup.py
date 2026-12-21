"""Set up Templot MCP, search the menus or try a temporary desktop."""

import argparse
import shlex
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
if __name__ == "__main__" and (
    sys.version_info < (3, 10)
    or sys.prefix == sys.base_prefix
    or Path(sys.prefix).resolve() != TOOLS.parent / ".venv"
):
    sys.exit("Cannot use this folder's .venv. Run setup_templot.py in a fresh copy.")

sys.path.insert(0, str(TOOLS))
import templot_config as config
import templot_mcp
import templot_menus


def choose_executable():
    found = list(dict.fromkeys(config.installations()))
    print("Find your installed copy of Templot 5.")
    for index, path in enumerate(found, 1):
        print(f"  {index}. {path}")
    if found:
        entry = input("Enter a number or a different file path [1]: ").strip() or "1"
        if entry.isdecimal() and 1 <= int(entry) <= len(found):
            return found[int(entry) - 1]
    else:
        entry = input(
            "Drag templot_5.exe here or paste its full path, then press Enter: "
        ).strip()
    if sys.platform == "win32":
        # File Explorer's Copy as path adds quotes. Backslashes are literal.
        if len(entry) >= 2 and entry[0] == entry[-1] and entry[0] in ("'", '"'):
            entry = entry[1:-1]
    elif not Path(entry).is_file():
        parts = shlex.split(entry)
        if len(parts) == 1:
            entry = parts[0]
    return Path(entry).expanduser()


def setup():
    path = choose_executable()
    _, digest = config.read_exe(path)
    if digest == config.TESTED_SHA256:
        print("This matches the tested Templot 5.57.a file.")
    else:
        print(f"Untested version. File fingerprint (SHA-256)\n{digest}")
        print("Only continue if you trust the source of this Templot file.")
        print("This check detects later changes. It cannot prove the file is genuine.")
        if (
            input("Type trust to continue, or press Enter to cancel: ").strip()
            != "trust"
        ):
            raise ValueError("Cancelled. Settings unchanged.")

    choices = ["menu"]
    print("\nHow do you want to use Templot?")
    print("  1. Search menus only (easiest, no desktop needed)")
    if sys.platform == "linux":
        choices.extend(["system", *dict(config.runners())])
        print("  2. Open a temporary desktop with system Wine")
        for index, name in enumerate(choices[2:], 3):
            print(f"  {index}. Open a temporary desktop with Bottles ({name})")
    choices.append("docker")
    print(f"  {len(choices)}. Temporary desktop with Docker (one-time download)")
    entry = input("Enter a number [1]: ").strip() or "1"
    if not entry.isdecimal() or not 1 <= int(entry) <= len(choices):
        raise ValueError("Invalid number. Settings unchanged.")
    runner = choices[int(entry) - 1]
    if runner == "docker":
        import templot_docker

        print(
            "Preparing the desktop. The first download can take several minutes.",
            flush=True,
        )
        runner = templot_docker.build()
    config.save(path, digest, runner)
    print(f"Saved settings in {config.SETTINGS}")


def check():
    status = templot_mcp.Desktop().call("status", {})
    if not status["configured"]:
        raise ValueError(status["reason"])
    print("Templot file matches the copy you selected.")
    print(
        "Menu search: "
        + ("ready" if status["menu_available"] else status["menu_error"])
    )
    if status["runner"] != "menu":
        if not status["available"]:
            raise ValueError(status["reason"])
        print(
            f"Desktop files found ({status['runner']}). Use --test to try opening it."
        )
    else:
        print("Desktop off. Run setup again to enable a temporary desktop.")
        if not status["menu_available"]:
            raise ValueError("This version's menus could not be read.")
    server = str(TOOLS / "templot_mcp.py")
    if sys.platform == "win32":
        # PowerShell single-quoted arguments do not expand variables.
        python = sys.executable.replace("'", "''")
        script = server.replace("'", "''")
        command = f"'{python}' -IB '{script}'"
    else:
        command = shlex.join([sys.executable, "-IB", server])
    print("\nIf you use Codex, copy the following line into a terminal once.")
    print("codex mcp add templot -- " + command)


def find(query):
    if not query.strip():
        raise ValueError("Enter one or more words to find.")
    data, _, _ = config.installation()
    result = templot_menus.search(data, query)
    print(
        f"Matches in the program file: {result['total']}. Some entries may be hidden."
    )
    for match in result["matches"]:
        print(" > ".join(match["path"]))
    if result["next_offset"]:
        print("Showing the first 12. Try adding another word.")


def test():
    desktop = templot_mcp.Desktop()
    try:
        print(
            "Opening a temporary Templot desktop. This can take up to 90 seconds.",
            flush=True,
        )
        windows = desktop.call("start", {})["items"]
        for window in windows:
            print(window["label"])
        print("Templot opened successfully.")
    finally:
        desktop.stop()
        print("Temporary desktop stopped.")


def main():
    if sys.platform == "win32":
        for stream in (sys.stdin, sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="setup_templot.py", description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--check", action="store_true", help="check files and show the Codex command"
    )
    group.add_argument(
        "--find", metavar="WORDS", help="look up a menu without starting Wine"
    )
    group.add_argument(
        "--test", action="store_true", help="open and close a temporary Templot desktop"
    )
    args = parser.parse_args()
    try:
        if args.find is not None:
            find(args.find)
        elif args.test:
            test()
        else:
            if not args.check:
                setup()
            check()
    except (OSError, ValueError, EOFError, KeyboardInterrupt) as error:
        sys.exit(str(error) or "Cancelled.")


if __name__ == "__main__":
    main()
