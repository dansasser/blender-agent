# Posing guide

Load the solver inside a background Blender process on a working copy.

```python
import runpy
from pathlib import Path
from mathutils import Matrix, Vector

limbs = runpy.run_path(str(Path(scripts) / "limbs.py"))
arm = limbs["arm"](rig, "R", front=fist_front)      # the way the curled fingers face at rest, in the rig's space
miss = arm.solve(wrist, elbow_hint, aim=hand_points, face=fingers_face)
assert miss < 0.002
arm.key(frame)

leg = limbs["leg"](rig, "L", front=(0, -1, 0))       # the way the toe and knee face at rest
leg.solve(ankle, knee_hint, turn=Matrix.Identity(3)) # identity keeps the sole as it was at rest
leg.key(frame)
```

Positions and directions are in world space. The default bone names are `upper_arm`, `forearm`, `hand`, `thigh`, `shin` and `foot` with `.L` or `.R`. Pass `names=` for another rig. If the arm is straight at rest, pass `bend=` with the way the elbow points.

Pose the body before the arms. The solver reads the shoulder and hip where they are now. Put the hips and chest in place, then solve legs, then arms, then the prop.

## Which frames to key

Solve and key every frame while something is in contact. Two solved poses with a gap between them let Blender take its own route, and the hand or boot drifts. For motion on twos, solve every second frame and hold it.

## Hands and props

Measure the grip once on an approved pose: how far down the fist the handle sits and how far forward of the wrist. Then use the same two numbers all the way through.

```python
grip = dict(along=0.078, forward=0.030)              # measure your own
tool.matrix_world = limbs["prop_from_hand"](wrist, hand_points, fingers_face, **grip)
wrist, hand_points, fingers_face = limbs["hand_from_prop"](tool.matrix_world, **grip)
```

Use the first line when the hand leads, such as carrying. Use the second when the tool is fixed to something, such as a socket on a bolt.

If the hand has to twist strangely to hold a prop, look at how the prop is resting. On one phone pickup the hand would not look right until the receiver was turned the other way around in its cradle. After that a fixed grip worked from cradle to ear.

## Walking, rising and sitting

- Place the footprints on the real floor, including thresholds and raised stripes. Leave the last two where the next movement starts.
- Count the frames when a foot is flat. It must not move during them.
- For a run, say which frames have both feet in the air. Any other floating boot is a mistake.
- Standing up: feet planted, weight forward, then hips rise. From the front, check the knees do not splay. On one rig the approved rise peaked at 422 mm between the knees. The rejected one reached 791 mm.
- Sitting down: weight reaches the seat before the back reclines, and the head reaches its rest before the feet push off.
- Check a carried tool against the actor's own leg and face as well as the set.
