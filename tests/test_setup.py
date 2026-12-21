"""Exercise the setup program with a temporary home and synthetic files."""

import hashlib
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[1] / "setup_templot.py"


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
        self.home = Path(directory.name)
        self.exe = self.home / "My test bottle" / "templot_5.exe"
        self.exe.parent.mkdir()
        self.exe.write_bytes(example_file())
        self.settings = self.home / ".config/templot-mcp/settings.json"

    def cli(self, *args, answers="", success=True):
        result = subprocess.run(
            [sys.executable, "-IB", SETUP, *args],
            cwd=self.home,
            env={"HOME": str(self.home), "PATH": str(self.home)},
            input=answers,
            capture_output=True,
            text=True,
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
        settings = json.loads(self.settings.read_text())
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

    def test_menu_only_from_path_with_spaces(self):
        self.install()
        status = self.cli("--check")
        self.assertIn("menu", status.casefold())
        self.assertIn("codex mcp add templot", status)
        output = self.cli("--find", "zoom")
        self.assertRegex(output, r"View.*Zoom in")
        self.assertRegex(output, r"View.*Zoom out")
        self.assertIn("menu", self.cli("--test", success=False).casefold())

    def test_default_is_menu_only(self):
        self.install(choice="")

    def test_installed_copy_discovered_in_wine_and_bottles(self):
        for prefix in (
            ".wine",
            ".local/share/bottles/bottles/My bottle",
            ".var/app/com.usebottles.bottles/data/bottles/bottles/My bottle",
        ):
            with self.subTest(prefix=prefix):
                destination = self.home / prefix / "drive_c/TEMPLOT_DEV/templot_5.exe"
                destination.parent.mkdir(parents=True)
                self.exe.rename(destination)
                try:
                    self.cli(answers="1\ntrust\n1\n")
                    settings = json.loads(self.settings.read_text())
                    self.assertEqual(settings["exe"], str(destination))
                finally:
                    destination.rename(self.exe)

    def test_valid_menu_change_requires_new_approval(self):
        original = self.install()
        self.exe.write_bytes(example_file().replace(b"Zoom in", b"Zoom up"))
        self.cli("--check", success=False)
        self.assertNotIn("Zoom up", self.cli("--find", "zoom", success=False))
        self.cli(answers=f"{self.exe}\n\n", success=False)
        self.assertEqual(json.loads(self.settings.read_text()), original)

    def test_invalid_runner_names_in_settings(self):
        settings = self.install()
        for name in ("other", "native/..", "flatpak/a/b", "flatpak//tmp"):
            with self.subTest(runner=name):
                self.settings.write_text(json.dumps({**settings, "runner": name}))
                self.cli("--check", success=False)
                self.cli("--find", "zoom", success=False)


if __name__ == "__main__":
    unittest.main()
