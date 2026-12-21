"""Exercise the private desktop worker without Wine, X11 or a real display."""

import base64
import hashlib
import io
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import templot_desktop as worker


class WorkerCommandTest(unittest.TestCase):
    def test_command_keeps_diagnostics_out_of_output(self):
        def run(args, *, stdin, stdout, stderr, timeout, check):
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertEqual(timeout, 7)
            self.assertFalse(check)
            stdout.write(b"window data")
            stderr.write(b"\xff" + b"x" * 2048)
            return subprocess.CompletedProcess(args, 1 if args == ("fail",) else 0)

        with (
            patch("subprocess.run", side_effect=run),
            patch("tempfile.TemporaryFile", side_effect=io.BytesIO),
            patch("sys.stderr", new_callable=io.StringIO) as log,
        ):
            self.assertEqual(worker._run("inspect", timeout=7), b"window data")
            self.assertEqual(log.getvalue(), "")
            with self.assertRaises(subprocess.CalledProcessError):
                worker._run("fail", timeout=7)
            self.assertEqual(log.getvalue(), "\ufffd" + "x" * 1023 + "\n")

    def test_rejects_invalid_size_before_reading(self):
        with patch("sys.stdin") as stream:
            for size in ("0", "-1", str(64 * 1024**2 + 1)):
                with (
                    self.subTest(size=size),
                    self.assertRaisesRegex(ValueError, "size"),
                ):
                    worker._program("unused", size)
            stream.buffer.read.assert_not_called()

    def test_retry_during_dialog_change_preserves_window_fields(self):
        raw = "42\t0\t-10\t12\t54\t67\tButton\t  Café   menu  \r\n".encode()
        error = subprocess.CalledProcessError(1, "inspect")
        with (
            patch.object(worker, "_run", side_effect=[error, raw]) as run,
            patch("time.sleep") as sleep,
        ):
            self.assertEqual(
                worker._inspect(),
                [
                    {
                        "hwnd": 42,
                        "enabled": False,
                        "rect": [-10, 12, 54, 67],
                        "kind": "Button",
                        "label": "Café menu",
                    }
                ],
            )
            self.assertEqual(run.call_count, 2)
            sleep.assert_called_once_with(0.2)

    def test_stale_handle_never_retargets_another_window(self):
        error = subprocess.CalledProcessError(1, "inspect")
        with (
            patch.object(worker, "_run", side_effect=error) as run,
            patch("time.sleep"),
        ):
            with self.assertRaisesRegex(ValueError, "Window unavailable"):
                worker._inspect(42)
            run.assert_called_once_with("wine64", "/tmp/inspect.exe.so", "42")
            run.reset_mock()
            with self.assertRaisesRegex(ValueError, "Window unavailable"):
                worker._inspect()
            self.assertEqual(run.call_count, 2)


class WorkerStartTest(unittest.TestCase):
    data = b"synthetic program"
    digest = hashlib.sha256(data).hexdigest()

    def setUp(self):
        env = {"HOME": "/tmp", "DISPLAY": ":77"}
        files = {"/templot_5.exe": self.data}
        directories = {}

        class SandboxPath(PurePosixPath):
            """Represent the Linux worker's files in memory on every platform."""

            @classmethod
            def home(cls):
                return cls(env["HOME"])

            def mkdir(self, mode=0o777, **options):
                directories[str(self)] = mode

            def read_bytes(self):
                return files[str(self)]

            def write_bytes(self, data):
                files[str(self)] = data

            def write_text(self, text):
                files[str(self)] = text

            chmod = Mock()
            symlink_to = Mock()

        self.env, self.files, self.directories = env, files, directories
        self.xvfb, self.app, self.display = Mock(), Mock(), Mock()
        self.xvfb.poll.return_value = None
        self.spawn = Mock(side_effect=[self.xvfb, self.app])
        self.run_command = Mock()
        for change in (
            patch.object(worker, "Path", SandboxPath),
            patch.object(worker, "__file__", "/desktop.py"),
            patch.object(worker, "os", SimpleNamespace(environ=env)),
            patch.object(worker, "_run", self.run_command),
            patch("subprocess.Popen", self.spawn),
            patch.dict(
                sys.modules, {"Xlib.display": SimpleNamespace(Display=self.display)}
            ),
        ):
            change.start()
            self.addCleanup(change.stop)

    def test_direct_launch_outside_private_desktop_fails(self):
        with (
            patch("sys.argv", ["worker", self.digest]),
            self.assertRaisesRegex(RuntimeError, "private Templot desktop"),
        ):
            runpy.run_path(
                str(Path(__file__).resolve().parents[1] / "tools/templot_desktop.py"),
                run_name="__main__",
            )
        self.env["DISPLAY"] = ":0"
        with self.assertRaisesRegex(RuntimeError, "private Templot desktop"):
            worker._start(self.digest)
        self.spawn.assert_not_called()

    def test_altered_program_stops_before_launch(self):
        self.files["/templot_5.exe"] += b"!"
        with self.assertRaisesRegex(ValueError, "changed"):
            worker._start(self.digest)
        self.spawn.assert_not_called()
        self.assertFalse(self.directories)

    def test_truncated_container_program_stops_before_launch(self):
        with (
            patch("sys.stdin", SimpleNamespace(buffer=io.BytesIO(self.data[:-1]))),
            self.assertRaisesRegex(ValueError, "Incomplete Templot program"),
        ):
            worker._start(self.digest, str(len(self.data)))
        self.spawn.assert_not_called()
        self.assertFalse(self.directories)

    def test_display_failure_prevents_wine_startup(self):
        self.xvfb.poll.return_value = 1
        with self.assertRaisesRegex(RuntimeError, "Xvfb"):
            worker._start(self.digest)
        self.assertEqual(self.spawn.call_count, 1)
        self.display.assert_not_called()
        self.assertNotIn("/tmp/.wine/drive_c/TEMPLOT_DEV", self.directories)

    def test_linux_uses_private_display_and_checked_program(self):
        screen, app = worker._start(self.digest)
        self.assertIs(screen, self.display.return_value)
        self.assertIs(app, self.app)
        self.display.assert_called_once_with(":77")
        start_display, start_app = self.spawn.call_args_list
        command = start_display.args[0]
        self.assertEqual(command[:2], ["/usr/bin/Xvfb", ":77"])
        self.assertIn("1280x900x24", command)
        self.assertEqual(command[command.index("-nolisten") + 1], "tcp")
        self.assertEqual(start_app.args[0], ["wine64", "templot_5.exe"])
        self.assertEqual(start_app.kwargs["stdout"], subprocess.DEVNULL)
        self.assertEqual(str(start_app.kwargs["cwd"]), "/tmp/.wine/drive_c/TEMPLOT_DEV")
        self.assertEqual(
            self.files["/tmp/.wine/drive_c/TEMPLOT_DEV/templot_5.exe"], self.data
        )
        self.assertIn("/tmp/.wine/drive_c/TEMPLOT_DEV/BOX-FILES", self.directories)
        self.assertEqual(self.run_command.call_args_list[0].args[0], "winegcc")
        self.run_command.assert_called_with("wine64", "wineboot.exe", "-i", timeout=45)

    def test_container_uses_owned_home_and_leaves_first_request_on_pipe(self):
        del self.files["/templot_5.exe"]
        request = b'["inspect", {}]\n'
        pipe = io.BytesIO(self.data + request)
        with patch("sys.stdin", SimpleNamespace(buffer=pipe)):
            worker._start(self.digest, str(len(self.data)))
        self.assertEqual(pipe.read(), request)
        home = "/tmp/templot-home"
        self.assertEqual(self.directories[home], 0o700)
        self.assertEqual(self.env["HOME"], home)
        self.assertEqual(self.env["XDG_RUNTIME_DIR"], home)
        self.assertEqual(
            self.files[home + "/.wine/drive_c/TEMPLOT_DEV/templot_5.exe"], self.data
        )


class WorkerActionTest(unittest.TestCase):
    def setUp(self):
        self.screen, self.xtest, self.xlib, self.image = Mock(), Mock(), Mock(), Mock()
        modules = {
            "Xlib": self.xlib,
            "Xlib.ext": SimpleNamespace(xtest=self.xtest),
            "PIL": SimpleNamespace(Image=self.image),
        }
        self.inspect = Mock(return_value=[{"label": "Trackpad"}])
        for change in (
            patch.dict(sys.modules, modules),
            patch.object(worker, "_inspect", self.inspect),
            patch("time.sleep"),
        ):
            change.start()
            self.addCleanup(change.stop)

    def test_screenshot_converts_private_display_pixels_to_png(self):
        root = self.screen.screen.return_value.root
        root.get_image.return_value.data = b"pixels"

        def save(output, file_type):
            self.assertEqual(file_type, "PNG")
            output.write(b"\x89PNG\r\n\x1a\n")

        self.image.frombytes.return_value.save.side_effect = save
        result = worker._action(self.screen, "screenshot", {})
        root.get_image.assert_called_once_with(
            0, 0, 1280, 900, self.xlib.X.ZPixmap, 0xFFFFFFFF
        )
        self.image.frombytes.assert_called_once_with(
            "RGB", (1280, 900), b"pixels", "raw", "BGRX"
        )
        self.assertEqual(base64.b64decode(result["png"]), b"\x89PNG\r\n\x1a\n")
        self.xtest.fake_input.assert_not_called()

    def test_inspect_targets_given_window_without_input(self):
        result = worker._action(self.screen, "inspect", {"window": 123})
        self.assertEqual(result, {"items": [{"label": "Trackpad"}]})
        self.inspect.assert_called_once_with(123)
        self.xtest.fake_input.assert_not_called()

    def test_click_moves_then_presses_and_releases_once(self):
        result = worker._action(self.screen, "click", {"x": 77, "y": 230})
        self.assertEqual(
            self.xtest.fake_input.call_args_list,
            [
                call(self.screen, self.xlib.X.MotionNotify, x=77, y=230),
                call(self.screen, self.xlib.X.ButtonPress, 1),
                call(self.screen, self.xlib.X.ButtonRelease, 1),
            ],
        )
        self.screen.sync.assert_called_once_with()
        self.assertEqual(result, {"items": [{"label": "Trackpad"}]})

    def test_key_uses_display_mapping_and_releases_key(self):
        self.screen.keysym_to_keycode.return_value = 9
        worker._action(self.screen, "key", {"key": "Escape"})
        self.xlib.XK.string_to_keysym.assert_called_once_with("Escape")
        self.screen.keysym_to_keycode.assert_called_once_with(
            self.xlib.XK.string_to_keysym.return_value
        )
        self.assertEqual(
            self.xtest.fake_input.call_args_list,
            [
                call(self.screen, self.xlib.X.KeyPress, 9),
                call(self.screen, self.xlib.X.KeyRelease, 9),
            ],
        )
        self.inspect.assert_called_once_with()

    def test_unknown_action_or_unmapped_key_does_nothing(self):
        self.screen.keysym_to_keycode.return_value = 0
        with self.assertRaisesRegex(ValueError, "Unknown key"):
            worker._action(self.screen, "key", {"key": "Escape"})
        with self.assertRaisesRegex(ValueError, "Unknown desktop action"):
            worker._action(self.screen, "other", {})
        self.xtest.fake_input.assert_not_called()
        self.inspect.assert_not_called()


class WorkerLoopTest(unittest.TestCase):
    def test_wait_for_welcome_recover_one_error_then_disconnect(self):
        display, app = Mock(), Mock()
        app.poll.return_value = None
        welcome = [{"label": "WELCOME to Templot"}]
        pipe = io.StringIO('["inspect", {"window": 5}]\n["inspect", {}]\n')
        with (
            patch("sys.argv", ["worker", "digest", "99"]),
            patch("sys.stdin", pipe),
            patch("sys.stdout", new_callable=io.StringIO) as output,
            patch.object(worker, "_start", return_value=(display, app)) as start,
            patch.object(worker, "_inspect", side_effect=[[], welcome]),
            patch.object(
                worker,
                "_action",
                side_effect=[ValueError("Stale window"), {"items": []}],
            ) as action,
            patch("time.sleep"),
            patch("select.select", side_effect=[([], [], [])] + [([pipe], [], [])] * 3),
        ):
            worker.main()
        start.assert_called_once_with("digest", "99")
        self.assertEqual(
            action.call_args_list,
            [call(display, "inspect", {"window": 5}), call(display, "inspect", {})],
        )
        self.assertEqual(
            [json.loads(line) for line in output.getvalue().splitlines()],
            [{"items": welcome}, {"error": "Stale window"}, {"items": []}],
        )

    def test_exited_app_stops_processing_input(self):
        app = Mock()
        app.poll.side_effect = [None, 0]
        welcome = [{"label": "Welcome"}]
        with (
            patch.object(worker, "_start", return_value=(Mock(), app)),
            patch.object(worker, "_inspect", return_value=welcome),
            patch("sys.stdout", new_callable=io.StringIO) as output,
            patch("select.select") as wait,
        ):
            worker.main()
        self.assertEqual(json.loads(output.getvalue()), {"items": welcome})
        wait.assert_not_called()

    def test_no_welcome_before_deadline_fails_without_processing_input(self):
        app = Mock()
        app.poll.return_value = None
        with (
            patch.object(worker, "_start", return_value=(Mock(), app)),
            patch.object(worker, "_inspect", return_value=[{"label": "Loading"}]),
            patch("time.monotonic", side_effect=[5, 6, 25]),
            patch("time.sleep"),
            patch("select.select") as wait,
            self.assertRaisesRegex(RuntimeError, "No Templot window"),
        ):
            worker.main()
        wait.assert_not_called()


if __name__ == "__main__":
    unittest.main()
