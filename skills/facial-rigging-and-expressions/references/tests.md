# Static tests and rehearsal

## Audition without keyframes

In a disposable Blender process put the installed skill's scripts directory on `sys.path`. Supply a local rig and its own complete facial mesh set. Supply the verified collection name and adapt the facial bone list to the rig.

```python
import bpy
from face_controls import audition, pose, probe, SPEECH
group = bpy.data.collections[collection_name]
rig = next(o for o in group.objects if o.type == "ARMATURE")
parts = [o for o in group.objects if o.type == "MESH" and
         o.parent == rig and o.parent_bone in ("head", "look", "brow")]
print(probe(rig, parts))
with audition(rig):
    pose(rig, 4, **{"Blink L": .5})
    # Inspect the sample here before leaving the context.
    pose(rig, 0, **SPEECH[3])
```

[face_controls.py](../scripts/face_controls.py) expects the sixteen studio names, numeric UI limits and six presets. Each pose clears unmentioned offsets. The context restores the incoming values even after an exception. The probe requires an evaluated change from each slider, distinct meshes within each set of six poses and speech shapes, and a return to the original geometry. It samples world vertices rounded to six decimals and never saves. Distinct geometry alone cannot establish readability.

## Test matrix

| Test | Evidence and failure response |
|---|---|
| Reopen | Verify dependencies, local targets, valid simple drivers and no unintended actions. Check shape key owners as well as objects. |
| Isolation | From rest, try each slider at 0.8. Open the jaw to 0.64 for teeth and tongue. Verify the expected side and pieces moved. Open the opposite eye while testing a wink. |
| Clearance | For each of six presets check both lids at 0, 0.25, 0.5, 0.75 and 1. Inspect evaluated surfaces for collisions. Test the real gaze, hair, cap, nose, scarf and cheek separately. Sample extreme combinations before relying on them. |
| Speech shapes | Inspect closed, open, wide, rounded, pursed and teeth-visible samples. The six dictionaries in SPEECH are repeatable static targets. Check unintended intersections and side profiles. |
| Return to rest | Restore the incoming expression. Compare vertices, drivers, bones, grips, external children and neutral silhouette against the independent baseline. Name the specific exceptions permitted for facial changes. |
| Review | For authorized visual review show identical crops for the expressions, a separate speech sheet and actual production angles. Record the candidate version, settings and unresolved issues. Check motion and lip sync later, against approved performances. |
