# Measurement contract

Load the package’s [QA module](../scripts/motion_qa.py) in a new Blender process. Resolve rig, bone and handle from the current scene before sampling. Confirm the baseline grip with the director or a verified pose before declaring drift.

```python
import bpy, runpy
from pathlib import Path

qa = runpy.run_path(str(Path(scripts) / "motion_qa.py"))
scene = bpy.context.scene
samples = list(qa["frame_samples"](scene, frames,
    lambda: qa["relative_pose"](rig, bone, handle)))
times = [t for t, _ in samples]
positions, rotations = zip(*(sample for _, sample in samples))
result = qa["grip"](times, positions, rotations,
                    tolerance_m=distance_limit, tolerance_deg=angle_limit)
```

Consume the entire iterator or close it in a finally block to restore frame and subframe. Update the dependency graph after changing custom controls. Positions are meters and rotations are WXYZ relative to the prop’s rigid axes. Grip compares each sample to the initial pose. Split intentional regrips into separate intervals.

- `action_report(actor, channel=...)` counts keys and interpolation in the active Action slot. No keys gives inconclusive. Inspect evaluated poses including parents, drivers and NLA separately.
- `planted(frames, points_m, fps, ground_m=..., band_m=..., speed_m_s=..., slip_m=...)` checks one contiguous declared plant. Use the effective sample rate and a stable sole marker. A high ankle marker needs its own reference height. Flat planes do not model slopes or rolling feet.
- `contacts(scene.objects, required, forbidden)` accepts named object pairs and tests evaluated surface intersections. Touching without penetration, full containment, instances and proximity without intersection need separate checks. Never equate no overlap with verified support.
- `clearance(points, axis=1, limit=front, direction=-1, scale=scene.unit_settings.scale_length, minimum_m=.12)` verifies a signed gap to a Y plane. Points and plane use world Blender units. Supply the actual nearest obstacle plane. For general curved objects test geometry separately.
- `quaternion_report(frames, rotations)` separates sign changes from angular jumps. Its 90° warning can miss small but consequential grip twists. Label missing measurements as open.

The module uses the unchanged [measurement functions](../scripts/upstream/algorithms.py) from [revision 49d230bd4531](https://github.com/DiegoArias32/blender-production-mcp/blob/49d230bd4531b2bccb66bd85228e62945e87e27f/src/blender_mcp/production/animation/algorithms.py). Keep the [MIT license](../scripts/upstream/LICENSE) and [notice](../scripts/upstream/NOTICE.md) with these files. The complete server is outside this package.
