# Motion editing workflow

## Verified scratch copy

Resolve `scripts` from the discovered package. The copy guard discovers the extension across the configured Blender repositories and checks the supported version. From Python 3.11+ in a writable project workspace, supply the original path and an existing, empty scratch directory. The helper creates a new trial folder and verifies the copy. Use standalone rigs. For linked files stage all libraries separately and verify their paths resolve to the intended fixtures.

```python
import runpy
from pathlib import Path

scripts = Path(package) / "scripts"
guard = runpy.run_path(str(scripts / "trial_copy.py"))
work = guard["prepare"](source, scratch)
```

Open `work` through Blender Lab MCP’s `execute_blender_code_for_cli`. In that fresh process pass the dynamically resolved `scripts` and `work` paths. Use one operation group per copy. A helper verifies the active path, file signatures and background mode. It cannot enforce policy on unrelated direct Blender calls. Changes remain in memory unless explicitly saved to a different diagnostic filename. Discard the process on error.

## Bone example

Use the actual armature name, target bone and shot measurements. The following fresh-copy example assumes no previous location keys and a scene in meters.

```python
import bpy, runpy
from pathlib import Path
from mathutils import Vector

edit = runpy.run_path(str(Path(scripts) / "motion.py"))["edit"]
actor = bpy.context.scene.objects[actor_name]
with edit(work, actor, bone_name) as path:
    origin = path.sample(1)
    for frame, lift in [(1, 0), (9, .02), (17, 0)]:
        path.position(frame, origin + Vector((0, 0, lift)))
    path.step()
    path.operate("add_frames", 1, [1, 13, 21], count=4)
    result = dict(times=list(path.keys()), wrist=list(path.sample(13)))
```

The helper restores overlays, frame and subframe. It changes selection, mode and path state on the disposable copy. Use `path.api.remove_paths()` only when all existing paths belong to this trial. For object motion use the extension's `get_path` and `move_key` with the object name and no bone. Key world-space locations with `target` and use `set_key` for local rotation channels. Verify the evaluated object transform at each affected frame.

## Choosing the edit

- `isolated_position(frame, target)` inserts missing neighbor keys one frame either side. Check fractional keys and interpolation separately. It cannot freeze an entire interval.
- `rotation(frame, values)` uses local Euler radians or quaternion WXYZ. Confirm rotation mode before editing.
- `operate("smooth", 17, path.keys(), frames=[17], factor=.5, method="SHAPE")` changes the path shape. Recheck spacing and endpoint positions.
- `operate("moving_hold", 21, [1,9,21,25,29,37], frames=4, drift=.1)` assumes keys at 1, 9, 21, 29 and 37. For a still hold, `step()` changes **all** location keys on this control to constant. Use only when that scope is intended.
- `operate("scale_time", 25, [1,9,21,25,31,43], frames=[25,29,37], factor=1.5)` stretches the final interval. Compare both ends and downstream keys.

For a visual check, use an independent interactive session when authorized. The [author’s API](https://github.com/J4m1ns/Editable-Motion-Paths/blob/v2.0.8/API_GUIDE.md) supports numbered viewport paths and speed graphs. The background helper does not capture a viewport.
