# Install and connect

[Playbook](STUDIO.md) / Setup / [Readiness](READINESS.md)

**How the parts fit together**

`You → agent app and its skills → Blender Lab MCP server → Blender add-on → open scene`

The **agent app** is where you talk to the agent. Use Grok Bot, Codex, OpenCode or Claude Code. You only need one. A **skill** teaches the agent a procedure. **MCP** means Model Context Protocol. It lets the agent use tools. The server can also launch Blender in the background to inspect a saved file while the window stays as it is.

| Part | When you need it | Where it belongs |
|---|---|---|
| [Blender](https://www.blender.org/download/) | Scene work. Our tested version is 5.2.5 LTS | Your computer |
| [Python](https://www.python.org/downloads/) 3.11 or newer | Package checker, project starter and the server setup below | Your terminal |
| One agent app: Grok Bot, [Codex](https://developers.openai.com/codex/cli/), [OpenCode](https://opencode.ai/docs/) or [Claude Code](https://code.claude.com/docs/en/setup) | Talking to the agent | Your computer |
| [Blender Lab MCP](https://www.blender.org/lab/mcp-server/) 1.0.3 ([releases](https://projects.blender.org/lab/blender_mcp/releases)) | Tools for the open scene and saved files | Add-on in Blender, matching server on the agent side |
| Skills from this release | Install the ones you intend to use | Your project’s skills folder |
| [FFmpeg](https://ffmpeg.org/download.html) | Making and checking video and sound files | Your computer |
| [Editable Motion Paths](https://github.com/J4m1ns/Editable-Motion-Paths/releases/tag/v2.0.8) 2.0.8 | Only for edits using the motion path skill | Blender extension |

Animation Quality Control includes its measurements. It requires no second MCP server.

## 1 · Open a terminal and check the package

Extract the entire agent ZIP. Open the folder containing [README.md](../README.md) and [tools](../tools). On Windows, right-click empty space in that folder and choose **Open in Terminal**. On macOS or Linux, open Terminal, type `cd ` followed by the dragged folder, and press Return. Run one line at a time.

```sh
python --version
python -B tools/agent.py
```

If a command is missing, use the matching download link above and reopen the terminal. If your Python command is `py -3` on Windows or `python3` elsewhere, use that spelling wherever a line starts with `python`. Check that it reports at least 3.11. Start your agent app once and sign in if needed: Grok Bot, or `codex`, `opencode` or `claude` in a terminal.

Expect **Verified package** and the packaged skills list (including `geometry-nodes`). An **unresolved** executable means the checker could not find that application. It may still be installed. The [field guide](FIELD_GUIDE.md) shows how to point the checker at it. Confirm FFmpeg with `ffmpeg -version` when required.

## 2 · Connect your project

For an existing production, keep its layout and give the agent its root and brief. For a new project using the template, run these commands from the extracted folder. Replace MyProject with your chosen folder name. The two dots mean “one folder up.”

```sh
python -B tools/agent.py --init ../MyProject
python -B tools/agent.py --project ../MyProject
```

Expect **Project created** and **Project brief found**. MyProject now sits beside the package. Open it and fill in [PROJECT.md](../templates/project/PROJECT.md) and [USER.md](../templates/project/USER.md). [LEARNING.md](../templates/project/LEARNING.md) is for lessons along the way. [AGENTS.md](../templates/project/AGENTS.md) tells your agent app where this package is, so it reads the agent’s instructions every time. If you move the package later, correct the folder name in that file. If it already exists, use the second command to check it or choose a different new name throughout. Keep your scenes and reviews in that project.

**One command for Codex or OpenCode.** Add `--codex` and the same command also puts all twelve skills into the new project’s `.agents/skills` folder, so you do not copy them by hand in step 3:

```sh
python -B tools/agent.py --init ../MyProject --codex
```

Expect **Project created** and **Project skills copied**. By default the skill folders are copied, which works on Windows, macOS and Linux and keeps working if the project moves. For a project that already exists, run `python -B tools/agent.py --project ../MyProject --codex`. Use `--skills link` instead of `--codex` if you want the project’s `.agents/skills` to link to this package’s [skills](../skills) folder, or `--skills copy` to copy them explicitly. The command never replaces a `.agents/skills` folder that already holds different files.

## 3 · Give the agent its skills

**Codex and OpenCode in one command.** If you created the project with `--init ../MyProject --codex` in step 2, its skills are already in place; skip to the check below. For an existing project, run `python -B tools/agent.py --project ../MyProject --codex` from this package folder. If you work directly inside a clone of this repository, run `python -B tools/agent.py --link-skills` there instead (see **Link the skills from a clone** below).

Each app looks for skills in a particular folder inside your project. To do it by hand, create that folder, then copy in the skills you need from this package’s [skills](../skills) folder. Copy **whole folders** and leave the package as it is.

| Agent app | Folder in your project | How to see what it found |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills` | Type `/skills` |
| [OpenCode](https://opencode.ai/docs/skills/) | `.agents/skills` | Ask it to list its skills |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills` | Type `/` and look for the skill names |
| Grok Bot | See **Grok Bot** below | Ask it to list the Blender Agent skills it can use |

```text
MyProject/
  AGENTS.md
  PROJECT.md
  USER.md
  LEARNING.md
  .agents/
    skills/
      asset-creation/
      set-creation/
      geometry-nodes/
      stage-setup/
        SKILL.md
        agents/
        references/
        scripts/
      character-articulation/
      clip-production/
      ...
```

A folder name that starts with a dot may be hidden. Turn on hidden files in your file browser. Each skill folder must have SKILL.md directly inside it.

Start the app from your project folder and check the names. If the same skill is also installed for your whole computer, decide which one to keep before using it. Never overwrite someone else’s copy.

**Grok Bot.** Grok Bot works on your computer through its desktop app. Start from [BlenderBot on Grok Bot](https://x.ai/bot/DlalU6n6kozj38wz-SaeL) if you use Grok Bot; its setup installs this package and the Blender connection for you. Otherwise clone or download this repository:

```sh
git clone https://github.com/dansasser/blender-agent.git
```

Then ask Grok Bot to read the package’s [AGENTS.md](../AGENTS.md) and load the skills from its [skills](../skills) folder. Keep the package folder together and unchanged, and keep each film in its own project folder beside it.

**Install as a plugin instead.** Claude Code and Codex can install the bundled skills as a plugin from this repository, so you do not have to copy them into each project.

Claude Code: this repository is its own plugin marketplace, defined in [.claude-plugin/marketplace.json](../.claude-plugin/marketplace.json), with the plugin described in [.claude-plugin/plugin.json](../.claude-plugin/plugin.json). Inside Claude Code, run:

```text
/plugin marketplace add dansasser/blender-agent
/plugin install blender-agent@dansasser-blender-agent
```

Codex: the repository includes [.codex-plugin/plugin.json](../.codex-plugin/plugin.json), which packages the [skills](../skills) folder as a Codex plugin. Add the repository as a plugin marketplace, then install Blender Agent from it:

```sh
codex plugin marketplace add dansasser/blender-agent
codex plugin add blender-agent@dansasser-blender-agent
```

You can also install it from the Plugins Directory in the ChatGPT desktop app, or copy the skills as described above.

**Plugin-only or local clone.** A plugin install gives Codex the twelve skills. A local clone (or extracted release) of this repository also gives it [AGENTS.md](../AGENTS.md), the [workspace](../workspace/TOOLS.md) startup files, the playbook, [tools/ownership.py](../tools/ownership.py) and the project starter. If you install the plugin, keep a local clone too and point Codex at it, or start a project with `--init ../MyProject --codex`, so Codex reads the startup rules and can run the ownership checks. A local clone with `--link-skills`, or a project created with `--codex`, gives Codex the same skills without the plugin.

OpenCode needs no plugin. It finds skills on its own in `.agents/skills`, `.claude/skills` and `.opencode/skills`.

**Link the skills from a clone.** If you use Codex or OpenCode and work directly inside a cloned copy of this repository, link the repository’s own [skills](../skills) folder at `.agents/skills` instead of copying the skills. Run this command from the repository root. It works the same on Windows, macOS and Linux:

```sh
python -B tools/agent.py --link-skills
```

On Windows it creates a directory junction, which does not need administrator rights. On macOS and Linux it creates the relative symbolic link `../skills`. Running it again is safe. It refuses to replace a non-empty real folder or a link that points somewhere else.

To make the same link by hand:

Windows, in PowerShell:

```powershell
New-Item -ItemType Directory -Force .agents
New-Item -ItemType Junction -Path .agents\skills -Target skills
```

Windows, in Command Prompt:

```bat
mkdir .agents
cmd /c mklink /J .agents\skills skills
```

macOS or Linux:

```sh
mkdir -p .agents && ln -s ../skills .agents/skills
```

Then run `python -B tools/agent.py`. The checker accepts `.agents/skills` only when it is a symbolic link or junction that points to this repository’s own [skills](../skills) folder. It still rejects every other link and any link that points somewhere else. The repository’s [.gitignore](../.gitignore) keeps this link out of `git status`.

A plugin gives your agent the skills. It does not connect Blender, so continue with step 4.

## 4 · Start the Blender side

Use the official [Blender Lab releases](https://projects.blender.org/lab/blender_mcp/releases). Find **v1.0.3**. You need the MCP add-on ZIP for Blender and the source ZIP for the server instructions below. Keep their roles separate. The add-on requires Blender 5.1 or newer.

1. Start Blender with a new **General** file. Save any existing work first. Use **Blender logo (upper left) → About Blender** to check the version.
2. Open **Edit → Preferences → Get Extensions**. In the upper-right menu choose **Install from Disk**. Select the Blender Lab MCP add-on ZIP, still zipped. Confirm the publisher and version. See [Blender extension management](https://docs.blender.org/manual/en/latest/editors/preferences/extensions.html).
3. Open **Preferences → Add-ons** and search for **MCP**. Enable the Blender Lab entry and expand its settings. This version requires **Preferences → System → Allow Online Access** to start. If that permission is unavailable, leave the bridge stopped and resolve it with the computer owner.
4. Keep the default local-only Host and Port. Click **Start MCP Bridge Server** if stopped. Look for **Server is running**. Auto Start is optional. Keep only the intended Blender session running the bridge.

The bridge can execute Python in Blender. Connect only a trusted host, keep the listener local and stop it with **Stop MCP Server** when finished. Review requests before granting access to working files.

## 5 · Connect the agent side

If your app already lists a working Blender Lab server, go to [readiness](READINESS.md). For a new local setup, the instructions below use the [versioned Blender Lab source](https://projects.blender.org/lab/blender_mcp/src/tag/v1.0.3) and the standard MCP setup for [Codex](https://developers.openai.com/codex/mcp/), [OpenCode](https://opencode.ai/docs/mcp-servers/) and [Claude Code](https://code.claude.com/docs/en/mcp). For Grok Bot, see **Grok Bot** at the end of this section. Your app starts the server for you.

**Prepare the server.** Extract the official v1.0.3 source ZIP into its own local folder outside your project and the release. Open a terminal at the source folder where you see `mcp`. Check that `mcp/pyproject.toml` identifies Blender MCP 1.0.3. The next commands create a private Python environment named `bridge-env` and install the server in it. They require access to Python package downloads. Choose a fresh directory if that name already exists.

**Windows PowerShell**

```powershell
python -m venv bridge-env
$bridge = (Resolve-Path ./bridge-env/Scripts/python.exe).Path
& $bridge -m pip install ./mcp
& $bridge -m pip check
& $bridge -I -m blmcp --help
```

**macOS or Linux**

```sh
python3 -m venv bridge-env
bridge="$PWD/bridge-env/bin/python"
"$bridge" -m pip install ./mcp
"$bridge" -m pip check
"$bridge" -I -m blmcp --help
```

Expect no broken dependencies and help listing `stdio`. Stop if installation failed. Keep this environment in place after registration. If you close this terminal before registering the server, reopen it in the same source folder and repeat just the line that sets the bridge variable.

**Register the connection.** Stay in the terminal where you created bridge-env. List what your app already has with `codex mcp list`, `opencode mcp list` or `claude mcp list`. If there is already an entry called `blender`, test that one first. Other projects may be using it.

Find the actual Blender executable. On Windows, right-click a running Blender entry in Task Manager and choose **Open file location**. On macOS use **Show Package Contents** to find the executable inside the app. On Linux, use `command -v blender` if available. Paste the full executable location without surrounding quotes at the prompt. Keep it local.

**Windows PowerShell**

```powershell
$exe = Read-Host "Location of the Blender executable"
$exe = (Resolve-Path -LiteralPath $exe).Path
```

**macOS or Linux**

```sh
printf 'Location of the Blender executable: '
read -r exe
test -x "$exe" && echo Found
```

Now run **one** of these in the same terminal. They are the same on Windows, macOS and Linux.

**Codex**

```sh
codex mcp add blender --env "BLENDER_PATH=$exe" -- "$bridge" -I -m blmcp --transport stdio
```

**OpenCode**

```sh
opencode mcp add blender --env "BLENDER_PATH=$exe" -- "$bridge" -I -m blmcp --transport stdio
```

**Claude Code** · In the same terminal, `cd` to your project folder first. This adds the connection for that project only.

```sh
claude mcp add blender --env "BLENDER_PATH=$exe" -- "$bridge" -I -m blmcp --transport stdio
```

List the connections again and check that `blender` is there. Keep the add-on and server on matching default connection settings. **BLENDER_PATH** tells the server how to start background Blender. **BLENDER_BIN** belongs to the package checker. One setting does not configure the other.

**Grok Bot.** Grok Bot reaches programs on your computer through desktop MCP connectors. The Blender Lab MCP server runs as one of those connectors on the computer where Blender is installed. It is started the same way as above, with `-I -m blmcp --transport stdio`, and talks to your local Blender over the add-on's default local address, `127.0.0.1:9876`.

1. Install the Blender Lab MCP add-on in Blender and start its bridge, as in step 4.
2. Prepare the server in `bridge-env` as above, or install it from the official repository:

```sh
pip install git+https://projects.blender.org/lab/blender_mcp.git#subdirectory=mcp
```

3. Ask Grok Bot to add the Blender connector. Give it the full path of the server's Python (`bridge-env`, or the environment where you ran the `pip install` above), the arguments `-I -m blmcp --transport stdio`, and `BLENDER_PATH` set to your Blender executable.
4. Ask Grok Bot to list the Blender tools it can see, then continue with [readiness](READINESS.md).

Official sources: the [Blender Lab MCP server page](https://www.blender.org/lab/mcp-server/), the [Blender Lab extensions repository](https://lab.blender.org/) for the add-on, and the [Blender Lab MCP source](https://projects.blender.org/lab/blender_mcp).

## 6 · Optional motion editing

When you need the path editor, download `editable_motion_paths-2.0.8.zip` from the [author’s release](https://github.com/J4m1ns/Editable-Motion-Paths/releases/tag/v2.0.8). Use **Get Extensions → Install from Disk** as above. Confirm the installed extension name and version in Blender. Keep one matching copy in the repositories Blender can see. The editing skill can activate it for the isolated background trial. Avoid changing global preferences during a rehearsal.

## 7 · Sound apps, when you get there

You can do everything up to the voices without these. For voices and music beds, bring your own tools and name them in [PROJECT.md](../templates/project/PROJECT.md).

- **Voices:** ElevenLabs, OpenAI TTS, a local open-source voice model such as Piper or Kokoro, or recorded human voice actors.
- **Music beds:** Freesound for Creative Commons licensed music and effects, a local DAW or synthesizer, or public AI audio and music tools such as ElevenLabs Sound Effects or Suno, subject to their licenses.
- **Sound effects and finishing music:** [LoopCraft](https://github.com/storytold/loopcraft), an optional, free, open-source ArtCraft app with a built-in MCP server.
- **Mixing and mastering:** [SoundCraft](https://github.com/storytold/soundcraft), an optional, free, open-source ArtCraft app with a built-in MCP server.

If your project uses other sound or mixing apps, name them in [PROJECT.md](../templates/project/PROJECT.md). Check each tool's license before you publish.

### LoopCraft and SoundCraft: install and connect

Both are optional. Install them only if the director said yes during orientation.

**1. Install the apps.** Check the **ArtCraft Launcher** first. Download it from [getartcraft.com](https://getartcraft.com/) ([launcher releases](https://github.com/storytold/craft-launcher/releases)). It is the easiest way to install and update Crafting Apps, such as SoundCraft.

**LoopCraft** is still in active development and may not appear in the ArtCraft Launcher yet. If it is not listed in the launcher, get it directly from its open-source GitHub repository. The direct GitHub locations for both apps:

- **LoopCraft:** the [LoopCraft repository](https://github.com/storytold/loopcraft) and the [LoopCraft releases](https://github.com/storytold/loopcraft/releases), or the [LoopCraft page on getartcraft.com](https://getartcraft.com/apps/loopcraft).
- **SoundCraft:** the [SoundCraft repository](https://github.com/storytold/soundcraft) and the [SoundCraft releases](https://github.com/storytold/soundcraft/releases).

**2. Find each MCP server program.** Each app's MCP server is its command-line tool, started with the argument `mcp`. Your agent app starts it; you do not run it in a terminal yourself.

- **SoundCraft:** `soundcraft-cli` comes with the SoundCraft downloads. The Windows portable ZIP contains `soundcraft-cli.exe`, the Linux packages contain `soundcraft-cli`, and on macOS the app carries it as `SoundCraft.app/Contents/MacOS/soundcraft-cli`. Use its full path if it is not on PATH.
- **LoopCraft:** the MCP server is `loopcraft-cli`. The LoopCraft releases on GitHub are currently nightly builds, and their Windows, macOS and Linux downloads contain the desktop app but not `loopcraft-cli`, so build it from source. You need [Rust](https://rustup.rs/) 1.95 or newer (on Debian and Ubuntu, also `libasound2-dev`):

```sh
git clone https://github.com/storytold/loopcraft
cd loopcraft
cargo build --release -p loopcraft-cli
```

The program is `target/release/loopcraft-cli` (`target\release\loopcraft-cli.exe` on Windows).

**Pre-flight: check the installed CLI first.** Before registering either server, run each installed program's help to see which flags that binary actually supports:

```sh
loopcraft-cli mcp --help
soundcraft-cli mcp --help
```

The current upstream `loopcraft-cli` requires `--automation-read-root` and `--automation-write-root`. Older `loopcraft-cli` builds accept plain `loopcraft-cli mcp` without those flags, and passing the folder flags to an older build makes it treat the folder path as a project file and fail at startup with a `not a file` error. Check SoundCraft the same way.

If `mcp --help` shows that the installed binary is behind, ask the user whether to update or rebuild it from the latest [LoopCraft](https://github.com/storytold/loopcraft) (or [SoundCraft](https://github.com/storytold/soundcraft)) source. If they prefer to keep the current binary, register it with only the flags that `<cli> mcp --help` actually lists.

**3. Register the MCP servers.** Use full paths for the programs and folders. `<read-folder>` and `<write-folder>` are the project folders the agent may read from and write to.

LoopCraft requires both folder options. The server command is:

```sh
loopcraft-cli mcp --automation-read-root <read-folder> --automation-write-root <write-folder>
```

(The LoopCraft README shows a shorter `loopcraft-cli mcp`, but LoopCraft requires both `--automation-read-root` and `--automation-write-root`.)

SoundCraft, headless and kept to those folders:

```sh
soundcraft-cli mcp --automation-read-root <read-folder> --automation-write-root <write-folder>
```

SoundCraft can also work in its open window. In SoundCraft, turn on **Preferences → AI Agents → Let AI agents use this window**, then register plain `soundcraft-cli mcp` with no other arguments. If you register it that way, leave out the two folder options below.

Then register the servers with your agent app, using the commands for the one agent app you use.

**Codex**

```sh
codex mcp add loopcraft -- "<loopcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
codex mcp add soundcraft -- "<soundcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
```

**OpenCode**

```sh
opencode mcp add loopcraft -- "<loopcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
opencode mcp add soundcraft -- "<soundcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
```

**Claude Code** · `cd` to your project folder first. This adds the connection for that project only.

```sh
claude mcp add loopcraft -- "<loopcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
claude mcp add soundcraft -- "<soundcraft-cli>" mcp --automation-read-root "<read-folder>" --automation-write-root "<write-folder>"
```

**Grok Bot.** Grok Bot reaches programs on your computer through desktop MCP connectors. Ask Grok Bot to add a connector for each app. Give it the full path of `loopcraft-cli` or `soundcraft-cli` as the command, and the arguments `mcp --automation-read-root <read-folder> --automation-write-root <write-folder>`.

List the connections again (`codex mcp list`, `opencode mcp list` or `claude mcp list`), then ask the agent to list the LoopCraft and SoundCraft tools it can see.

Sources: [LoopCraft README](https://github.com/storytold/loopcraft#readme), [LoopCraft for agents](https://github.com/storytold/loopcraft/blob/main/docs/agents.md), [SoundCraft README](https://github.com/storytold/soundcraft#readme) and [SoundCraft MCP server](https://github.com/storytold/soundcraft/blob/main/docs/mcp.md).

**Next** · [Check readiness](READINESS.md) before asking the agent to edit anything.
