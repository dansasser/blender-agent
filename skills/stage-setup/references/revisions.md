# Revision and coverage

## Define what may move

Name the source stage and the requested change. Save a pre-edit record from an untouched open. Identify the old assembly, its incoming replacement and the external objects attached to it. Use exact object and library names. Keep actors, prop marks, grips, lenses, lighting and signs outside the exception list unless they actually need to change. An empty list protects everything. Record the expected differences for the changed assembly too.

[revision.py](../scripts/revision.py) imports [stage_tools.py](../scripts/stage_tools.py) from the same scripts directory. Add that directory to Blender's Python path. In a disposable background process:

```python
import json
from revision import capture, protected_changes
with open(baseline_path, "x", encoding="utf8") as output:
    json.dump(capture(), output, allow_nan=False)
```

After the revision, save a separate pre-save record, then reopen the new file in a fresh process. Compare against both records. For instance, when changing only one camera's lens:

```python
import json
from revision import capture, protected_changes
from stage_tools import differences
with open(baseline_path, encoding="utf8") as f:
    old = json.load(f)
with open(pre_save_path, encoding="utf8") as f:
    expected = json.load(f)
actual = capture()
assert not differences(expected, actual)
assert not protected_changes(old, actual, old_objects=[name], new_objects=[name])
assert differences(old["objects"][name], actual["objects"][name]) == ["/optics/1"]
assert abs(actual["objects"][name]["optics"][1] - requested_mm) < .00005
```

A changed object exception also removes instances rooted at that object (including Geometry Nodes instanced children rooted at a linked set master). Inspect those instances separately, and revise repeated dressing by updating the set master's Geometry Nodes parameters and promoting via `promote.py` rather than hand-duplicating objects in the stage. Only exempt a library path if its presence changes. Inspect incoming dependencies for unintended links, unused handles and missing live data. The snapshot covers selected transforms, geometry counts and bounds, instances, materials, optics, light settings and scalar rig controls. It cannot certify detailed deformations, contact, appearance or motion. Use separate checks for each. Float tolerance defaults to 0.00005 per component. Keep indices, strings and booleans exact. Use physical tolerances appropriate to the set.

## Replace a prop, actor or room

- **Prop.** Locate the functional pivot and the part that carries load or contact. Link fixed geometry, give moving pieces local transforms, and preserve the original contact point. Remove placeholders from the candidate. Measure intended contacts and check surrounding geometry across the proposed range. Record what's included in the sweep.
- **Actor.** Capture root, bone bases, external children, parent inverses, gaze and grip. Link the approved actor master via [place_asset.py](../scripts/place_asset.py) with minimal Library Overrides (`--override`) rather than appending locally. Resolve collisions inside the overridden collection, exclude review cameras/lights, transfer by named bones, and verify with [ownership.py](../../../tools/ownership.py) after fresh reload.
- **Room.** Keep a location origin independent of camera and cast. Inspect floor, openings, ceiling and reverse walls. Stage props in meaningful groups so that moving a table carries its settings while independent chairs keep their marks. Link the approved room/set master collection with relative `//` paths and use minimal Library Overrides (or collection instances for independent movable dressing) rather than detaching local mesh copies. Verify with [ownership.py](../../../tools/ownership.py). Copy light data for independent intensity and color. Inspect library constraints and modifier targets for references back to the original room.
- **Multiple locations.** Keep each location on its own origin or in a separate file according to production design. Verify nearby and distant views for unrelated scenery, spill and camera clipping. Label scenic doors and appliances as fixed unless their operation is established.

Check contacts against finished surfaces, including floorboards and support pads. Test each grounding point, grip and suspension. Measure the camera's near plane and inspect the actual framing for intrusion. Move one grouped prop and one camera in memory, inspect what followed, then reset and compare. Move the frame in a disposable process to expose inherited animation.

## Cover the action in both formats

Set the camera's custom string property **Review format** to **16:9** or **9:16** in the candidate, or supply a known default for untagged cameras. Compose each view independently. Changing cameras alone leaves the scene dimensions unchanged. Check full figure, reverse, expression, props and readable inserts against both edges. For lettering, inspect the widest text and every camera change through the hold.

```python
from revision import inspection_view
with inspection_view(camera, default="9:16", long_edge=1280) as render:
    size = (render.resolution_x, render.resolution_y)
    # Inspect here. Render only when requested, to a new path.
```

The context restores camera, dimensions, percentage, pixel aspect and output path on exit. Any additional setting changes remain the caller's responsibility. Changing only the camera must leave the performance in place. A new view may reveal a real set gap, a framing problem or a missing working part. Fix the responsible part only within scope.
