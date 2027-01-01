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

**A portable AI production studio for Blender. You direct.**

Blender Agent turns an AI coding assistant into a disciplined Blender production pipeline under your direction: startup rules, twelve modular production skills, deterministic Python verification gates, an illustrated playbook, and a package integrity checker. It connects to Blender 5.2 LTS through the Blender Lab MCP server and runs in Grok Bot, Codex, OpenCode, or Claude Code.

Instead of letting an agent improvise unreviewed one-shot scripts that append duplicate geometry, bloat VRAM, or burn context tokens re-describing scenes, Blender Agent enforces a real studio workflow—from single-asset flyers and product renders on minimal studio sets up to multi-shot animated films with audio and final mix.

**[Read the illustrated playbook](https://dansasser.github.io/blender-agent/playbook/Studio.html)** · [Markdown edition](playbook/STUDIO.md) · [Install and connect](playbook/SETUP.md)

The illustrated playbook opens live at [dansasser.github.io/blender-agent/playbook/Studio.html](https://dansasser.github.io/blender-agent/playbook/Studio.html). The offline single-file copy is also in the repo at [playbook/Studio.html](playbook/Studio.html). All the pictures and guides are inside it, so that one file works offline. On GitHub, download it or open the repository copy from your computer.

> **[Join the AI + Blender Facebook Group](https://www.facebook.com/groups/2224988858094675)** — Need setup help, answers, or guidance on your Blender + AI workflow? Join the community to ask questions, get feedback, and share what you're creating.

## BlenderBot on Grok Bot

The fastest way to start in Grok Bot is to install **BlenderBot**: [BlenderBot on Grok Bot](https://x.ai/bot/DlalU6n6kozj38wz-SaeL).

Install it and, on first open, its built-in `getting-started` onboarding takes over. It checks your Blender installation, guides you through installing and connecting the public Blender Lab MCP server, pulls this `dansasser/blender-agent` toolkit intact onto your computer, and asks once whether you want the optional ArtCraft companion apps. From there, you direct and BlenderBot produces.

## How the whole system works

Blender Agent is built around five connected pillars so work stays predictable, inspectable, and cheap to revise:

1. **Staged visual gates before polish:** [asset-creation](skills/asset-creation/SKILL.md) forks into **Quick Blockout** or **Professional Asset Build**, stopping at neutral gray clay multi-angle turnarounds (rendered non-destructively via [asset_review.py](skills/asset-creation/scripts/asset_review.py)) and building articulated characters as separate articulation-ready clay pieces before lookdev, grooming, or rigging. Mesh health is verified automatically by [qa_check.py](skills/asset-creation/scripts/qa_check.py).
2. **Single-source-of-truth Asset Ownership Contract:** Every scene—whether a full multi-asset location or a single-asset flyer/product shot on a minimal studio set master—links approved canonical masters (`<id>_approved.blend`) with relative `//` paths via [place_asset.py](skills/stage-setup/scripts/place_asset.py) and minimal Library Overrides for animatable rigs/controls. Production appends are forbidden. Master updates and rollbacks run atomically through [promote.py](skills/asset-creation/scripts/promote.py) with compatibility signature checks and stale-render tracking in [production-registry.json](templates/project/production-registry.json), enforced by [ownership.py](tools/ownership.py).
3. **Instanced Geometry Nodes for repeated, modular, and scattered builds:** Whenever an asset or set master needs **2+ repeated, modular, or scattered copies** (foliage, rocks, clutter, tiles, shelving stock, seating rows, fences, streetlights, cables), [geometry-nodes](skills/geometry-nodes/SKILL.md) builds non-destructive Blender 5.2+ modifiers via [build_geometry_nodes.py](skills/geometry-nodes/scripts/build_geometry_nodes.py) (`surface-scatter`, `grid-array`, `curve-distribute`) fed by `place_asset.py --source-only` linked masters. Outputs stay as unrealized instances (undocumented `Realize Instances` is hard-blocked), verified by [geometry_nodes_check.py](skills/geometry-nodes/scripts/geometry_nodes_check.py) and [set_check.py](skills/set-creation/scripts/set_check.py). Unique hero props and individually rigged/animated characters stay direct linked overrides.
4. **Reusable stages & verifiable resets:** [set-creation](skills/set-creation/SKILL.md) builds and audits the environment first; [stage-setup](skills/stage-setup/SKILL.md) establishes story-time-zero marks, contacts, and reload proofs with [stage_tools.py](skills/stage-setup/scripts/stage_tools.py) and [revision.py](skills/stage-setup/scripts/revision.py).
5. **Visual-first pyramid clip review:** [clip-production](skills/clip-production/SKILL.md) verifies framing across shots with [camera_frame.py](skills/clip-production/scripts/camera_frame.py) and renders half-size visual-only drafts through [draft.py](skills/clip-production/scripts/draft.py) in a `10s -> 30s -> 60s` block-approval pyramid, re-rendering only changed frames and adding sound and full-resolution exports only after visual cuts are approved.

## Token & GPU/VRAM Efficiency

The architecture is designed from the ground up to save both **LLM context tokens** and **GPU memory / render time**:

- **Lower token usage across the whole workflow:**
  - **Pointer-based startup instead of prompt bloat:** [AGENTS.md](AGENTS.md) and the compact [workspace](workspace/TOOLS.md) files route the agent to the specific skill it needs instead of duplicating the entire playbook into every turn.
  - **Compact JSON gates instead of raw scene dumps:** [ownership.py](tools/ownership.py), [qa_check.py](skills/asset-creation/scripts/qa_check.py), [camera_frame.py](skills/clip-production/scripts/camera_frame.py), [set_check.py](skills/set-creation/scripts/set_check.py), and [geometry_nodes_check.py](skills/geometry-nodes/scripts/geometry_nodes_check.py) run in background Blender and return concise structured reports rather than dumping Outliner trees into context.
  - **Parametric Geometry Nodes instead of placement loops:** Adjusting density, spacing, count, exclusion radius, or seed on a modifier takes one exposed input edit instead of regenerating and tracking dozens or hundreds of Python-created objects.
  - **Surgical revisions instead of rebuilds:** Minimal Library Overrides, [promote.py](skills/asset-creation/scripts/promote.py) compatibility checks, and frame-range re-renders in [draft.py](skills/clip-production/scripts/draft.py) avoid tearing down and re-authoring working scenes.
- **Lower GPU VRAM & faster scene sync:**
  - **Unrealized Geometry Nodes instancing:** Each linked prop mesh uploads to the GPU once and is reused across every instanced copy, enforced by blocking undocumented `Realize Instances` in [ownership.py](tools/ownership.py).
  - **Built-in hero exclusion & camera distance culling:** [build_geometry_nodes.py](skills/geometry-nodes/scripts/build_geometry_nodes.py) exposes `Excluder` / `Exclude Radius` and optional `Camera Cull` / `Cull Distance` directly on the modifier so off-range instances do not waste shading work.
  - **Relative library linking & staged low-cost previews:** Shared masters prevent duplicated meshes and textures across scenes, while neutral gray clay turnarounds and half-size visual-only drafts catch silhouette, layout, and timing errors before expensive full-resolution renders.

## What's inside

- **Agent instructions** in [AGENTS.md](AGENTS.md), plus the agent's [workspace](workspace/SOUL.md) ([TOOLS.md](workspace/TOOLS.md), [ROLE.md](workspace/ROLE.md), [USER.md](workspace/USER.md), [SECURITY.md](workspace/SECURITY.md)): who it is, how it talks, its job and its limits.
- **Twelve production skills**, from assets, sets, and Geometry Nodes instancing through staging, rigging, animation, clips, and audio.
- **Deterministic validators & proof suites:** [tools/ownership.py](tools/ownership.py), [tests/ownership_fixtures/run_proof.py](tests/ownership_fixtures/run_proof.py), and [tests/geometry_nodes_fixtures/run_proof.py](tests/geometry_nodes_fixtures/run_proof.py).
- **The playbook:** an illustrated guide in [playbook/Studio.html](playbook/Studio.html) and [playbook/STUDIO.md](playbook/STUDIO.md), plus [SETUP.md](playbook/SETUP.md), [READINESS.md](playbook/READINESS.md), [FIELD_GUIDE.md](playbook/FIELD_GUIDE.md), and [ARTICULATION_REVIEW.md](playbook/ARTICULATION_REVIEW.md).
- **A project starter** in [templates/project](templates/project/PROJECT.md) (including [production-registry.json](templates/project/production-registry.json)), so every production gets its own brief, preferences, registry, and learning record.
- **A package checker**, [tools/agent.py](tools/agent.py), which verifies [manifest.json](manifest.json) and [config/agent.json](config/agent.json) so the release stays complete and unchanged.

| Skill | Job |
|---|---|
| [`asset-creation`](skills/asset-creation/SKILL.md) | Build reusable assets in two lanes with articulated gray-form gates, QA checks, and atomic promotion |
| [`set-creation`](skills/set-creation/SKILL.md) | Build and assemble reusable sets, environments, and minimal studio sets with relative links |
| [`geometry-nodes`](skills/geometry-nodes/SKILL.md) | Build instanced Blender 5.2+ Geometry Nodes setups for 2+ repeated, modular, or scattered elements |
| [`stage-setup`](skills/stage-setup/SKILL.md) | Link masters with minimal Library Overrides, establish opening marks, and prove clean resets |
| [`facial-rigging-and-expressions`](skills/facial-rigging-and-expressions/SKILL.md) | Faces, controls, and expression review |
| [`character-articulation`](skills/character-articulation/SKILL.md) | Bodies, hands, feet, props, and minimal override boundaries |
| [`editable-motion-paths`](skills/editable-motion-paths/SKILL.md) | Adjust existing motion on a safe trial copy |
| [`animation-quality-control`](skills/animation-quality-control/SKILL.md) | Measure grips, sliding, drift, and contact |
| [`clip-production`](skills/clip-production/SKILL.md) | Frame-check, draft, join, lock, and verify clips in a visual-first pyramid loop |
| [`voice-production`](skills/voice-production/SKILL.md) | Cast and record voices |
| [`sound-design`](skills/sound-design/SKILL.md) | Design sound effects timed to picture |
| [`mix-and-master`](skills/mix-and-master/SKILL.md) | Mix, music, and master |

## What you need

You supply Blender, the connection to it, and one agent app. Voices, effects, and mixing use their own separate apps. The [technology stack](docs/TOOL_STACK.md) lists versions.

- Python 3.11 or newer
- Blender 5.2.5 LTS (tested version)
- Blender Lab MCP 1.0.3
- Grok Bot, Codex, OpenCode, or Claude Code
- FFmpeg with ffprobe, for clips and sound

## Optional companion tools (ArtCraft Crafting Apps)

[ArtCraft](https://getartcraft.com/) makes the Crafting Apps, a suite of free, open-source creative tools. You can browse and install the whole suite from [getartcraft.com](https://getartcraft.com/) or the [storytold GitHub organization](https://github.com/storytold).

- [LoopCraft](https://github.com/storytold/loopcraft) designs sound effects and music.
- [SoundCraft](https://github.com/storytold/soundcraft) places, mixes, and masters multitrack sound.

Both work well alongside Blender for sound design, music, and mixing, and both have built-in MCP servers, so an agent can drive them directly. Other Crafting Apps, such as PhotoCraft, TextureCraft, and MaterialCraft, can help with images, textures, and materials for your scenes.

These tools are optional. If you prefer, name another audio tool in your project brief. For voices, bring your own voice or text-to-speech tool, such as ElevenLabs, OpenAI TTS, a local open-source model such as Piper or Kokoro, or recorded human voices. See the [technology stack](docs/TOOL_STACK.md) and [setup guide](playbook/SETUP.md) for details.

## Install as a plugin

If you use Claude Code or Codex, you can install the bundled [skills](skills) as a plugin straight from this repository instead of copying them into a project.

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

**OpenCode** needs no plugin. It finds skills on its own in `.agents/skills`, `.claude/skills`, and `.opencode/skills`, and reads [AGENTS.md](AGENTS.md).

A plugin gives your agent the skills and instructions. It does not connect Blender. You still set up the Blender Lab MCP server on your computer by following [playbook/SETUP.md](playbook/SETUP.md).

## Quick start

Download the release ZIP, or clone the repository:

```sh
git clone https://github.com/dansasser/blender-agent.git
cd blender-agent
```

Check the package, then start a new production folder beside it:

```sh
python -B tools/agent.py
python -B tools/agent.py --init ../MyProject
```

Expect **Verified package v009** and the packaged skills list. Then follow [Install and connect](playbook/SETUP.md) to add the skills to your project and connect Blender, and use the [readiness checks](playbook/READINESS.md) before asking the agent to edit anything.

Keep this folder together and unchanged. Your productions live in their own folders.

## Using with Codex

Codex reads [AGENTS.md](AGENTS.md) as soon as it opens this repository. The **Codex & CLI Agent First-Run Setup** section there tells it exactly how to verify the package, wire the twelve skills, and check the Blender MCP connection. The one-command options are:

- **Work inside this clone:** `python -B tools/agent.py --link-skills` links `.agents/skills` to the repository’s [skills](skills) folder, so Codex finds every skill with `/skills`.
- **Start a project beside the repository:** `python -B tools/agent.py --init ../MyProject --codex` creates the project and copies all twelve skills into `../MyProject/.agents/skills` in one step. For an existing project, use `python -B tools/agent.py --project ../MyProject --codex`.
- **Install the Codex plugin:** `codex plugin marketplace add dansasser/blender-agent`, then `codex plugin add blender-agent@dansasser-blender-agent`. The plugin installs the skills only, so keep a local clone for [AGENTS.md](AGENTS.md), the [workspace](workspace/TOOLS.md) files, and [tools/ownership.py](tools/ownership.py).

Then run `codex mcp list` to confirm `blender` is connected. Details for each agent app are in [Install and connect](playbook/SETUP.md).

## Where to go

| Where you are | Go to |
|---|---|
| New computer or new to Blender | [Install and connect](playbook/SETUP.md) |
| Everything is installed | [Check readiness](playbook/READINESS.md) |
| Ready to start a production | [Check your assets](playbook/STUDIO.md#2-asset-library) |
| Building repeated/modular/scattered dressing | [Geometry Nodes skill](skills/geometry-nodes/SKILL.md) |
| Looking at a movement | [How to review it](playbook/ARTICULATION_REVIEW.md) |
| Something is broken | [Field guide](playbook/FIELD_GUIDE.md) |
| Want answers, guidance, or to share your work | [Join the AI + Blender Facebook Group](https://www.facebook.com/groups/2224988858094675) |

## Repository layout

```text
AGENTS.md          startup & post-compaction rules the agent reads first
workspace/         the agent's tools, persona, role, user, and security rules
config/            package configuration (agent.json)
skills/            production skills, references, and Blender 5.2+ helper scripts
playbook/          illustrated playbook (Studio.html), setup, readiness, and field guide
templates/project/ starter files and production-registry.json for a new project
tools/             package checker (agent.py) and Asset Ownership Contract validator (ownership.py)
tests/             synthetic Blender 5.2+ proof suites (ownership and Geometry Nodes)
docs/              technology stack and images
manifest.json      SHA-256 of every packaged file, used by tools/agent.py
.claude-plugin/    Claude Code plugin and marketplace manifests
.codex-plugin/     Codex plugin manifest
LICENSE            MIT License
```

## Contributing

Work on a branch and open a pull request against `main`. Every pull request that adds or changes repository capabilities must update [README.md](README.md), refresh [manifest.json](manifest.json), and pass `python -B tools/agent.py` alongside the relevant Blender proof suites in [tests/ownership_fixtures/run_proof.py](tests/ownership_fixtures/run_proof.py) and [tests/geometry_nodes_fixtures/run_proof.py](tests/geometry_nodes_fixtures/run_proof.py).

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
