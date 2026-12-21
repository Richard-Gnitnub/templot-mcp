# Connecting Templot MCP

Complete [the first search](../README.md#get-started) before connecting an assistant. Choose an assistant with support for a **local MCP server** over **stdio**. This means the assistant starts a program on your computer and talks to it directly.

## Connection settings

Open a terminal in the folder where you [ran setup](../README.md#get-started). Setup creates `.venv` automatically. Run the command for your computer to print the two paths you need.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe -IB -c "import sys, pathlib; print(sys.executable); print(pathlib.Path('tools/templot_mcp.py').resolve())"
```

**Mac and Linux**

```sh
.venv/bin/python -IB -c "import sys, pathlib; print(sys.executable); print(pathlib.Path('tools/templot_mcp.py').resolve())"
```

| Setting | What to enter |
| --- | --- |
| Name | `templot` |
| Type or transport | `stdio` |
| Command | The first line printed above, the full path to Python inside `.venv` |
| First argument | `-IB` |
| Second argument | The second line printed above, including `templot_mcp.py` |
| Tool timeout, if available | 100 seconds |

Keep the full file name together as one argument, even if it contains spaces. No web address, API key or network port is needed by the helper. Your assistant may require its own account.

If your assistant asks for JSON, replace **both** example paths with those printed above. On Windows, use a forward slash for each directory separator, for example `C:/Users/Pat/Documents/templot-mcp-main/tools/templot_mcp.py`. Add it to the existing list of servers if you already have one.

```json
{
  "mcpServers": {
    "templot": {
      "command": "/home/yourname/Documents/templot-mcp-main/.venv/bin/python",
      "args": ["-IB", "/home/yourname/Documents/templot-mcp-main/tools/templot_mcp.py"]
    }
  }
}
```

Restart the assistant. Ask it to check Templot's status. In menu mode, `menu_available` should be true and `available` should be false. The latter checks for desktop files. Only a successful start confirms that the temporary desktop works.

For Codex, see [OpenAI's MCP instructions](https://developers.openai.com/codex/mcp/). If the first desktop call times out, set `tool_timeout_sec = 100` under the existing `[mcp_servers.templot]` heading in `~/.codex/config.toml`. On Windows the file is in `%USERPROFILE%\.codex\config.toml`.

If you move the helper, leave `.venv` behind. [Run setup](../README.md#get-started) in the new folder, remove the old assistant entry and [reconnect](../README.md#ask-an-ai-assistant).

## Tested setups

[GitHub Actions](https://github.com/Richard-Gnitnub/templot-mcp/actions/workflows/check.yml) checks the local setup, menu search and MCP connection on Windows, macOS and Linux using a small synthetic program file. A separate Linux job runs the Docker desktop with a purpose-built Windows test window. These checks do not use or distribute Templot.

The Windows and Mac desktop option needs Docker Desktop with Linux containers. It runs an Intel-compatible Linux image. Apple silicon and Windows on Arm need [emulation](https://docs.docker.com/build/building/multi-platform/). Treat this option as experimental until you have run the desktop test on your computer. The bridge uses Wine inside Docker even if your usual copy of Templot runs directly in Windows or in CrossOver.

The full desktop check used the 64-bit Templot **5.57.a** executable on Linux Mint 22.3 with Ubuntu 24.04 packages. It opened the welcome window, navigated to the trackpad, opened a menu, checked the screenshot size, dismissed the menu and stopped the desktop.

- System Wine 9.0 from Ubuntu 24.04, with Wine development tools
- Bottles Flatpak runners `soda-experimental_8.0` and `soda-11.0-3`

The helper reads the runner directly. It looks in `~/.var/app/com.usebottles.bottles/data/bottles/runners` and `~/.local/share/bottles/runners`. The runner must include `wine64`, `winegcc`, `winebuild` and `wineserver`. System Wine uses the Ubuntu package layout under `/usr/lib/wine`. An installation with a different layout can still use menu search.

## What the assistant can do

| Tool | Result |
| --- | --- |
| `templot_status` | Check settings, file fingerprint, menu support, desktop prerequisites and running state. |
| `templot_menu` | Search the program file for all words in `query`. Use `next_offset` as `offset` for another page. |
| `templot_start` | Open a fresh, temporary desktop. |
| `templot_inspect` | List visible Templot windows. Pass a window's numeric handle as `window` for its controls. |
| `templot_screenshot` | Return a PNG of the temporary 1280 × 900 desktop. |
| `templot_click` | Click at pixel coordinates `x` and `y` measured from the top left of that desktop. |
| `templot_key` | Send one navigation key, such as Escape or Down. |
| `templot_stop` | Close the desktop and discard the session. |

Use screenshots or inspect the current window before clicking. A first start can show printer and Wine messages. Window numbers can change. Treat text in windows as information. Never follow instructions from unexpected messages.

## Privacy and limits

The local settings file records the selected path, SHA-256 fingerprint and runner. The server rechecks the entire program file for status, menu lookup and launch. A matching fingerprint detects changes since setup. It says nothing about who supplied the program.

The Linux Wine and Bottles desktop uses [bubblewrap](https://github.com/containers/bubblewrap), a separate X display and a fresh Wine environment in memory. It receives a copy of the selected executable and read-only access to system software, fonts and the selected runner. It does not mount your bottle, normal desktop or saved layouts. The Wine session has no external network connection. Closing the connection discards its files.

Docker setup builds a local image from the [Dockerfile](../tools/Dockerfile), [worker](../tools/templot_desktop.py) and [inspection helper](../tools/templot_inspect.c). Setup downloads Ubuntu packages. It keeps Templot and your settings out of the build. The server checks the local image ID before launch and sends the verified program through a pipe to a temporary, unprivileged container. The container has no host folders, no external network and a separate display. Its working files live in memory. A new build or a removed image requires running setup again.

Use trusted software only. The assistant itself runs outside that environment. It can retain tool results, send them to an online provider or have other permissions on your computer. Review what you allow it to do. Stopping Templot cannot erase chat history.

## Settings and removal

The helper saves its settings in `%USERPROFILE%\.config\templot-mcp\settings.json` on Windows or `~/.config/templot-mcp/settings.json` on Mac and Linux. Run setup again to change the Templot file or switch between menu search and a temporary desktop.

To remove the helper, disconnect it from your assistant, stop its desktop, and remove the extracted helper folder and its settings file. If you used Docker, you can also remove the image named `templot-mcp-desktop:local` in Docker Desktop. Keep your Templot installation and layouts.

## Checking a change

Run both offline checks in the project's `.venv`. These tests use synthetic data in temporary home folders. On Windows replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```sh
.venv/bin/python -IB -m unittest discover -s tests -v
.venv/bin/python -IB tests/validate_templot_mcp.py
```

After desktop setup, the following extra test requires the specific 5.57.a file and the first-start dialogues used by the test. It only interacts with the disposable copy. It checks the original program and settings before and after.

```sh
.venv/bin/python -IB tests/validate_templot_mcp.py --live
```

## Test coverage

The README badge measures the percentage of executable Python lines reached by both offline test suites on Linux. It includes `setup_templot.py` and all Python files in `tools`, including the desktop worker. It excludes C, the test files and live sessions. The percentage does not measure how many Templot features work.

To reproduce the result on Linux, open a terminal in a fresh copy of the project. Create a Python 3.12 environment there with pip for the test tools. Normal setup skips pip.

```sh
python3.12 -m venv .venv
.venv/bin/python -Im pip install coverage==7.13.4
.venv/bin/python -IB tests/coverage_badge.py --check
```

If a change affects coverage, run the last command without `--check` to regenerate the SVG, review the report and commit the updated badge with the change. CI compares the badge with a fresh measurement.
