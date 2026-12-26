[![AI + Blender — Create, Experiment, Share](docs/assets/ai-plus-blender-banner.jpg)](https://www.facebook.com/groups/2224988858094675)

# Blender Agent

[![AI + Blender Facebook Group](https://img.shields.io/badge/Facebook%20Group-AI%20%2B%20Blender-1877F2?style=flat-square&logo=facebook&logoColor=white)](https://www.facebook.com/groups/2224988858094675)
[![Release](https://img.shields.io/badge/release-v009-0969da?style=flat-square)](https://github.com/dansasser/blender-agent/releases/tag/v009)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue?style=flat-square)](LICENSE)
![Blender 5.2 LTS](https://img.shields.io/badge/Blender-5.2%20LTS-E87D0D?style=flat-square&logo=blender&logoColor=white)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-brightgreen?style=flat-square)
![Works with](https://img.shields.io/badge/works%20with-Grok%20Bot%20%7C%20Codex%20%7C%20OpenCode%20%7C%20Claude%20Code-111827?style=flat-square)
[![Gorombo](https://img.shields.io/badge/by-Gorombo-4338ca?style=flat-square)](https://gorombo.com/)
[![BlenderBot on Grok Bot](https://img.shields.io/badge/Grok%20Bot-BlenderBot-111827?style=flat-square)](https://x.ai/bot/DlalU6n6kozj38wz-SaeL)

**A portable AI agent for Blender video production. You direct.**

Blender Agent gives an AI agent everything it needs to make videos in Blender under your direction: its instructions, eleven production skills, an illustrated playbook and a package checker. It connects to Blender through the Blender Lab MCP server and runs in Grok Bot, Codex, OpenCode or Claude Code. It sets up and checks assets and stages, builds facial rigs and expressions, animates characters, measures motion quality, renders and assembles clips, and handles voices, sound design and the final mix. It shows you a few seconds at a time and waits for your approval before moving on.

**[Read the illustrated playbook](https://dansasser.github.io/blender-agent/playbook/Studio.html)** · [Markdown edition](playbook/STUDIO.md) · [Install and connect](playbook/SETUP.md)

The illustrated playbook opens live at [dansasser.github.io/blender-agent/playbook/Studio.html](https://dansasser.github.io/blender-agent/playbook/Studio.html). The offline single-file copy is also in the repo at [playbook/Studio.html](playbook/Studio.html). All the pictures and guides are inside it, so that one file works offline. On GitHub, download it or open the repository copy from your computer.

> **[Join the AI + Blender Facebook Group](https://www.facebook.com/groups/2224988858094675)** — Need setup help, answers, or guidance on your Blender + AI workflow? Join the community to ask questions, get feedback, and share what you're creating.

## BlenderBot on Grok Bot

The fastest way to start in Grok Bot is to install **BlenderBot**: [BlenderBot on Grok Bot](https://x.ai/bot/DlalU6n6kozj38wz-SaeL).

Install it and, on first open, its built-in `getting-started` onboarding takes over. It checks your Blender installation, guides you through installing and connecting the public Blender Lab MCP server, pulls this `dansasser/blender-agent` toolkit intact onto your computer, and asks once whether you want the optional ArtCraft companion apps. From there, you direct and BlenderBot produces.

## What's inside

- **Agent instructions** in [AGENTS.md](AGENTS.md), plus the agent's [workspace](workspace/SOUL.md): who it is, how it talks, its job and its limits.
- **Eleven skills**, from creating assets and sets to the final mix.
- **The playbook**, an illustrated guide to the ten parts of a production.
- **A project starter** in [templates/project](templates/project/PROJECT.md), so every film gets its own brief, preferences and learning record.
- **A package checker**, [tools/agent.py](tools/agent.py), which confirms the release is complete and unchanged.

| Skill | Job |
|---|---|
| [`asset-creation`](skills/asset-creation/SKILL.md) | Build reusable assets in two lanes with gray-form gates |
| [`set-creation`](skills/set-creation/SKILL.md) | Build and assemble reusable sets and environments |
| [`stage-setup`](skills/stage-setup/SKILL.md) | Assemble and reset the stage |
| [`facial-rigging-and-expressions`](skills/facial-rigging-and-expressions/SKILL.md) | Faces and expressions |
| [`character-articulation`](skills/character-articulation/SKILL.md) | Bodies, hands, feet and props |
| [`editable-motion-paths`](skills/editable-motion-paths/SKILL.md) | Adjust existing motion on a copy |
| [`animation-quality-control`](skills/animation-quality-control/SKILL.md) | Measure grips, sliding and contact |
| [`clip-production`](skills/clip-production/SKILL.md) | Draft, join, lock and check clips |
| [`voice-production`](skills/voice-production/SKILL.md) | Cast and record voices |
| [`sound-design`](skills/sound-design/SKILL.md) | Design sound effects timed to picture |
| [`mix-and-master`](skills/mix-and-master/SKILL.md) | Mix, music and master |

## What you need

You supply Blender, the connection to it and one agent app. Voices, effects and mixing need their own separate apps. The [technology stack](docs/TOOL_STACK.md) lists versions.

- Python 3.11 or newer
- Blender 5.2.5 LTS (tested version)
- Blender Lab MCP 1.0.3
- Grok Bot, Codex, OpenCode or Claude Code
- FFmpeg with ffprobe, for clips and sound

## Optional companion tools (ArtCraft Crafting Apps)

[ArtCraft](https://getartcraft.com/) makes the Crafting Apps, a suite of free, open-source creative tools. You can browse and install the whole suite from [getartcraft.com](https://getartcraft.com/) or the [storytold GitHub organization](https://github.com/storytold).

- [LoopCraft](https://github.com/storytold/loopcraft) designs sound effects and music.
- [SoundCraft](https://github.com/storytold/soundcraft) places, mixes and masters multitrack sound.

Both work well alongside Blender for sound design, music and mixing, and both have built-in MCP servers, so an agent can drive them directly. Other Crafting Apps, such as PhotoCraft, TextureCraft and MaterialCraft, can help with images, textures and materials for your scenes.

These tools are optional. If you prefer, name another audio tool in your project brief. For voices, bring your own voice or text-to-speech tool, such as ElevenLabs, OpenAI TTS, a local open-source model such as Piper or Kokoro, or recorded human voices. See the [technology stack](docs/TOOL_STACK.md) and [setup guide](playbook/SETUP.md) for details.

## Install as a plugin

If you use Claude Code or Codex, you can install the eleven [skills](skills) as a plugin straight from this repository instead of copying them into a project.

**Claude Code.** This repository is its own plugin marketplace, defined in [.claude-plugin/marketplace.json](.claude-plugin/marketplace.json), with the plugin described in [.claude-plugin/plugin.json](.claude-plugin/plugin.json). Inside Claude Code, run:

```text
/plugin marketplace add dansasser/blender-agent
/plugin install blender-agent@dansasser-blender-agent
```

**Codex.** The repository includes [.codex-plugin/plugin.json](.codex-plugin/plugin.json), which packages the [skills](skills) folder as a Codex plugin. Add the repository as a plugin marketplace, then install Blender Agent from it:

```sh
codex plugin marketplace add dansasser/blender-agent
codex plugin add blender-agent@dansasser-blender-agent
```

You can also install it from the Plugins Directory in the ChatGPT desktop app, or keep copying the skills into your project as [playbook/SETUP.md](playbook/SETUP.md) describes. Codex also reads [AGENTS.md](AGENTS.md) when it works inside the package or a project.

**OpenCode** needs no plugin. It finds skills on its own in `.agents/skills`, `.claude/skills` and `.opencode/skills`, and reads [AGENTS.md](AGENTS.md).

A plugin gives your agent the skills and instructions. It does not connect Blender. You still set up the Blender Lab MCP server on your computer by following [playbook/SETUP.md](playbook/SETUP.md).

## Quick start

Download the release ZIP, or clone the repository:

```sh
git clone https://github.com/dansasser/blender-agent.git
cd blender-agent
```

Check the package, then start a new film project beside it:

```sh
python -B tools/agent.py
python -B tools/agent.py --init ../MyProject
```

Expect **Verified package v009** and the eleven packaged skills. Then follow [Install and connect](playbook/SETUP.md) to add the skills to your project and connect Blender, and use the [readiness checks](playbook/READINESS.md) before asking the agent to edit anything.

Keep this folder together and unchanged. Your films live in their own folders.

## Where to go

| Where you are | Go to |
|---|---|
| New computer or new to Blender | [Install and connect](playbook/SETUP.md) |
| Everything is installed | [Check readiness](playbook/READINESS.md) |
| Ready to start a film | [Check your assets](playbook/STUDIO.md#2-asset-library) |
| Looking at a movement | [How to review it](playbook/ARTICULATION_REVIEW.md) |
| Something is broken | [Field guide](playbook/FIELD_GUIDE.md) |
| Want answers, guidance, or to share your work | [Join the AI + Blender Facebook Group](https://www.facebook.com/groups/2224988858094675) |

## Repository layout

```text
AGENTS.md          instructions the agent reads first
workspace/         the agent's tools, persona, role, user and security rules
skills/            the eleven skills, with references and helper scripts
playbook/          illustrated playbook (Studio.html), setup, readiness and field guide
templates/project/ starter files for a new film project
tools/agent.py     package checker and project starter
docs/              technology stack and images
manifest.json      SHA-256 of every packaged file, used by the checker
.claude-plugin/    Claude Code plugin and marketplace manifests
.codex-plugin/     Codex plugin manifest
LICENSE            MIT License
```

## Credits and attribution

The motion measurements include code from another project, with its [license](skills/animation-quality-control/scripts/upstream/LICENSE) and [notice](skills/animation-quality-control/scripts/upstream/NOTICE.md). [Editable Motion Paths](https://github.com/J4m1ns/Editable-Motion-Paths) is an optional extension by its own author and is not included.

The mesh-health check [qa_check.py](skills/asset-creation/scripts/qa_check.py) and the camera framing check [camera_frame.py](skills/clip-production/scripts/camera_frame.py) are adapted from [blender-skills](https://github.com/EL4CTEO/blender-skills) by EL4CTEO (MIT License, Copyright (c) 2026 EL4CTEO). They are standalone versions with the shared helpers they use included in each file. The upstream license text is kept in [blender-skills-LICENSE](skills/asset-creation/scripts/blender-skills-LICENSE).

## About the author

Blender Agent was created by [Daniel T. Sasser II](https://github.com/dansasser) for [Gorombo](https://gorombo.com/). [Gorombo](https://gorombo.com/) is a local Oklahoma company that develops AI software and provides AI consulting and phone answering services for local businesses.

- [Dan on GitHub](https://github.com/dansasser)
- [Gorombo](https://gorombo.com/)
- [Issues](https://github.com/dansasser/blender-agent/issues)
- [AI + Blender Facebook Group](https://www.facebook.com/groups/2224988858094675)

## License

Blender Agent is released under the MIT License. See [LICENSE](LICENSE).
