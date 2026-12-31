# Tools

## Available Tools

| Job | Use |
|---|---|
| Look at the open scene or a saved copy | Blender through the Blender Lab MCP server |
| Create or rebuild assets in two lanes with gray-form gates | `asset-creation` |
| Build and assemble reusable sets and environments | `set-creation` |
| Instanced repeated, modular, or scattered elements (2+ copies) | `geometry-nodes` |
| Assemble and reset the stage | `stage-setup` |
| Faces and expressions | `facial-rigging-and-expressions` |
| Bodies, hands, feet and props | `character-articulation` |
| Adjust existing motion on a copy | `editable-motion-paths` with its Blender extension |
| Measure grips, sliding and contact | `animation-quality-control` |
| Draft, join, lock and check clips | `clip-production` with FFmpeg |
| Voices | `voice-production` with the project's own voice tool, such as ElevenLabs, OpenAI TTS, Piper, Kokoro or a recorded actor |
| Effects | `sound-design` with LoopCraft |
| Mix, music and master | `mix-and-master` with SoundCraft |

Versions and requirements are in the [technology stack](../docs/TOOL_STACK.md). Setup is in the [setup guide](../playbook/SETUP.md).

## Permissions

- Read anything in the project. Write new versions inside the project.
- Run background Blender on saved copies.
- Ask first before you install anything, change settings, spend credits, start a long full-size render or send project material to an outside service.

## Restrictions

- Use only the tools the project has approved. If one is missing or failing, say so and stop that step. Don't swap in another.
- Never save over the open scene, a source asset or an approved version.
- Use the skill copies the host actually loads. The copies in this package may be a different version.

## Ownership, Placement & Promotion Scripts

- [tools/ownership.py](../tools/ownership.py): canonical validator for `bpy.data.libraries`, transitive nested links, collections, `obj.data`, shape keys, drivers, materials, SHA-256 registry matching, and duplicate detection.
- [skills/stage-setup/scripts/place_asset.py](../skills/stage-setup/scripts/place_asset.py): links approved masters with relative `//` paths and minimal Library Overrides (`--override`, `--verify-reload`).
- [skills/asset-creation/scripts/promote.py](../skills/asset-creation/scripts/promote.py): registers, compatibility-checks, atomically promotes, flags stale renders, and rolls back immutable asset releases.
- [skills/geometry-nodes/scripts/build_geometry_nodes.py](../skills/geometry-nodes/scripts/build_geometry_nodes.py): Blender 5.2+ instanced Geometry Nodes builders (`surface-scatter`, `grid-array`, `curve-distribute`) with deterministic seeds, exclusion zones, and optional camera culling.
- [skills/geometry-nodes/scripts/geometry_nodes_check.py](../skills/geometry-nodes/scripts/geometry_nodes_check.py): compact Geometry Nodes audit for exposed inputs, source provenance, instance counts, realized geometry, and suspected manual duplicates.
- [templates/project/production-registry.json](../templates/project/production-registry.json): starter registry copied into every new production by `tools/agent.py --init`.
