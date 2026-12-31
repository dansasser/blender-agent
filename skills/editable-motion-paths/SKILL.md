---
name: editable-motion-paths
description: Edit Blender wrist or object trajectories, smooth poses, change speed, ripple keys, or preserve stepped holds with Editable Motion Paths. Use for scoped motion edits on an isolated copy. Check the resulting animation before presenting a candidate.
---

# Editable Motion Paths

Use Blender Lab MCP with Editable Motion Paths 2.0.8. Check the target, control space, affected frames, step pattern, grip and protected ranges. Follow [copy preparation and API examples](references/workflow.md) using [motion.py](scripts/motion.py). This package loads the extension per background process. Never save preferences or operate on another session. Path queries can add data and return keys outside the scene range.

## Edit and verify

1. Record the original action, frame, rotation mode, evaluated endpoints and surrounding poses. Use independent control bones when available. A constrained deform bone may ignore edits. Define a world target for location or local values for rotation.
2. For local changes, key the original neighbors before moving an isolated pose. Verify the entire affected interval, including frames protected from changes. Match both position and angle when carrying a prop.
3. For retiming, enable viewport overlays in the copy and set the playhead to the intended pivot. Require a finished operator and the expected times on all axes. Specify a still hold or intentional drift. Recheck interpolation and evaluate every held frame.
4. On any disagreement discard the copy and explain the failure. Verify the saved candidate in another process before relying on it. Preserve the original and approved frame ranges.

Use the [tests and limits](references/tests.md) to judge the result. Check the exported cadence visually. A successful edit supplies evidence for review only.

## Relative-Path Safe Trial Copies

[trial_copy.py](scripts/trial_copy.py) creates the trial copy as a sibling file in the same directory as `source.blend` (`<stem>.__trial__.blend`) so every `//` relative library path remains identical and valid, and verifies [ownership.py](../../tools/ownership.py) before any motion-path edits run.
