# Library Assembly Conventions

General-Blender conventions for organizing and assembling reusable sets. Companion to [set-creation](../SKILL.md).

## Project folder layout

Keep all paths inside the project folder chosen with the director and use relative links (`//...`) so the whole project stays portable:

```text
MyProject/
  PROJECT.md
  Assets/       approved characters, props and hero modules (versioned .blend files)
  Sets/         reusable assembled locations (versioned .blend files)
  Shared/       shared materials, HDRIs, textures and reference media
  Shots/        production stages, takes and renders (managed from stage-setup onward)
```

Keep the project separate from the `blender-agent` package folder and never default user projects into an unrelated app directory.

## Link vs. Minimal Library Override (No Production Appends)

| Need | Method | Why |
|---|---|---|
| Fixed set geometry, approved static modules, unchanging props | **Link (relative `//...`)** | Keeps one source of truth; updates cleanly when an approved asset advances |
| Movable props, vehicles, characters, or assets needing per-take poses | **Link (`//...`) + Minimal Library Override** | Keeps geometry, shape keys, drivers, and materials authoritative on the master while permitting local transforms, poses, Actions, and rig controls |
| Repeated, modular, or scattered props (2+ copies) inside a set master | **Link (`--source-only`) + Geometry Nodes** | Keeps one authoritative source collection with no stray visible copy at origin; instances on the GPU and exposes parametric controls via [geometry-nodes](../../geometry-nodes/SKILL.md) |
| Linked rigs, articulated props or linked sets with movable parts | **Link + Library Override** | Preserves library updates while allowing local poses, transforms and overrides |

Always check `bpy.data.libraries` paths start with `//`. In Blender, **File → External Data → Make Paths Relative** converts accidental absolute links.

## Exclude source studio lights and cameras

Asset files often keep neutral review lights or turnaround cameras for lookdev. When assembling a set:

- Link only the approved **asset collection** itself from the canonical `<id>_approved.blend` active master via [place_asset.py](../../stage-setup/scripts/place_asset.py), never the whole source scene and never by appending local production copies.
- Verify no `LIGHT` or `CAMERA` objects sit inside linked/asset collections unless a practical light (lamp bulb, neon sign, car headlight) is explicitly part of that asset. Mark an approved practical light by naming the object with the prefix Practical_ (case-insensitive, for example Practical_LampBulb) or by setting the object custom property practical_light to a truthy value. set_check.py accepts only those marked practical lights and still flags unmarked studio lights and cameras.
- Run [set_check.py](../scripts/set_check.py) after assembly to catch hidden or inherited lights and cameras automatically.

## Origin, scale and contact discipline

- Confirm real-world scale (`1 unit = 1 meter`) and scene units match across assets and sets.
- Place static furniture and structures directly on their supporting surface; check world bounds and visual silhouettes from low and opposite angles.
- Do **not** lock final actor marks or story poses inside the base set — keep the reusable location clean and hand off story-time-zero staging to [stage-setup](../../stage-setup/SKILL.md).

## Save-and-reopen verification

Before calling a set ready for `stage-setup`:

1. Save a new numbered version (never overwrite an approved set).
2. Reopen that exact file in a background Blender process with [set_check.py](../scripts/set_check.py) (which runs both [ownership.py](../../../tools/ownership.py) and [geometry_nodes_check.py](../../geometry-nodes/scripts/geometry_nodes_check.py)).
3. Confirm zero missing libraries, zero accidental absolute paths, expected collections and clean world bounds.
4. Capture wide, reverse and hero sightline stills from the reopened file.
