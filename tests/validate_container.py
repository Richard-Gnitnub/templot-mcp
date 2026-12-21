"""Use the synthetic test window in a local Docker engine. Never open user files."""

import base64
import hashlib
import struct
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import templot_config as config
import templot_docker
import templot_mcp


def validate(path):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled.")
    data, digest = config.read_exe(path)
    runner = templot_docker.build()
    desktop = templot_mcp.Desktop()
    with patch.object(config, "installation", return_value=(data, digest, runner)):
        try:
            assert desktop.call("status", {})["available"]
            windows = desktop.call("start", {})["items"]
            session = desktop.session
            assert len(templot_docker.containers(session)) == 1
            (welcome,) = [w for w in windows if w["label"] == "Welcome test window"]
            controls = desktop.call("inspect", {"window": welcome["hwnd"]})["items"]
            (button,) = [c for c in controls if c["label"] == "Test button"]
            left, top, right, bottom = button["rect"]
            clicked = desktop.call(
                "click", {"x": (left + right) // 2, "y": (top + bottom) // 2}
            )
            assert any(w["label"] == "Clicked" for w in clicked["items"])
            image = base64.b64decode(
                desktop.call("screenshot", {})["png"], validate=True
            )
            assert image.startswith(b"\x89PNG\r\n\x1a\n")
            assert struct.unpack(">II", image[16:24]) == (1280, 900)
            escaped = desktop.call("key", {"key": "Escape"})
            assert any(w["label"] == "Escaped" for w in escaped["items"])
        finally:
            desktop.stop()
        assert not desktop.call("status", {})["running"]
        assert not templot_docker.containers(session)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
    print("Docker desktop window, click, screenshot, key and shutdown passed")


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
