# Connecting Templot MCP

Complete [the first search](../README.md#try-your-first-search) before connecting an assistant. Choose an assistant with support for a **local MCP server** over **stdio**. This means the assistant starts a program on your computer and talks to it directly.

## Connection settings

In the folder containing `setup_templot.py`, run this command to print the full name of the server file.

```sh
realpath tools/templot_mcp.py
```

| Setting | What to enter |
| --- | --- |
| Name | `templot` |
| Type or transport | `stdio` |
| Command | `/usr/bin/python3` |
| First argument | `-IB` |
| Second argument | The full file name printed above, including `templot_mcp.py` |
| Tool timeout, if available | 100 seconds |

Keep the full file name together as one argument, even if it contains spaces. No web address, API key or network port is needed by the helper. Your assistant may require its own account.

If your assistant asks for JSON, replace the example path in this entry. Add it to the existing list of servers if you already have one.

```json
{
  "mcpServers": {
    "templot": {
      "command": "/usr/bin/python3",
      "args": ["-IB", "/home/yourname/Documents/templot-mcp-main/tools/templot_mcp.py"]
    }
  }
}
```

Restart the assistant. Ask it to check Templot's status. In menu mode, `menu_available` should be true and `available` should be false. The latter checks for desktop files. Only a successful start confirms that the temporary desktop works.

For Codex, see [OpenAI's MCP instructions](https://developers.openai.com/codex/mcp/). If the first desktop call times out, set `tool_timeout_sec = 100` under the existing `[mcp_servers.templot]` heading in `~/.codex/config.toml`. After moving this project to another folder, remove the old entry and repeat [the connection steps](../README.md#ask-an-ai-assistant).

## Tested setups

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

The desktop uses [bubblewrap](https://github.com/containers/bubblewrap), a separate X display and a fresh Wine environment in memory. It receives a copy of the selected executable and read-only access to system software, fonts and the selected runner. It does not mount your bottle, normal desktop or saved layouts. The Wine session has no external network connection. Closing the connection discards its files.

Use trusted software only. The assistant itself runs outside that environment. It can retain tool results, send them to an online provider or have other permissions on your computer. Review what you allow it to do. Stopping Templot cannot erase chat history.

## Checking a change

Run both offline checks with Python 3.10 or later. These tests use synthetic data in temporary home folders.

```sh
python3 -IB -m unittest discover -s tests -v
python3 -IB tests/validate_templot_mcp.py
```

After desktop setup, the following extra test requires the specific 5.57.a file and the first-start dialogues used by the test. It only interacts with the disposable copy. It checks the original program and settings before and after.

```sh
python3 -IB tests/validate_templot_mcp.py --live
```
