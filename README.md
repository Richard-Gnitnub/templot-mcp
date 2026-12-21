# Ask Templot 5 where to find a menu

**Templot MCP** lets you ask an AI assistant a question in plain English. The assistant can look up the answer in the copy of Templot 5 on your Linux computer.

![You ask where to match prototype chair spacing. The assistant checks the menu labels and replies with four steps. Start at real, open timbering, choose curviform timbering, then match prototype chair spacing.](docs/menu-example.svg)

**What does MCP mean?** It stands for Model Context Protocol. It gives your assistant a way to ask another program for information. Here, the assistant asks this little helper to look up a Templot menu. You just type your question.

There are two ways to use it.

- **Find a menu.** Search the words in the Templot program file. You can try this right away, even without an AI account. Templot stays closed.
- **Explore a temporary copy.** Your assistant can open Templot using Bottles or Wine, read a dialogue box, click a button and show you a picture of that window. When the session ends, the copy disappears.

**Your saved layouts stay separate.** The helper cannot work on your open layout or save changes to it. If you use an online assistant, it may send your questions, menu text and requested screenshots to its provider.

## Try your first search

You need a 64-bit Intel or AMD Linux PC, Python 3.10 or newer and your own installed 64-bit copy of **Templot 5**. These instructions are for Linux Mint 22 and Ubuntu 24.04. This is an independent community project. Templot itself is available from [the Templot website](https://templot.com/).

1. [Download the ZIP file](https://github.com/Richard-Gnitnub/templot-mcp/archive/refs/heads/main.zip). Right-click it and choose **Extract Here**. Move the extracted folder somewhere you want to keep it, such as Documents.
2. Open the folder that contains `setup_templot.py`. Right-click an empty space in that folder and choose **Open in Terminal**.
3. Copy this line, paste it into the terminal with **Ctrl+Shift+V** and press **Enter**.

   ```sh
   python3 -IB setup_templot.py
   ```

4. Choose your copy of `templot_5.exe` by number. If it is missing from the list, drag the file into the terminal and press **Enter**. [Help finding the file](#where-is-templot_5exe).
5. If you see **Untested version**, stop unless you know and trust the file's source. The helper recognises the tested copy of **5.57.a**. Other versions may have different menus or fail to open.
6. Choose **1** for menu search. Look for **Menu search: ready**. You can ignore the Codex line for now.
7. In the same terminal, try this search.

   ```sh
   python3 -IB setup_templot.py --find "prototype chair spacing"
   ```

On the tested version you should see this line.

```text
real > timbering > curviform timbering > match prototype chair spacing
```

Start with **real** on the Templot trackpad and follow each menu from left to right. Try replacing the words in quotes with `"timbering"`. This search includes entries that Templot may hide or grey out.

## Ask an AI assistant

Use an assistant that can run a helper on your computer. The example below uses the [Codex command line](https://developers.openai.com/codex/cli/). A chat website on its own cannot start this helper.

1. New to Codex? Follow [OpenAI's installation guide](https://developers.openai.com/codex/cli/) first. Then open a terminal in the extracted folder and run this line.

   ```sh
   python3 -IB setup_templot.py --check
   ```

2. Copy the **whole line** that starts with `codex mcp add templot`. Paste it back into the terminal and press **Enter** once. This registers the helper with Codex for your user account.
3. Type `codex` and press **Enter**. Sign in if prompted. In the new chat, try asking this question.

   > Use the Templot menu search to find “prototype chair spacing”. Which menus should I open, in order?

You should get the four steps in the picture above. [Other assistants and connection settings](docs/connection.md).

## Let the assistant explore a temporary copy

This part is optional. You can keep using menu search without it.

1. In the terminal, install the extra desktop tools. These commands use the Linux package manager. It may ask for your password.

   ```sh
   sudo apt update
   sudo apt install bubblewrap xvfb build-essential python3-pil python3-xlib
   ```

2. **If you use Bottles**, go to step 3. **If you use Wine installed through Linux**, also run this line.

   ```sh
   sudo apt install wine wine64 wine64-tools
   ```

3. Run setup again as your normal user. Choose the same Templot file. For Bottles, pick a listed runner. A runner is the version of Wine that Bottles uses. For system Wine, choose **2**.

   ```sh
   python3 -IB setup_templot.py
   ```

4. Test it before you ask the assistant to use it.

   ```sh
   python3 -IB setup_templot.py --test
   ```

   Wait up to 90 seconds. Look for **Templot opened successfully** and **Temporary desktop stopped**. The window opens on a separate, hidden desktop. Nothing should pop up on your screen.

5. In a new chat with your connected assistant, try this.

   > Open a temporary copy of Templot. Show me its welcome screen and tell me which buttons you can see. Then stop the temporary desktop.

## If you get stuck

### Where is templot_5.exe?

In **Bottles**, select the bottle you use for Templot and browse its C drive. Look inside `TEMPLOT_DEV`. With **Wine**, open your Home folder, press **Ctrl+H** to show hidden folders, then look in `.wine/drive_c/TEMPLOT_DEV`. Make sure you select the installed program file. The installer has a different name.

| What you see | What to try |
| --- | --- |
| `can't open file` | Open the terminal inside the extracted folder containing `setup_templot.py`. |
| `codex: command not found` | You can still use `--find`. To chat, install Codex or [connect another assistant](docs/connection.md). |
| No Bottles runners listed | Check that Bottles has a runner with the Wine tools. See [tested setups](docs/connection.md#tested-setups). |
| Templot has changed | If you expected an update, check its source and run setup again. Otherwise stop and investigate. |
| A desktop error mentions `bwrap` or permissions | Choose menu search in setup. Your computer may restrict temporary desktops. Keep those protections enabled. |
| The answer differs from your screen | Check your Templot version and the current track settings. A fresh copy starts with its own settings. |

**To disconnect**, run `codex mcp remove templot` if you used Codex, then restart it. You can remove the extracted folder and the helper's settings file at `~/.config/templot-mcp/settings.json`. Leave your Templot installation in place.

[Report a problem](https://github.com/Richard-Gnitnub/templot-mcp/issues) with your Linux version, Templot version, runner and the message you saw. Issues are public. Leave out personal paths, screenshots and layout files.

Thanks to Martin Wynne and the OpenTemplot contributors for Templot. This helper is available under [GPL version 3 or later](LICENSE). See [credits](NOTICE.md).
