"""Check first-run failures without touching an installed copy of the helper."""

import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup_templot as launcher


class LauncherTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        root = patch.object(launcher, "ROOT", self.root)
        root.start()
        self.addCleanup(root.stop)

    def test_first_run_then_missing_interpreter_is_not_rebuilt(self):
        with patch("sys.stdout", new_callable=io.StringIO) as output:
            python = launcher.project_python()
            self.assertTrue(python.is_file())
            self.assertEqual(launcher.project_python(), python)
        self.assertEqual(output.getvalue().count("Creating .venv"), 1)
        python.rename(self.root / "saved-python")
        with self.assertRaisesRegex(ValueError, "missing"):
            launcher.project_python()
        self.assertFalse(python.exists())

    def test_missing_venv_module_gives_guidance(self):
        with (
            patch.dict(sys.modules, {"venv": None}),
            self.assertRaisesRegex(SystemExit, "venv module is missing"),
        ):
            launcher.main()
        self.assertFalse((self.root / ".venv").exists())

    def test_unsupported_python_does_not_create_files(self):
        with (
            patch.object(sys, "version_info", (3, 9, 0)),
            self.assertRaisesRegex(SystemExit, "3.10 or newer"),
        ):
            launcher.main()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_reject_conflicting_package_settings_before_launch(self):
        folder = self.root / ".venv"
        folder.mkdir()
        (folder / "pyvenv.cfg").write_text(
            "include-system-site-packages = false\ninclude-system-site-packages = true\n"
        )
        with (
            patch("subprocess.run") as run,
            self.assertRaisesRegex(SystemExit, "does not isolate"),
        ):
            launcher.main()
        run.assert_not_called()

    @unittest.skipIf(sys.platform == "win32", "Link creation can require privileges")
    def test_reject_link_to_another_project(self):
        other = self.root / "another project"
        other.mkdir()
        (self.root / ".venv").symlink_to(other, target_is_directory=True)
        with self.assertRaisesRegex(SystemExit, "inside the helper folder"):
            launcher.main()
        self.assertEqual(list(other.iterdir()), [])

    def test_cancel_during_creation_stops_before_starting_helper(self):
        with (
            patch("sys.stdout", new_callable=io.StringIO),
            patch("venv.EnvBuilder.create", side_effect=KeyboardInterrupt),
            patch("subprocess.run") as run,
            self.assertRaisesRegex(SystemExit, "Cancelled"),
        ):
            launcher.main()
        run.assert_not_called()
