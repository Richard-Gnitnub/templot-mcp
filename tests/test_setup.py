"""Exercise the setup program with a temporary home and synthetic files."""

import hashlib
import json
import os
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import venv
from pathlib import Path

SETUP = Path(__file__).resolve().parents[1] / "setup_templot.py"
PYTHON = Path("Scripts/python.exe" if os.name == "nt" else "bin/python")


def offline_environment(home):
    """Keep the child out of the user's home on Windows and Unix."""
    env = {"HOME": str(home), "USERPROFILE": str(home), "PATH": str(home)}
    if os.name == "nt":
        env["SystemRoot"] = os.environ["SystemRoot"]
    if sys.prefix != sys.base_prefix and "COVERAGE_PROCESS_START" in os.environ:
        env["COVERAGE_PROCESS_START"] = os.environ["COVERAGE_PROCESS_START"]
    return env


def example_file():
    """An x64 header and a Lazarus menu, without any executable code."""
    header = bytearray(0x100)
    header[:2] = b"MZ"
    struct.pack_into("<I", header, 60, 0x80)
    header[0x80:0x86] = b"PE\0\0\x64\x86"
    menu = (
        b"TPF0\x05TDemo\x04Demo\0\x09TMainMenu\x04Main\0"
        b"\x09TMenuItem\x03top\x07Caption\x06\x05&View\0"
        b"\x09TMenuItem\x03inc\x07Caption\x06\x07Zoom in\0\0"
        b"\x09TMenuItem\x03dec\x07Caption\x06\x08Zoom out\0\0\0\0"
    )
    return bytes(header) + menu


class SetupTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name).resolve()
        self.script = SETUP
        self.exe = self.home / "René's test bottle" / "templot_5.exe"
        self.exe.parent.mkdir()
        self.exe.write_bytes(example_file())
        self.settings = self.home / ".config/templot-mcp/settings.json"

    def fresh_copy(self):
        folder = self.home / "Pat's Templot helper"
        shutil.copytree(SETUP.parent / "tools", folder / "tools")
        self.script = folder / SETUP.name
        shutil.copyfile(SETUP, self.script)
        return folder / ".venv"

    def cli(self, *args, answers="", success=True, python=sys.executable):
        result = subprocess.run(
            [python, "-IB", self.script, *args],
            cwd=self.home,
            env=offline_environment(self.home),
            input=answers,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
        output = result.stdout + result.stderr
        self.assertNotIn("Traceback", output)
        self.assertEqual(result.returncode == 0, success, output)
        self.assertTrue(output.strip())
        return output

    def install(self, choice="1"):
        self.cli(answers=f"{self.exe}\ntrust\n{choice}\n")
        settings = json.loads(self.settings.read_text(encoding="utf-8"))
        self.assertEqual(settings["exe"], str(self.exe))
        expected = hashlib.sha256(example_file()).hexdigest()
        self.assertEqual(settings["sha256"], expected)
        self.assertEqual(settings["runner"], "menu")
        return settings

    def test_unknown_file_needs_explicit_trust(self):
        self.cli("--check", success=False)
        for answer in ("", "yes"):
            with self.subTest(answer=answer):
                self.cli(answers=f"{self.exe}\n{answer}\n1\n", success=False)
                self.assertFalse(self.settings.exists())

    def test_malformed_and_non_x64_files_rejected_even_with_trust(self):
        x86 = example_file().replace(b"PE\0\0\x64\x86", b"PE\0\0\x4c\x01")
        for data in (b"MZ", x86):
            with self.subTest(size=len(data)):
                self.exe.write_bytes(data)
                self.cli(answers=f"{self.exe}\ntrust\n1\n", success=False)
                self.assertFalse(self.settings.exists())

    def test_first_run_creates_local_environment_without_pip(self):
        environment = self.fresh_copy()
        self.install()
        self.assertFalse((self.home / ".venv").exists())
        interpreter = environment / PYTHON
        self.assertTrue(interpreter.is_file())
        subprocess.run(
            [
                interpreter,
                "-IB",
                "-c",
                (
                    "import importlib.util, sys; assert sys.prefix != sys.base_prefix; "
                    "assert importlib.util.find_spec('pip') is None"
                ),
            ],
            env=offline_environment(self.home),
            timeout=10,
            check=True,
        )

    def test_menu_only_from_path_with_spaces(self):
        interpreter = self.fresh_copy() / PYTHON
        self.install()
        status = self.cli("--check")
        self.assertIn("menu", status.casefold())
        command = next(
            line for line in status.splitlines() if line.startswith("codex mcp add ")
        )
        server = str(self.script.parent / "tools/templot_mcp.py")
        if sys.platform == "win32":
            python = str(interpreter).replace("'", "''")
            script = server.replace("'", "''")
            self.assertEqual(
                command, f"codex mcp add templot -- '{python}' -IB '{script}'"
            )
        else:
            args = shlex.split(command)
            self.assertEqual(args[:5], ["codex", "mcp", "add", "templot", "--"])
            self.assertTrue(Path(args[5]).is_absolute())
            self.assertEqual(args[5], str(interpreter))
            self.assertEqual(args[6:], ["-IB", server])
        output = self.cli("--find", "zoom")
        self.assertRegex(output, r"View.*Zoom in")
        self.assertRegex(output, r"View.*Zoom out")
        self.assertIn("menu", self.cli("--test", success=False).casefold())

    def test_reuse_existing_local_environment(self):
        environment = self.fresh_copy()
        venv.EnvBuilder(with_pip=False).create(str(environment))
        config = environment / "pyvenv.cfg"
        marker = b"\noriginal = keep\n"
        config.write_bytes(config.read_bytes() + marker)
        self.install()
        status = self.cli("--check", python=environment / PYTHON)
        self.assertIn("Menu search: ready", status)
        self.assertTrue(config.read_bytes().endswith(marker))

    def test_incomplete_environment_stops_setup_and_search(self):
        environment = self.fresh_copy()
        self.install()
        original = self.settings.read_bytes()
        (environment / PYTHON).rename(environment / "saved-python")
        for args in ((), ("--check",), ("--find", "zoom"), ("--test",)):
            with self.subTest(args=args):
                output = self.cli(
                    *args, answers=f"{self.exe}\ntrust\n1\n", success=False
                )
                self.assertIn(".venv", output)
                self.assertFalse((environment / PYTHON).exists())
                self.assertEqual(self.settings.read_bytes(), original)

    def test_preserve_unrelated_folder_and_reject_shared_packages(self):
        environment = self.fresh_copy()
        environment.mkdir()
        marker = environment / "keep"
        marker.write_bytes(b"unchanged")
        self.assertIn(".venv", self.cli(success=False))
        self.assertEqual(list(environment.iterdir()), [marker])
        venv.EnvBuilder(system_site_packages=True).create(str(environment))
        self.assertIn(".venv", self.cli(success=False))
        self.assertFalse(self.settings.exists())
        self.assertEqual(marker.read_bytes(), b"unchanged")

    def test_default_is_menu_only(self):
        self.install(choice="")

    def test_quoted_path_search_limit_and_blank_query(self):
        self.exe.write_bytes(example_file() * 7)
        self.cli(answers=f'"{self.exe}"\ntrust\n1\n')
        output = self.cli("--find", "zoom")
        self.assertIn("Matches in the program file: 14.", output)
        self.assertEqual(output.count("View > Zoom"), 12)
        self.assertIn("Showing the first 12", output)
        error = self.cli("--find", "  ", success=False)
        self.assertIn("Enter one or more words", error)

    def test_invalid_choice_does_not_replace_settings(self):
        self.install()
        before = self.settings.read_bytes()
        error = self.cli(answers=f"{self.exe}\ntrust\n0\n", success=False)
        self.assertIn("Invalid number", error)
        self.assertEqual(self.settings.read_bytes(), before)

    def test_unreadable_settings_and_missing_menu_give_distinct_errors(self):
        self.exe.write_bytes(example_file()[:256])
        error = self.cli(answers=f"{self.exe}\ntrust\n1\n", success=False)
        self.assertIn("menus could not be read", error)
        for data in ("{", "{}", '{"exe": 1, "sha256": "", "runner": "menu"}'):
            with self.subTest(data=data):
                self.settings.write_text(data, encoding="utf-8")
                self.assertIn(
                    "Cannot read settings", self.cli("--check", success=False)
                )
                self.assertEqual(self.settings.read_text(encoding="utf-8"), data)

    def test_installed_copy_discovered_in_wine_and_bottles(self):
        if sys.platform == "win32":
            prefixes = [""]
        elif sys.platform == "darwin":
            prefixes = [
                ".wine/drive_c",
                "Library/Application Support/CrossOver/Bottles/My bottle/drive_c",
            ]
        else:
            prefixes = [
                ".wine/drive_c",
                ".local/share/bottles/bottles/My bottle/drive_c",
                ".var/app/com.usebottles.bottles/data/bottles/bottles/My bottle/drive_c",
            ]
        for prefix in prefixes:
            with self.subTest(prefix=prefix):
                destination = self.home / prefix / "TEMPLOT_DEV/templot_5.exe"
                destination.parent.mkdir(parents=True)
                self.exe.rename(destination)
                try:
                    # A Windows PC may also have C:\TEMPLOT_DEV. Read the
                    # list first so only the test copy can be selected.
                    listing = self.cli(success=False)
                    (number,) = [
                        line.split(".", 1)[0].strip()
                        for line in listing.splitlines()
                        if line.endswith(f". {destination}")
                    ]
                    self.assertTrue(number.isdecimal())
                    self.cli(answers=f"{number}\ntrust\n1\n")
                    settings = json.loads(self.settings.read_text(encoding="utf-8"))
                    self.assertEqual(settings["exe"], str(destination))
                finally:
                    destination.rename(self.exe)

    def test_valid_menu_change_requires_new_approval(self):
        original = self.install()
        self.exe.write_bytes(example_file().replace(b"Zoom in", b"Zoom up"))
        self.cli("--check", success=False)
        self.assertNotIn("Zoom up", self.cli("--find", "zoom", success=False))
        self.cli(answers=f"{self.exe}\n\n", success=False)
        self.assertEqual(
            json.loads(self.settings.read_text(encoding="utf-8")), original
        )

    def test_invalid_runner_names_in_settings(self):
        settings = self.install()
        for name in ("other", "native/..", "flatpak/a/b", "flatpak//tmp"):
            with self.subTest(runner=name):
                self.settings.write_text(
                    json.dumps({**settings, "runner": name}), encoding="utf-8"
                )
                self.cli("--check", success=False)
                self.cli("--find", "zoom", success=False)


if __name__ == "__main__":
    unittest.main()
