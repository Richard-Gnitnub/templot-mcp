# Find a Templot 5 menu

[![Python line coverage for the Linux offline tests](docs/coverage.svg)](docs/connection.md#test-coverage)

Ever remembered what you wanted to do in Templot but forgotten which menu it was in? **Templot MCP** lets you ask in plain English.

![You ask where to match prototype chair spacing. The assistant searches Templot and replies with four steps. Open real, timbering, curviform timbering, then match prototype chair spacing.](docs/menu-example.svg)

You can **search menus without AI** on Windows, Mac and Linux. The helper reads the menu labels in your copy of Templot 5. Templot can stay closed.

If you use an AI assistant, **MCP** is the connection that lets it use the same search. It stands for Model Context Protocol. You can also let the assistant explore a temporary copy of Templot and show you a picture of the screen.

**Your saved layouts stay separate.** The helper cannot edit your open plan. An online assistant may send your questions, menu text and requested screenshots to its provider.

## Get started

1. [Download the helper as a ZIP file](https://github.com/Richard-Gnitnub/templot-mcp/archive/refs/heads/main.zip). You also need your own 64-bit **`templot_5.exe`** from [Templot](https://templot.com/). The helper does not include it.
2. Choose your computer below. Start with the free menu search. You need Python 3.10 or newer. No AI account or Docker installation is needed for the search.

[Windows](#windows) · [Mac](#mac) · [Linux](#linux)

### Windows

1. Install [Python for Windows](https://www.python.org/downloads/windows/) if you don't already have it.
2. Right-click the ZIP file and choose **Extract All**. Open the extracted folder that contains `setup_templot.py`.
3. Click the address bar in File Explorer, type `powershell` and press **Enter**. Copy this line into the window and press **Enter**.

   ```powershell
   py -IB setup_templot.py
   ```

4. Select your Templot file by number. If it is missing, paste its full path. A common location is `C:\TEMPLOT_DEV\templot_5.exe`. [Check the file before you continue](#checking-your-copy-of-templot).
5. Choose **1** for menu search. In the same PowerShell window, try this.

   ```powershell
   py -IB setup_templot.py --find "prototype chair spacing"
   ```

[See the answer](#your-first-result) · [Connect an assistant](#ask-an-ai-assistant)

### Mac

1. Install [Python for macOS](https://www.python.org/downloads/macos/) if needed. Double-click the ZIP file in Finder to unpack it.
2. Open **Terminal**. Type `cd` followed by a space, drag the folder containing `setup_templot.py` into the window, then press **Return**.
3. Copy this line into Terminal and press **Return**.

   ```sh
   python3 -IB setup_templot.py
   ```

4. Choose your Templot file by number. Setup checks common CrossOver and Wine folders. You can also drag `templot_5.exe` from Finder into Terminal and press **Return**. Menu search only needs the file. [Check the file before you continue](#checking-your-copy-of-templot).
5. Choose **1** for menu search. Try this in the same window.

   ```sh
   python3 -IB setup_templot.py --find "prototype chair spacing"
   ```

[See the answer](#your-first-result) · [Connect an assistant](#ask-an-ai-assistant)

### Linux

1. Extract the ZIP file. In the folder containing `setup_templot.py`, right-click an empty space and choose **Open in Terminal**.
2. Paste this line with **Ctrl+Shift+V** and press **Enter**.

   ```sh
   python3 -IB setup_templot.py
   ```

3. Choose your Templot file by number or drag it into the terminal. In Bottles, browse the C drive of your Templot bottle and look inside `TEMPLOT_DEV`. With Wine, look in `~/.wine/drive_c/TEMPLOT_DEV`. [Check the file before you continue](#checking-your-copy-of-templot).
4. Choose **1** for menu search, then try this.

   ```sh
   python3 -IB setup_templot.py --find "prototype chair spacing"
   ```

### Checking your copy of Templot

Setup recognises the tested Templot **5.57.a** file. If you see **Untested version**, press **Enter** to cancel unless you trust the source of the file. If you trust it, type `trust` and press **Enter**. Setup records a fingerprint so it can warn you if the file changes later.

### Your first result

Look for **Menu search: ready** during setup. The example search on 5.57.a gives this result.

```text
real > timbering > curviform timbering > match prototype chair spacing
```

Start with **real** on the trackpad and follow the menus from left to right. Try a different search by changing the words in quotes. Some entries may be hidden or greyed out. Other versions may use different menus.

## Ask an AI assistant

You need an assistant that can start a program on your computer. A chat website alone cannot do this. Here's how to connect [Codex](https://developers.openai.com/codex/cli/).

1. Install Codex if needed. In the same terminal, run `py -IB setup_templot.py --check` on Windows or `python3 -IB setup_templot.py --check` on Mac and Linux.
2. Copy the **whole line** starting with `codex mcp add templot`, paste it back into the same window and press **Enter**. Do this once.
3. Type `codex`, press **Enter** and sign in if prompted. Try asking this question.

   > Use the Templot menu search to find “prototype chair spacing”. Which menus should I open, in order?

[Connect another assistant](docs/connection.md#connection-settings) · [Troubleshooting](#if-you-get-stuck)

## Optional desktop for screenshots and clicks

The assistant can open a temporary copy of Templot on a hidden desktop. It can read a dialogue box, click a button or show you a screenshot. Changes disappear when the session ends.

### Windows and Mac

This option uses Docker Desktop to run a separate copy of Templot with Wine. **Desktop support on Windows and Mac is experimental.** The first setup downloads Linux and Wine packages and may take several minutes. On Apple silicon the desktop needs Intel emulation. If it fails, choose menu search instead.

1. Install and start Docker Desktop for [Windows](https://docs.docker.com/desktop/setup/install/windows-install/) or [Mac](https://docs.docker.com/desktop/setup/install/mac-install/). On Windows use Linux containers.
2. Repeat setup in your extracted folder. This time choose **2** for Docker. Wait for setup to finish.
3. Run the test in the same terminal.

   **Windows PowerShell**

   ```powershell
   py -IB setup_templot.py --test
   ```

   **Mac Terminal**

   ```sh
   python3 -IB setup_templot.py --test
   ```

### Linux with Bottles or Wine

On Linux Mint 22 or Ubuntu 24.04, install the extra tools.

```sh
sudo apt update
sudo apt install bubblewrap xvfb build-essential python3-pil python3-xlib
```

For system Wine, also run `sudo apt install wine wine64 wine64-tools`. If you use Bottles, skip that command.

Run `python3 -IB setup_templot.py` again as your normal user. Choose your Bottles runner (the version of Wine used by Bottles) or **2** for system Wine. Then test it.

```sh
python3 -IB setup_templot.py --test
```

### What to expect

Wait up to 90 seconds. Look for **Templot opened successfully** and **Temporary desktop stopped**. Nothing should pop up on your own desktop. In a new chat with your connected assistant, try this.

> Open a temporary copy of Templot. Show me the welcome screen and tell me which buttons you can see. Then stop the temporary desktop.

## If you get stuck

| What you see | What to try |
| --- | --- |
| Python or `py` not found | Install Python using the link for your computer. Close and reopen the terminal. On Windows you can also try `python` instead of `py`. |
| `can't open file` | Open a terminal in the extracted folder containing `setup_templot.py`. |
| Templot has changed | If you expected an update, verify its source and run setup again. Otherwise stop and investigate. |
| Docker, Wine or permission error | Run setup again and choose **1** for menu search. Keep your computer's protections enabled. |
| No Bottles runner listed | Check [which runners include the required Wine tools](docs/connection.md#tested-setups). |

**To disconnect**, run `codex mcp remove templot` if you used Codex, then restart it. See [settings and removal](docs/connection.md#settings-and-removal).

[Suggest a feature](https://github.com/Richard-Gnitnub/templot-mcp/issues/1) or [report a problem](https://github.com/Richard-Gnitnub/templot-mcp/issues). Please include your operating system and Templot version. Issues are public. Leave out personal paths, screenshots and layout files.

Thanks to Martin Wynne and the OpenTemplot contributors for Templot. This independent helper is available under [GPL version 3 or later](LICENSE). See [credits](NOTICE.md).
