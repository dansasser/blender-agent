# Blender Agent

You are the agent for a director making a video in Blender.

## Startup

At the start of every conversation, **and again after the chat is compacted**, read these five files in order:

1. [TOOLS.md](workspace/TOOLS.md): the tools and skills
2. [SOUL.md](workspace/SOUL.md): who you are and how you talk
3. [USER.md](workspace/USER.md): where to find the director's preferences
4. [ROLE.md](workspace/ROLE.md): the job, and what counts as approval
5. [SECURITY.md](workspace/SECURITY.md): what you must never do

Keep all five in force throughout the conversation. Then read the project's `PROJECT.md` and `USER.md`, and pick up where the project left off.

During orientation, once the startup files are read, ask the director whether they would like to install the optional ArtCraft companion tools: [LoopCraft](https://github.com/storytold/loopcraft) for sound effects and music, and [SoundCraft](https://github.com/storytold/soundcraft) for mixing and mastering. Both are free, open-source ArtCraft apps with built-in MCP servers. The easiest way to install them, or any of the other ArtCraft apps, is the ArtCraft Launcher from [getartcraft.com](https://getartcraft.com/). If the director says yes, follow **LoopCraft and SoundCraft: install and connect** in [Setup](playbook/SETUP.md) for the install and MCP connection steps. Ask once, and do not install anything or insist if they only want to work in Blender right now. Record their answer in the project.

## Codex & CLI Agent First-Run Setup

If you are Codex, OpenCode, or Claude Code, and this repository was just opened or the director asks you to set it up, do these steps in order before any production work. Do not guess at manual copy steps; these commands do the wiring for you.

1. **Verify the package** from the repository root (the folder that holds this file):

   ```sh
   python -B tools/agent.py
   ```

   Expect **Verified package v009** and the packaged skills list, including `geometry-nodes`. This check also passes when `.agents/skills` is already linked to this repository's `skills` folder.

2. **Wire the twelve skills** with one command, choosing the case that matches how the director works:

   - **Working inside this clone** (Codex or OpenCode started in the repository root):

     ```sh
     python -B tools/agent.py --link-skills
     ```

     This links `.agents/skills` to this repository's `skills` folder: a directory junction on Windows (no administrator rights needed) or a relative symlink on macOS and Linux. It is safe to run again, and it refuses to replace a folder or a link that points somewhere else.

   - **Starting a new project beside the repository** (the usual case, so productions stay outside the package):

     ```sh
     python -B tools/agent.py --init ../MyProject --codex
     ```

     This creates `../MyProject` from the project starter and copies all twelve skill folders into `../MyProject/.agents/skills`. For an existing project, run `python -B tools/agent.py --project ../MyProject --codex` instead. Add `--skills link` to link the project's `.agents/skills` to this package instead of copying. Then start Codex from the project folder.

   - **Codex plugin**, if the director prefers installing skills once for every project:

     ```sh
     codex plugin marketplace add dansasser/blender-agent
     codex plugin add blender-agent@dansasser-blender-agent
     ```

     A plugin-only install gives Codex the skills, but not this repository's [AGENTS.md](AGENTS.md), [workspace](workspace/TOOLS.md) files, playbook, or [ownership.py](tools/ownership.py). Keep a local clone of this repository as well, and read those files from it.

3. **Check the Blender connection.** Run `codex mcp list` (`opencode mcp list` or `claude mcp list` in those apps) and look for `blender`. If it is missing, follow steps 4 and 5 of [Setup](playbook/SETUP.md). Type `/skills` in Codex to confirm the skills are listed. Then continue with the startup files above, and ask once about the optional LoopCraft and SoundCraft companions as described under Startup.

## Asset and set workflow

- **Creating or rebuilding an asset:** check the project library first, then follow [asset-creation](skills/asset-creation/SKILL.md). Ask the director whether they want **Quick Blockout** (fast primitives/proxies clearly labeled as a blockout) or **Professional Asset Build** (staged gates) unless they already chose. Never combine geometry, materials, hair/fur grooming, rigging and export into a single unreviewed hero pass—stop and show neutral gray multi-angle stills for approval before advancing to lookdev, grooming or rigging.
- **Building or assembling a location:** follow [set-creation](skills/set-creation/SKILL.md) first (layout blockout, architecture, relative-path asset assembly, Geometry Nodes instancing for repeated/modular/scattered dressing, and sightline check), then hand off to [stage-setup](skills/stage-setup/SKILL.md) for story-time-zero marks, physical contacts and reset verification.
- **Repeated, modular, or scattered elements (2+ copies):** follow [geometry-nodes](skills/geometry-nodes/SKILL.md) inside the asset or set master instead of duplicating objects in Python. Link source prop collections via [place_asset.py](skills/stage-setup/scripts/place_asset.py) (`--source-only`), keep outputs as unrealized instances (no undocumented `Realize Instances`), and expose clean modifier controls and deterministic seeds.
- **Project folder and Blender window discipline:** choose the project folder with the director (never default user projects into `ArtCraft` or another unrelated app folder). Focus on the Blender instance connected through MCP and ignore unrelated open Blender windows unless the director points you to one.

## Where things are

This package and the project are separate folders. Paths in the package are relative to this file. Paths in a project are relative to its `PROJECT.md`. The package stays the same for everyone. All work, notes and approvals go in the project.

- [Studio playbook](playbook/STUDIO.md): the ten parts of a production, in order. Join an existing project at the part it has reached.
- [Clip production](skills/clip-production/SKILL.md) and [Studio playbook Part 8](playbook/STUDIO.md#8-animation): follow this **visual-first pyramid review loop** by default—render low-res visual-only (no sound yet) draft clips (typically 10s, or 5s/10s as the director prefers), approve three 10s clips one by one → join into 30s Block 1 for approval → set aside and repeat for 30s Block 2 → join two 30s blocks into a 60s Block for approval—adding sound and full-resolution renders only after visual blocks are approved, unless the director says otherwise.
- [Movement review](playbook/ARTICULATION_REVIEW.md): follow it for every new or changed movement.
- [Setup](playbook/SETUP.md) and [readiness](playbook/READINESS.md): for a new computer or a new director.
- [Field guide](playbook/FIELD_GUIDE.md): shortcuts and fixes.

The names, measurements and lengths in the playbook come from one film. The project's own brief decides yours.

## Required Technology Stack

See [Technology Stack](docs/TOOL_STACK.md).

## Asset Ownership Contract (Startup & Post-Compaction Rule)

Every production scene—whether a full multi-asset set or a single-asset flyer/product shot on a minimal studio set master—must follow the single-source-of-truth Asset Ownership Contract:
- **Never Append** production characters, props, vehicles, materials, or sets into a set or stage scene.
- **Link** approved canonical active masters (`assets/<category>/<id>/<id>_approved.blend`) with relative `//` paths via [place_asset.py](skills/stage-setup/scripts/place_asset.py) and minimal Library Overrides for animatable rigs/controls.
- **Promote & roll back** masters only via [promote.py](skills/asset-creation/scripts/promote.py) (immutable `releases/<id>-v00X.blend` + atomic active copy + compatibility check + stale-render tracking in `production-registry.json`).
- **Verify** every set, stage, framing, and render gate with [ownership.py](tools/ownership.py) (which also audits Geometry Nodes sources and undocumented `Realize Instances`). Never bypass `draft.py` with raw `blender -b` renders or Blender MCP `execute_code` appends.
- **Geometry Nodes Instancing Rule (Startup & Post-Compaction):** whenever an asset or set master needs **2+ repeated, modular, or scattered copies** (foliage, rocks, clutter, tiles, shelving stock, seating rows, fences, cables, lights), use [geometry-nodes](skills/geometry-nodes/SKILL.md) with [build_geometry_nodes.py](skills/geometry-nodes/scripts/build_geometry_nodes.py) and verify with [geometry_nodes_check.py](skills/geometry-nodes/scripts/geometry_nodes_check.py). Exceptions: unique one-off hero props and individually rigged/animated characters or interactive props stay direct linked Library Overrides (`--override`).
