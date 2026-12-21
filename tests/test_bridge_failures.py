"""Check desktop failures and protocol boundaries with simulated hosts and pipes."""

import io
import json
import subprocess
import sys
import unittest
from pathlib import Path, PurePosixPath, PureWindowsPath
from unittest.mock import MagicMock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import templot_docker as docker
import templot_mcp as mcp
import templot_setup as setup


class DockerTest(unittest.TestCase):
    def test_client_uses_local_socket_and_requires_an_executable(self):
        for platform, path, home, binary, host in (
            (
                "linux",
                PurePosixPath,
                "/user",
                "/usr/bin/docker",
                "unix:///var/run/docker.sock",
            ),
            (
                "darwin",
                PurePosixPath,
                "/user",
                "/Applications/Docker.app/Contents/Resources/bin/docker",
                "unix:///user/.docker/run/docker.sock",
            ),
            (
                "win32",
                PureWindowsPath,
                "C:/User",
                "C:/User/AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe",
                "npipe:////./pipe/docker_engine",
            ),
        ):
            with (
                self.subTest(platform=platform),
                patch.object(docker, "sys", platform=platform),
                patch.object(docker, "Path", path),
                patch.object(path, "home", create=True, return_value=path(home)),
                patch.object(path, "is_file", create=True, return_value=True),
                patch.object(docker, "os", environ={}) as os,
            ):
                os.access.return_value = True
                self.assertEqual(docker._client(), [str(path(binary)), "--host", host])
                os.access.return_value = False
                with self.assertRaisesRegex(ValueError, "Docker not found"):
                    docker._client()

    def test_image_inspection_requires_full_digest_and_running_engine(self):
        image = "sha256:" + "f" * 64
        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch("subprocess.run") as run,
        ):
            run.return_value.stdout = (image + "\r\n").encode()
            self.assertEqual(docker._image_id(), image)
            self.assertEqual(
                run.call_args.args[0],
                ["docker", "image", "inspect", "--format", "{{.Id}}", docker.TAG],
            )
            run.return_value.stdout = image[:-1].encode()
            with self.assertRaisesRegex(ValueError, "image ID"):
                docker._image_id()
            run.side_effect = subprocess.TimeoutExpired("docker", 10)
            with self.assertRaisesRegex(ValueError, "Start Docker"):
                docker._image_id()

    def test_failed_build_never_selects_an_old_image(self):
        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch.object(docker, "_image_id") as inspect,
            patch("tempfile.TemporaryDirectory") as folder,
            patch("shutil.copyfile"),
            patch("subprocess.run") as run,
        ):
            folder.return_value.__enter__.return_value = "build"
            run.return_value.returncode = 1
            with self.assertRaisesRegex(ValueError, "Build failed"):
                docker.build()
            inspect.assert_not_called()

    def test_cleanup_checks_label_and_verifies_removal(self):
        session = "a" * 32
        cid = "b" * 64
        with (
            patch.object(docker, "_client", return_value=["docker"]),
            patch("subprocess.run") as run,
        ):
            with self.assertRaisesRegex(ValueError, "Invalid desktop session"):
                docker.cleanup(session[:-1])
            run.assert_not_called()
            run.return_value.stdout = (cid + "\n").encode()
            with self.assertRaisesRegex(ValueError, "shutdown"):
                docker.cleanup(session)
            listing = [
                "docker",
                "container",
                "ls",
                "--all",
                "--no-trunc",
                "--quiet",
                "--filter",
                "label=templot.session=" + session,
            ]
            remove = ["docker", "container", "rm", "--force", cid]
            self.assertEqual(
                [c.args[0] for c in run.call_args_list], [listing, remove, listing]
            )
            run.side_effect = subprocess.TimeoutExpired("docker", 8)
            with self.assertRaisesRegex(ValueError, "shutdown"):
                docker.cleanup(session)


class DesktopTest(unittest.TestCase):
    def test_setup_desktop_check_stops_after_success_and_after_failure(self):
        with (
            patch.object(mcp, "Desktop") as desktop,
            patch("sys.stdout", new_callable=io.StringIO) as output,
        ):
            worker = desktop.return_value
            worker.call.return_value = {"items": [{"label": "Welcome"}]}
            setup.test()
            self.assertIn("Welcome", output.getvalue())
            self.assertIn("Templot opened successfully", output.getvalue())
            worker.call.assert_called_once_with("start", {})
            worker.stop.assert_called_once_with()

            output.seek(0)
            output.truncate()
            worker.reset_mock()
            worker.call.side_effect = ValueError("Desktop timed out")
            with self.assertRaisesRegex(ValueError, "Desktop timed out"):
                setup.test()
            self.assertNotIn("opened successfully", output.getvalue())
            worker.stop.assert_called_once_with()

    def test_linux_sandbox_refuses_unsupported_host_or_missing_files(self):
        with (
            patch.object(mcp, "sys", platform="darwin") as host,
            patch.object(mcp, "os") as os,
            patch.object(Path, "is_file", autospec=True) as file,
            patch.object(Path, "exists", return_value=False),
        ):
            with self.assertRaisesRegex(ValueError, "Docker"):
                mcp._sandbox("system")
            host.platform = "linux"
            os.getuid.return_value = 0
            with self.assertRaisesRegex(ValueError, "regular user"):
                mcp._sandbox("system")
            os.getuid.return_value = 1000
            os.access.return_value = True
            file.side_effect = lambda p: p.parent.name != "Xlib"
            with self.assertRaisesRegex(ValueError, "python3-xlib"):
                mcp._sandbox("system")
            file.side_effect = None
            file.return_value = True
            with self.assertRaisesRegex(ValueError, "component missing"):
                mcp._sandbox("system")

    def test_linux_launch_passes_checked_bytes_and_synthetic_user_only(self):
        desktop = mcp.Desktop()
        program, user = MagicMock(), MagicMock()
        for stream, fd in ((program, 10), (user, 11)):
            stream.__enter__.return_value = stream
            stream.fileno.return_value = fd
        with (
            patch.object(mcp, "os") as os,
            patch.object(
                mcp.config, "installation", return_value=(b"data", "hash", "system")
            ),
            patch.object(mcp, "_sandbox", return_value=["bwrap"]),
            patch.object(mcp.secrets, "token_hex", return_value="unused"),
            patch("subprocess.Popen") as launch,
        ):
            os.memfd_create.side_effect = [10, 11]
            os.fdopen.side_effect = [program, user]
            os.getuid.return_value, os.getgid.return_value = 101, 202
            status = desktop.call("status", {})
            self.assertTrue(status["available"])
            self.assertFalse(status["menu_available"])
            self.assertTrue(status["menu_error"])
            launch.assert_not_called()
            launch.return_value.stdout.readline.return_value = b'{"items":[]}\n'
            self.assertEqual(desktop.call("start", {}), {"items": []})
            program.write.assert_called_once_with(b"data")
            user.write.assert_called_once_with(b"templot:x:101:202::/tmp:/bin/sh\n")
            for stream in (program, user):
                stream.seek.assert_called_once_with(0)
                stream.__exit__.assert_called_once()
            self.assertEqual(launch.call_args.kwargs["pass_fds"], (10, 11))
            self.assertEqual(launch.call_args.kwargs["env"], {"PATH": "/usr/bin:/bin"})
            self.assertEqual(
                launch.call_args.args[0],
                [
                    "bwrap",
                    "--ro-bind-data",
                    "11",
                    "/etc/passwd",
                    "--ro-bind-data",
                    "10",
                    "/templot_5.exe",
                    "/usr/bin/python3",
                    "-IB",
                    "/desktop.py",
                    "hash",
                ],
            )
            desktop.stop()

    def test_failed_start_releases_container(self):
        desktop = mcp.Desktop()
        session = "a" * 32
        with (
            patch.object(
                mcp.config, "installation", return_value=(b"data", "hash", "docker:id")
            ),
            patch.object(mcp.secrets, "token_hex", return_value=session),
            patch.object(docker, "command", return_value=["docker"]),
            patch.object(docker, "cleanup") as cleanup,
            patch("subprocess.Popen") as launch,
        ):
            child = launch.return_value
            child.stdout.readline.return_value = b'{"error":"No display"}\n'
            with self.assertRaisesRegex(ValueError, "No display"):
                desktop.call("start", {})
            child.stdin.write.assert_called_once_with(b"data")
            cleanup.assert_called_once_with(session)
            self.assertIsNone(desktop.process)
            self.assertIsNone(desktop.session)

    def test_screenshot_response_and_truncated_reply(self):
        desktop = mcp.Desktop()
        child = desktop.process = MagicMock()
        child.poll.return_value = None
        child.stdout.readline.side_effect = [b'{"png":"iVBORw0KGgo="}\n', b'{"png":']
        result = mcp._tool_call(desktop, "screenshot", {})
        self.assertEqual(
            result["content"],
            [{"type": "image", "mimeType": "image/png", "data": "iVBORw0KGgo="}],
        )
        self.assertEqual(
            json.loads(child.stdin.write.call_args.args[0]), ["screenshot", {}]
        )
        error = mcp._tool_call(desktop, "screenshot", {})
        self.assertTrue(error["isError"])
        self.assertIn("Desktop exited", error["content"][0]["text"])
        self.assertIsNone(desktop.process)

    def test_broken_pipe_does_not_repeat_click_and_stalled_child_is_killed(self):
        desktop = mcp.Desktop()
        child = desktop.process = MagicMock()
        child.poll.return_value = None
        child.stdin.write.side_effect = BrokenPipeError
        child.wait.side_effect = [subprocess.TimeoutExpired("worker", 3), 0]
        with self.assertRaisesRegex(ValueError, "Start a new session"):
            desktop.call("click", {"x": 20, "y": 30})
        child.stdin.write.assert_called_once()
        child.kill.assert_called_once()
        self.assertEqual(child.wait.call_args_list, [call(timeout=3), call()])
        child.stdout.close.assert_called_once()
        self.assertIsNone(desktop.process)


class ProtocolTest(unittest.TestCase):
    def test_invalid_requests_never_start_desktop(self):
        server = mcp.Server()
        server.desktop = MagicMock()
        request = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
        for message, code in (
            ({"method": "ping"}, -32600),
            ({**request, "id": True}, -32600),
            ({**request, "params": []}, -32602),
            (request, -32602),
            ({**request, "method": "tools/list"}, -32002),
        ):
            with self.subTest(message=message):
                self.assertEqual(server.dispatch(message)["error"]["code"], code)
        hello = {"protocolVersion": "unknown", "capabilities": {}, "clientInfo": {}}
        reply = server.dispatch({**request, "params": hello})
        self.assertEqual(reply["result"]["protocolVersion"], mcp.VERSIONS[0])
        tool = {**request, "method": "tools/call", "params": {"name": "start"}}
        self.assertEqual(server.dispatch(tool)["error"]["code"], -32002)
        notice = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        self.assertIsNone(server.dispatch(notice))
        self.assertEqual(server.dispatch(tool)["error"]["code"], -32602)
        server.desktop.call.assert_not_called()
