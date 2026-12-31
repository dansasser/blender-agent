---
name: set-creation
description: Build and assemble reusable Blender locations and environments from graybox layout through architecture, relative-path library asset assembly, set dressing and lighting/camera checks. Pairs with stage-setup (which sets story-time-zero marks, contacts and reset proofs once the location exists).
---

# Set Creation

Build reusable Blender locations that hold up across multiple shots and cameras. Keep this skill clearly separate from [stage-setup](../stage-setup/SKILL.md):

- **`set-creation`** builds and assembles the location itself (footprint, architecture, terrain, linked assets, dressing and sightline checks).
- **`stage-setup`** places actors and props at story time zero, verifies physical contacts, sets inspection cameras and proves save/reopen resets on the finished set.

## Before you start

1. **Check `Sets/` and `Assets/` first.** Inspect existing locations, modular pieces and approved asset versions before building anything new. Never overwrite an approved set version.
2. **Confirm the brief.** Record:
   - Real-world dimensions (meters) and coordinate layout (`-Y` forward, `+Z` up)
   - Required camera framings (widescreen, vertical or both), hero sightlines and travel routes
   - Which existing assets are approved for reuse and which are missing (missing hero assets go through [asset-creation](../asset-creation/SKILL.md) first)
   - Project folder chosen with the director (never default user projects into `ArtCraft` or an unrelated app folder)
3. **Focus on the connected Blender instance.** Ignore unrelated open Blender windows on the computer unless the director asks for one.

## Choose the lane

Ask the director which lane fits the job (unless already stated):

- **Quick Greybox Layout:** fast neutral-gray massing for camera blocking, scale tests and sightline checks. Explicitly label it **GREYBOX**; do not present it as a finished set.
- **Staged Set Build:** work through the four approval gates below, stopping for visual review at each gate.

## Staged Set Build

Consult [Library assembly conventions](references/library-assembly.md) for folder structure, relative-path linking, minimal Library Overrides, and cleanliness rules. Run [set_check.py](scripts/set_check.py) (which enforces [ownership.py](../../tools/ownership.py)) to audit links, ownership provenance, collections, stray source lights/cameras and scene bounds.

### Gate 1 · Layout and scale blockout
Block out the footprint, floor heights, walls/terrain extents, doorways, hero zones and travel paths in neutral gray.
- Confirm real-world clearances (doorways, seating, vehicle bays, camera pullback room).
- Save a new numbered version and render wide, reverse and overhead views showing sightlines.
- **STOP.** Wait for director approval before modeling architecture.

### Gate 2 · Architecture and primary environment
Build clean shells, floors, walls, ceilings, terrain, doors and windows at real-world scale in well-named collections (e.g. `Env_Shell`, `Env_Terrain`, `Env_Doors`).
- Keep modular or movable elements cleanly separated so cameras and actors are never blocked.
- Save a new numbered version and render wide, reverse and hero angle stills.
- **STOP.** Wait for director approval before assembling assets.

### Gate 3 · Asset assembly
Populate the location from approved versioned assets in `Assets/`:
- **Fixed set geometry** (architecture modules, fixed cabinetry, large immovable fixtures): **Link** with relative paths (`//...`).
- **Repeated, modular, or scattered dressing (2+ copies)** (foliage, rocks, clutter, tiles, shelving stock, seating rows, fences, lights, cables): hand off to [geometry-nodes](../geometry-nodes/SKILL.md). Link each approved prop master with [place_asset.py](../stage-setup/scripts/place_asset.py) (`--source-only`), build the distribution inside the set master with [build_geometry_nodes.py](../geometry-nodes/scripts/build_geometry_nodes.py), and keep outputs as unrealized instances.
- **Movable or rigged assets** (doors, chairs, vehicles, hero props, characters): **Link** with relative paths (`//...`) and apply minimal **Library Overrides** via [place_asset.py](../stage-setup/scripts/place_asset.py) so transforms, poses, and rig controls remain editable while meshes, shape keys, drivers, and armature rest data stay authoritative on the master. **Never Append** production assets.
- **Always exclude** source studio lights, turnaround cameras and review helpers stored inside asset files.
- Never silently rebuild a missing hero asset as primitives inside the set — flag the gap and route it to [asset-creation](../asset-creation/SKILL.md).

### Gate 4 · Set dressing, lighting/camera check and handoff
1. Add supporting set dressing and verify base lighting and camera pullback across every required framing (widescreen and/or vertical).
2. Save as a new numbered set version (e.g. `set_kitchen_v001.blend`).
3. Reopen the saved file in a clean check and run [set_check.py](scripts/set_check.py) to confirm:
   - every linked library exists on disk and uses a relative path (`//...`)
   - no stray studio lights or cameras snuck in from asset collections
   - collection layout and world bounds are clean
4. Deliver inspection stills (wide, reverse, key sightlines) and a summary of linked dependencies, open gaps and version path.
5. **STOP.** After approval, hand off the versioned set file to [stage-setup](../stage-setup/SKILL.md) for story-time-zero marks, contact checks and reset verification.

## Single-Asset & Product Shots (Minimal Studio Set)

There is no single-asset exemption from the ownership contract. Even a single-asset flyer or product render links the approved asset master onto a minimal studio set master (backdrop/sweep, anchor, and light rig) inside a stage scene using the exact same [place_asset.py](../stage-setup/scripts/place_asset.py) and [ownership.py](../../tools/ownership.py) routine.
