# Explore Templot 5 with an AI assistant

[![Python line coverage for the Linux offline tests](docs/coverage.svg)](docs/connection.md#test-coverage)

Ask in plain English and an assistant can find a menu, compare turnout sizes or [model a crossover](#3-model-a-crossover). You can also **search menus without AI** on Windows, Mac and Linux.

**MCP** stands for Model Context Protocol. It's the connection that lets an assistant use this helper. For the last two examples, the assistant opens a temporary copy of Templot on a separate desktop. **Your saved layouts stay separate.**

[Get started](#get-started) · [Windows](#windows) · [Mac](#mac) · [Linux](#linux) · [Suggest a feature](https://github.com/Richard-Gnitnub/templot-mcp/issues/1)

## Three things to try

### 1. Find a menu

![Ask where to match prototype chair spacing. Follow real, timbering, curviform timbering, then match prototype chair spacing.](docs/menu-example.svg)

Templot can stay closed. The helper looks up the menu names in your copy of Templot 5. For the same answer without an assistant, search for `prototype chair spacing`.

### 2. Compare two turnout sizes

![In EM gauge with a straight main road, Templot showed a smallest radius of 1,491 mm for a right-hand REA B-7 and 2,050 mm for a right-hand REA B-8. Only the B-8 met the 1,500 mm minimum.](docs/radius-example.svg)

With the [optional desktop](#optional-desktop-for-screenshots-and-clicks), you can ask the assistant to try both sizes and read the figures from Templot.

> I model in EM. Compare right-hand REA B-7 and B-8 turnouts with straight main roads. Which meets my minimum radius of 1,500 mm? Show me where you found the figures.

In our test, the **B-7 fell short by 9 mm**. The **B-8 met the minimum**. These readings apply to the settings above. Ask for a fresh comparison if you change the gauge or curve the main road.

### 3. Model a crossover

![Templot 5.57.a trackpad screenshot showing two right-hand REA B-8 turnouts forming an EM crossover on 44.67 mm track centres, representing 11 ft 2 in at full size.](docs/crossover-example.png)

[See the full Templot screen](docs/em-trackpad.png) with the EM gauge, turnout size and smallest radius in the top left.

> In a temporary copy of Templot, make an EM crossover with a six-foot way. Use right-hand REA B-8 turnouts with straight main roads. Show me both turnouts on the trackpad and explain each step. Then close the temporary copy.

The **six-foot way** is the gap between the two tracks on the real railway. For this straight double track, the centres are 11 ft 2 in apart at full size. In EM that gives [44.67 mm between track centres](https://85a.uk/templot/archive/topics/topic_2179.php).

**Want to keep the crossover?** The helper discards the model when the session ends. Follow the steps in your own copy of Templot and save it there.

<details>
<summary>See the steps we tried in Templot 5.57.a on Linux with Bottles</summary>

1. On the trackpad, open **gauge** and choose **EM**.
2. Open **template** and choose **new template (quick set)**. Select **RH right-hand** and **straight**.
3. Choose **REA B-7** and click **preview**. Read **smallest radius now** in the information panel. Repeat with **REA B-8**.
4. Leave **REA B-8** selected. Click **zoom to fit**, then **OK**.
5. Click **crossover** on the toolbar. In the spacing window, select **6ft** if needed. Check that **TS CENTRES** shows **model 44.67 mm**, then click **continue 44.67 mm**.
6. Zoom out until both turnouts are visible.

</details>

The assistant can read dialogue boxes, click buttons, use navigation keys and take screenshots. The helper cannot drag track, type in measurements or open your saved plans. An online assistant may send your questions, menu text and screenshots to its provider.

## Get started

**You or your AI assistant must create a virtual environment (`.venv`) first.** It keeps Python packages separate. Setup doesn’t create it automatically.

[Download the ZIP file](https://github.com/Richard-Gnitnub/templot-mcp/archive/refs/heads/main.zip). You need Python 3.10 or newer and your own 64-bit `templot_5.exe` from [Templot](https://templot.com/). Menu search is free and needs no AI account or Docker.

The commands below use `.venv` directly. No activation needed.

[Windows](#windows) · [Mac](#mac) · [Linux](#linux)

### Windows

Install [Python for Windows](https://www.python.org/downloads/windows/) if needed. Right-click the ZIP file and choose **Extract All**. Open the folder containing `setup_templot.py`. In the File Explorer address bar, type `powershell` and press **Enter**.

1. **Create `.venv` once per folder.** Paste this line and press **Enter**.

   ```powershell
   py -m venv .venv
   ```

2. Run setup using `.venv`.

   ```powershell
   .\.venv\Scripts\python.exe -IB setup_templot.py
   ```

3. Select your Templot file by number. If it is missing, paste its full path. A common location is `C:\TEMPLOT_DEV\templot_5.exe`. [Check the file before you continue](#checking-your-copy-of-templot).
4. Choose **1** for menu search. In the same PowerShell window, try this.

   ```powershell
   .\.venv\Scripts\python.exe -IB setup_templot.py --find "prototype chair spacing"
   ```

[See the answer](#your-first-result) · [Connect an assistant](#ask-an-ai-assistant)

### Mac

Install [Python for macOS](https://www.python.org/downloads/macos/) if needed. Double-click the ZIP file in Finder. Open **Terminal**. Type `cd` followed by a space, drag the folder containing `setup_templot.py` into the window, then press **Return**.

1. **Create `.venv` once per folder.** Paste this line and press **Return**.

   ```sh
   python3 -m venv .venv
   ```

2. Run setup using `.venv`.

   ```sh
   .venv/bin/python -IB setup_templot.py
   ```

3. Choose your Templot file by number. Setup checks common CrossOver and Wine folders. You can also drag `templot_5.exe` from Finder into Terminal and press **Return**. [Check the file before you continue](#checking-your-copy-of-templot).
4. Choose **1** for menu search. Try this in the same window.

   ```sh
   .venv/bin/python -IB setup_templot.py --find "prototype chair spacing"
   ```

[See the answer](#your-first-result) · [Connect an assistant](#ask-an-ai-assistant)

### Linux

Extract the ZIP file. In the folder containing `setup_templot.py`, right-click an empty space and choose **Open in Terminal**.

1. **Create `.venv` once per folder.** Paste with **Ctrl+Shift+V** and press **Enter**.

   ```sh
   python3 -m venv .venv
   ```

2. Run setup using `.venv`.

   ```sh
   .venv/bin/python -IB setup_templot.py
   ```

3. Choose your Templot file by number or drag it into the terminal. In Bottles, browse the C drive of your Templot bottle and look inside `TEMPLOT_DEV`. With Wine, look in `~/.wine/drive_c/TEMPLOT_DEV`. [Check the file before you continue](#checking-your-copy-of-templot).
4. Choose **1** for menu search, then try this.

   ```sh
   .venv/bin/python -IB setup_templot.py --find "prototype chair spacing"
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

1. Install Codex if needed. If you connected it before creating `.venv`, run `codex mcp remove templot` first.
2. Find the line starting with `codex mcp add templot` in the setup results. To show it again, run this in the helper folder.

   **Windows PowerShell**

   ```powershell
   .\.venv\Scripts\python.exe -IB setup_templot.py --check
   ```

   **Mac and Linux**

   ```sh
   .venv/bin/python -IB setup_templot.py --check
   ```

3. Copy the **whole `codex mcp add templot` line**, paste it into the terminal and press **Enter**. Codex will use `.venv` each time.
4. Type `codex`, press **Enter** and sign in if prompted. Try asking this question.

   > Use the Templot menu search to find “prototype chair spacing”. Which menus should I open, in order?

[Connect another assistant](docs/connection.md#connection-settings) · [Troubleshooting](#if-you-get-stuck)

## Optional desktop for screenshots and clicks

The assistant can open a temporary copy of Templot on a hidden desktop. Use this option to [compare turnout sizes](#2-compare-two-turnout-sizes) or [model a crossover](#3-model-a-crossover). Changes disappear when the session ends.

### Windows and Mac

This option uses Docker Desktop to run a separate copy of Templot with Wine. **Desktop support on Windows and Mac is experimental.** The first setup downloads Linux and Wine packages and may take several minutes. On Apple silicon the desktop needs Intel emulation. If it fails, choose menu search instead.

1. Install and start Docker Desktop for [Windows](https://docs.docker.com/desktop/setup/install/windows-install/) or [Mac](https://docs.docker.com/desktop/setup/install/mac-install/). On Windows use Linux containers.
2. Run setup again using your existing `.venv` ([Windows](#windows) or [Mac](#mac), step 2). Select your Templot file and choose **2** for Docker.
3. Run the test in the same terminal.

   **Windows PowerShell**

   ```powershell
   .\.venv\Scripts\python.exe -IB setup_templot.py --test
   ```

   **Mac Terminal**

   ```sh
   .venv/bin/python -IB setup_templot.py --test
   ```

### Linux with Bottles or Wine

Only the optional desktop needs these system-wide packages. On Linux Mint 22 or Ubuntu 24.04, run the following commands.

```sh
sudo apt update
sudo apt install bubblewrap xvfb build-essential python3-pil python3-xlib
```

For system Wine, also run `sudo apt install wine wine64 wine64-tools`. If you use Bottles, skip that command.

Run `.venv/bin/python -IB setup_templot.py` again as your normal user. Choose your Bottles runner (the version of Wine used by Bottles) or **2** for system Wine. Then test it.

```sh
.venv/bin/python -IB setup_templot.py --test
```

### What to expect

Wait up to 90 seconds. Look for **Templot opened successfully** and **Temporary desktop stopped**. Nothing should pop up on your own desktop. In a new chat with your connected assistant, try this.

> Open a temporary copy of Templot. Show me the welcome screen and tell me which buttons you can see. Then stop the temporary desktop.

## If you get stuck

| What you see | What to try |
| --- | --- |
| Python or `py` not found | Install Python using the link for your computer. Close and reopen the terminal. On Windows you can also try `python` instead of `py`. |
| `venv` or `ensurepip` missing on Ubuntu or Linux Mint | Run `sudo apt install python3-venv`, then repeat [Linux step 1](#linux). |
| `can't open file` | Open a terminal in the extracted folder containing `setup_templot.py`. |
| Templot has changed | If you expected an update, verify its source and run setup again. Otherwise stop and investigate. |
| Docker, Wine or permission error | Run setup again and choose **1** for menu search. Keep your computer's protections enabled. |
| No Bottles runner listed | Check [which runners include the required Wine tools](docs/connection.md#tested-setups). |

**To disconnect**, run `codex mcp remove templot` if you used Codex, then restart it. See [settings and removal](docs/connection.md#settings-and-removal).

[Suggest a feature](https://github.com/Richard-Gnitnub/templot-mcp/issues/1) or [report a problem](https://github.com/Richard-Gnitnub/templot-mcp/issues). Please include your operating system and Templot version. Issues are public. Leave out personal paths, screenshots and layout files.

Thanks to Martin Wynne and the OpenTemplot contributors for Templot. This independent helper is available under [GPL version 3 or later](LICENSE). See [credits](NOTICE.md).
