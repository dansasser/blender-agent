---
name: geometry-nodes
description: Enforce and build non-destructive, instanced Geometry Nodes setups for repeated, modular, or scattered elements (2+ copies) in Blender 5.2+ asset and set masters.
---

# Geometry Nodes

Use Geometry Nodes whenever an asset or set build calls for **2 or more repeated, modular, or scattered copies**—such as foliage, rocks, debris, clutter, shelving stock, seating rows, tiles, modular walls/framing, fences, streetlights, cables, or pipes.

## When to use (and when not to)

- **Required (2+ repeated, modular, or scattered items):** build a Geometry Nodes modifier inside the **asset master** or **set master**, referencing linked approved prop/collection masters as **unrealized instances**.
- **Explicit exceptions:** unique one-off hero pieces and individually rigged/animated characters or interactive props stay direct linked Library Overrides placed via [place_asset.py](../stage-setup/scripts/place_asset.py) (`--override`).
- **Host location rule:** author Geometry Nodes distributions inside **asset or set masters**, then link those masters into stages. Do not build new Geometry Nodes distributions directly inside a stage file.

## Non-negotiable rules

1. **Link source masters with `--source-only`:** before building a Geometry Nodes distribution in a set master, link each approved prop collection via [place_asset.py](../stage-setup/scripts/place_asset.py) with `--source-only` so the linked master is retained cleanly without leaving an extra stray visible copy sitting at world origin.
2. **Keep outputs as unrealized instances:** never insert `Realize Instances` unless a downstream deformation or export strictly requires real mesh geometry. If you must realize instances, document why in a non-empty `blenderbot_realize_reason` custom property on the host object or node group; undocumented `Realize Instances` is a hard ownership failure.
3. **Expose clean modifier controls & deterministic seeds:** every builder exposes modifier inputs (`Density`/`Count`, `Spacing`/`Length`, `Seed`, `Scale Min`/`Scale Max`, `Rotation Z Jitter`, `Excluder`/`Exclude Radius`, and optional `Camera Cull`/`Camera`/`Cull Distance`) through Blender 5.2's `modifier.properties.inputs` API. Revisions change one modifier value instead of regenerating Python loops.
4. **Why this matters:** instanced Geometry Nodes cut **token usage** (one modifier with a few exposed parameters instead of dozens of object-placement loops) and **GPU VRAM / scene sync time** (the mesh uploads to the GPU once and is reused across all instances, with optional camera distance culling).

## Workflow

1. Link the approved source collection into the set master without spawning a stray visible copy:
   ```bash
   blender -b sets/courtyard_master.blend --python skills/stage-setup/scripts/place_asset.py -- \
     --asset fern_prop --scene-role set --source-only
   ```
2. Build the Geometry Nodes modifier on a host mesh or curve inside the set/asset master:
   - **Surface scatter** (foliage, rocks, debris, clutter):
     ```bash
     blender -b sets/courtyard_master.blend --python skills/geometry-nodes/scripts/build_geometry_nodes.py -- \
       --mode surface-scatter --host-object GroundPlane --source-collection FernProp \
       --density 1.5 --distance-min 0.35 --seed 42 --scale-min 0.85 --scale-max 1.2 \
       --rot-z-jitter 180 --exclude-object HeroMark --exclude-radius 1.5 --save
     ```
   - **Grid / array** (tiles, chairs, shelving stock, modular pillars):
     ```bash
     blender -b sets/courtyard_master.blend --python skills/geometry-nodes/scripts/build_geometry_nodes.py -- \
       --mode grid-array --host-object TileHost --source-collection TileProp \
       --count-x 6 --count-y 4 --spacing-x 1.2 --spacing-y 1.2 --seed 7 --save
     ```
   - **Curve distribution** (fences, streetlights, cables, pipes, trim):
     ```bash
     blender -b sets/courtyard_master.blend --python skills/geometry-nodes/scripts/build_geometry_nodes.py -- \
       --mode curve-distribute --host-object FencePath --source-collection FencePost \
       --curve-mode length --length 2.0 --seed 11 --save
     ```
3. Inspect and verify before handing off to [set-creation](../set-creation/SKILL.md) / [stage-setup](../stage-setup/SKILL.md):
   ```bash
   blender -b sets/courtyard_master.blend --python skills/geometry-nodes/scripts/geometry_nodes_check.py -- \
     --scene-role set
   ```
4. Also run [set_check.py](../set-creation/scripts/set_check.py) (which automatically runs both [ownership.py](../../tools/ownership.py) and `geometry_nodes_check.py`).

## Promotion & compatibility

When promoting an asset or set master that carries Geometry Nodes modifiers via [promote.py](../asset-creation/scripts/promote.py), exposed modifier input names and socket types are recorded in the compatibility signature. Removing, renaming, or changing the type of an exposed input blocks promotion until migrated.
