"""Check the desktop boundary without installing Wine or running Templot."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import templot_config as config
import templot_mcp as mcp


class DesktopTest(unittest.TestCase):
    def command(self, runner, missing=None):
        with (
            patch("os.getuid", return_value=1000),
            patch("os.access", side_effect=lambda path, mode: path.name != missing),
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "exists", return_value=True),
            patch.object(
                config, "runners", return_value=[("native/soda", Path("/runners/soda"))]
            ),
        ):
            return mcp._sandbox(runner)

    @unittest.skipUnless(sys.platform == "linux", "Linux bubblewrap only")
    def test_wine_and_bottles_mounts(self):
        for runner in ("system", "native/soda"):
            with self.subTest(runner=runner):
                command = self.command(runner)
                self.assertEqual(command[0], "/usr/bin/bwrap")
                for option in (
                    "--unshare-all",
                    "--clearenv",
                    "--die-with-parent",
                    "--new-session",
                ):
                    self.assertIn(option, command)
                for option in ("--share-net", "--bind", "--dev-bind"):
                    self.assertNotIn(option, command)
                mounts = {
                    command[i + 2]: command[i + 1]
                    for i, arg in enumerate(command)
                    if arg == "--ro-bind"
                }
                expected = {
                    "/usr": "/usr",
                    "/etc/fonts": "/etc/fonts",
                    "/etc/ld.so.cache": "/etc/ld.so.cache",
                    "/desktop.py": str(mcp.TOOLS / "templot_desktop.py"),
                    "/inspect.c": str(mcp.TOOLS / "templot_inspect.c"),
                }
                if runner == "system":
                    self.assertIn("/usr/lib/wine/wine64", command)
                    self.assertIn("/usr/lib/wine/wineserver64", command)
                else:
                    expected["/runner"] = "/runners/soda"
                    self.assertIn("/tmp:/runner/bin:/usr/bin", command)
                self.assertEqual(mounts, expected)

    @unittest.skipUnless(sys.platform == "linux", "Linux bubblewrap only")
    def test_desktop_requires_all_components(self):
        for runner in ("system", "native/soda"):
            for name in ("bwrap", "Xvfb", "wine64", "winegcc", "winebuild", "gcc"):
                with (
                    self.subTest(runner=runner, missing=name),
                    self.assertRaisesRegex(ValueError, name),
                ):
                    self.command(runner, missing=name)
        for disabled in ("menu", "native/unknown", "/home"):
            with self.assertRaises(ValueError):
                self.command(disabled)

    @unittest.skipUnless(sys.platform == "linux", "Linux bubblewrap only")
    def test_symlink_to_bottle_is_not_a_runner(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            bin_dir = root / "runners/soda/bin"
            bin_dir.mkdir(parents=True)
            for tool in ("wine64", "winegcc", "winebuild", "wineserver"):
                (bin_dir / tool).touch()
            (root / "runners/link").symlink_to(bin_dir.parent)
            with patch.object(config, "BOTTLES", {"native": root}):
                self.assertEqual(
                    dict(config.runners()), {"native/soda": bin_dir.parent}
                )

    def test_file_errors_keep_personal_paths_local(self):
        error = PermissionError(
            13, "Permission denied", "/home/sample/layouts/templot_5.exe"
        )
        with patch.object(config, "installation", side_effect=error):
            desktop = mcp.Desktop()
            for name, args in (
                ("status", {}),
                ("menu", {"query": "rail"}),
                ("start", {}),
            ):
                result = mcp._tool_call(desktop, name, args)
                self.assertNotIn("/home/sample", str(result))
                self.assertIn("Permission denied", str(result))

    def test_cleanup_on_timeout(self):
        desktop = mcp.Desktop()
        with subprocess.Popen(
            [sys.executable, "-IB", "-c", "import time; time.sleep(15)"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        ) as child:
            desktop.process = child
            with self.assertRaisesRegex(ValueError, "timed out"):
                desktop._reply(0.1)
            self.assertIsNotNone(child.poll())
            self.assertTrue(child.stdin.closed)
            self.assertTrue(child.stdout.closed)
            self.assertIsNone(desktop.process)


if __name__ == "__main__":
    unittest.main()
