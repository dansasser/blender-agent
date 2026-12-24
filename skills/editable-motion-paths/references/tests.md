# Rehearsals and limits

In a fresh copy, place five distinct wrist positions on frames 1, 9, 17, 25 and 33. With constant interpolation add four frames after 9. Require location keys at 1, 9, 21, 29 and 37. Measure every frame from 9 through 20 against 9. Verify the step at 21. Lift only frame 15 by 20 mm with adjacent guards and compare every other position through 37.

Repeat on a fresh copy using smoothing, moving hold and scale-time operations from the workflow. Confirm the held position now deliberately drifts. Set rotation to the initial quaternion, then 15° about local X relative to it, then back. Compare actual rotations. Try an absent pivot and verify refusal and restoration.

A hidden overlay cancelled a retime. An incorrect playhead shifted the wrong keys even with a requested pivot. The path API rounded sample coordinates by up to 0.071 mm in the earlier pickup. Use evaluated Blender transforms for contact. Multiple overlapping location tracks and mixed axis schedules require separate inspection. The helper expects one synchronized active location curve per axis and whole-frame pivots.
