---
name: facial-rigging-and-expressions
description: Build, adapt or verify static Blender character faces, expression presets, eyelids, gaze, brows and mouth shapes. Use for rig construction, expression sheets and on-set fit checks before animation. Timing, acting, lip sync and body rig design are separate work.
---

# Facial Rigging and Expressions

Deliver an editable face that reads in the intended pose, preserves the character's identity and resets cleanly. Follow the production's tool, review and version rules. For a check or audition, leave the source unchanged. Work on new numbered candidates for construction. Use a separate background Blender session for trials and keep live scenes intact.

## Choose the task

- **Build or adapt.** Read [Construction and fitting](references/construction.md). Identify the face surface, eye axes, actual gaze, accessories, expression vocabulary and body attachments. Save neutral geometry and pose measurements before fitting the controls. Adapt the dimensions and presets to the actor.
- **Inspect or audition.** Use [Static tests and rehearsal](references/tests.md) and [face_controls.py](scripts/face_controls.py) for compatible rigs. Test the rig in isolation and in its real pose. Keep a short record of samples, observed failures and resets. Report untouched areas separately.

## What must survive

1. Record the rig transform, bone names and poses, gaze offsets, grip, clothing, props, attachments and baseline silhouette. Resolve names inside the actor's linked/overridden collection (including when placing a second linked instance via [place_asset.py](../stage-setup/scripts/place_asset.py)) without appending local copies.
2. Keep existing look and brow controls usable. Give each eye separate lids and blink, preserve brow asymmetry and keep the mouth on the curved face. Store expressions as presets with editable controls. Keep the review set outside the actor collection.
3. Reopen the candidate and test actual evaluated meshes. Check one control at a time, expressions, partial blinks, speech shapes, collisions and restoration. Repeat at the real gaze, with nearby props and wardrobe. Inspect the expression at the intended shot size. List any changes outside the intended facial elements.
4. Hand off the model, control map, reset, visual evidence, test results and unresolved limits. An expression sheet demonstrates static readability. Leave performance, timing, speech synchronization and body animation open. Treat placement on a production stage as a separate authorized change.

Where the studio maintains a production learning register, update the relevant entry when documenting a discovery. Distinguish the reusable method from one character's measurements.

## Authoritative Facial Ownership

Keep head meshes, shape keys, and shape-key drivers on the approved actor master (`<id>_approved.blend`) driven by custom properties or control bones on the master armature. In stage scenes, animate the overridden rig controls per take while keeping `Head.data`, shape keys, and drivers linked from the master. Verify with `face_controls.verify_face_ownership(rig)` and [ownership.py](../../tools/ownership.py).
