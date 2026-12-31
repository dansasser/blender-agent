# Technical guide to a reusable Blender stage

Use the current production’s measured dimensions, rig conventions and intended contact points.

## Start with an opening-state table

For every location record the source library, world origin, floor, facing direction, visible and off-camera cast, attachments, supports, prop state, light sources, entrance route and unresolved decisions. Match the director's story time. One character can be waiting elsewhere while another fills the camera view. Keep future insert graphics, spare instances and offstage pieces separate. Distinguish a missing object from an object that exists but lacks a rig, a screen state or the required clearance.

Inspect real data before using an old setup. For each source check the collection hierarchy, object parents, use of instances, local versus linked data, object and render visibility, animation owners and camera markers. Look for a set that already contains a version of the actor, car or phone. Check both the main file and indirect libraries. Never infer the number of usable designs from the number of files.

## Transfer and isolate

1. In a disposable background process, evaluate each source mark at the relevant frame with `scene.frame_set(f)`. Update the dependency graph. Copy or record the posed rig, bone transforms, properties and subsequently driven parts together. Capture a character before advancing to another character's reference time.
2. On a working copy, detach unwanted animation only after evaluating it. Clearing animation data also removes drivers. Inspect constraints, drivers, NLA, shape keys, animated data blocks, materials and geometry nodes first. Preserve essential rig logic. For a driven rig, transfer evaluated values into a compatible local pose and compare the result.
3. Create a clean scene with named collections for each location, moveable assemblies, cast, lights and inspection cameras. Preserve metric scale and color management. Keep each location's set origins separate from its actor marks. Exclude old edits, shot-specific duplicates, marker cuts and baked camera motion. Check visibility in the new view layer.
4. Use a linked collection instance for a unit that moves together, or link with minimal Library Overrides via [place_asset.py](../scripts/place_asset.py) (`--override`) for articulated/movable assets. For 2+ repeated, modular, or scattered dressing items, author the instanced Geometry Nodes distribution inside the set master (linking sources with `place_asset.py --source-only`) per [geometry-nodes](../../geometry-nodes/SKILL.md). Never append production props, vehicles, sets, or characters locally. Confirm intended properties stay editable and pass [ownership.py](../../../tools/ownership.py) after reopening.
5. For an unparented static object, preserve its world matrix when attaching it to a parent. On a moved parent the resulting child transform is the new parent matrix times the original inverse parent matrix times the original child world matrix. Rigged or constrained objects need their own attachment logic. Recheck cord anchors, pivots and text after a prop moves.
6. After changing the active scene, fetch its current view layer again. A cached bound method can refer to a deleted view layer. Never remove a source scene, purge datablocks or clear actions in a live artist session.
7. Save a new numbered file with relative links. A movable stage depends on its library tree. Distinguish the files required to open a stage from the files required to reconstruct it.

## Pose by contact

- Mark fixed surfaces first. Measure floor and support elevations from evaluated geometry. Test each caster, support arm and foot separately. Solve the actor's limbs toward the measured contacts. Record elbow and knee hints, grip axes and reach residuals. If a solver clamps an unreachable wrist, revise the placement.
- Align a rigid tool to its working surface before posing the fist. Check both centerline and engagement depth. Test overlap against permitted hand parts and exclude the cuff, sleeve and unrelated props. When the prop moves, move its contact targets and solve again.
- Build surface comparisons from evaluated vertices in world space. Collection instances use the instance matrix, including the location offset. Capture data while iterating the dependency graph. Local mesh coordinates alone can make an apparently valid collision test meaningless.
- Screen large routes with bounds, then examine the relevant meshes. A triangle overlap detects surface crossings. It cannot prove the absence of containment, adequate pressure, stable support, future clearance or reach during motion. A close-up can reveal an occlusion that no collision test catches.
- For a phone, verify which end of the handset carries the cord and inspect the actual display in the hand. Test the grip from the audience side and the actor's side. Keep screen graphics parented to the screen.

## Camera and lighting procedure

Choose one view for geography, a reverse view, views of each actor's full position and close views of critical contacts. Start with a camera location and an independent target. In Blender, aim with `(target - camera.location).to_track_quat('-Z', 'Y')`. Record focal length, sensor fit, clip planes and active camera. Ensure the lens clears walls, door glazing and bodies. Correct framing with the camera unless the physical mark itself is wrong.

Inventory linked lighting, practicals, world background and local fills before adding illumination. Record energy, color, size and placement. Inspect contact shadows, glass, lettering, hands and skin in the approved renderer. A viewport screenshot alone cannot establish rendered visibility. Keep preview settings in a separate process and leave the stage's output settings intact.

## Reusable tools

[stage_tools.py](../scripts/stage_tools.py) provides Blender functions. Import from the installed skill's scripts directory inside Blender. No third-party Python modules are required.

| Function | Use |
|---|---|
| `refresh()` | Return the current evaluated graph after a placement or scene change |
| `parent_on_mark(child, parent)` | Attach a free local static object and check for world displacement. Use in a disposable trial first |
| `mesh_surface(evaluated, world)` | Return a world-space BVH for a mesh. Use `a.overlap(b)` for candidate surface crossings |
| `snapshot()` | Read the active frame, object and instance transforms, poses, camera optics, lights, materials, text, mesh counts and bounds |
| `differences(left, right)` | Report changed paths. Numerical default tolerance is 0.00005 for floats. Compare equivalent schema and units |

A snapshot is a selected set of measurements. For deformations with identical bounds, material node changes or constraints, add targeted checks and visual evidence. The project-specific checker also tests physical contacts.

## Verification handoff

Keep a reference before saving. Open the saved stage in another process with no build script. Compare marks, camera, light settings, actions, dependencies and selected prop states. In memory, change a lens to confirm the comparison catches it, move a camera and then one prop root to check independence, restore them and inspect another frame. Discard that session. Render the saved stage from a fresh process for visual review. Record different results separately for structural checks, intended contact, actual pixels and director approval.

If a replay fails, preserve its logs. Identify the first changed source, transform, parenting relationship, contact or camera. Correct the responsible layer in a new working version. Never regenerate the reference from the failed candidate to make it pass.
