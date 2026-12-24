"""Prove a new shot file left approved frames alone. Opens both files and saves neither.

blender -b --factory-startup --python compare.py -- approved.blend candidate.blend --start 0 --end 239

Compares every object's position and every bone's pose. Light, material and shape changes need
the rendered frames compared as well: see movie.py match.
"""
import argparse
from pathlib import Path
import sys

import bpy


def sample(path, start, end):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene, out = bpy.context.scene, {}
    names = sorted(o.name_full for o in scene.objects)
    lookup = {o.name_full: o for o in scene.objects}
    for frame in range(start, end + 1):
        scene.frame_set(frame)
        for name in names:
            obj = lookup[name]
            out[name, "", frame] = [v for row in obj.matrix_world for v in row]
            for bone in obj.pose.bones if obj.type == "ARMATURE" else ():
                out[name, bone.name, frame] = [v for row in bone.matrix for v in row]
    return out


def main():
    parser = argparse.ArgumentParser(prog="compare.py")
    parser.add_argument("approved", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--tolerance", type=float, default=1e-4)
    o = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if o.start > o.end:
        parser.error("Start comes after end")
    old, new = (sample(p.resolve(strict=True), o.start, o.end) for p in (o.approved, o.candidate))
    worst = {}
    for key, values in old.items():
        if key in new:
            gap = max(abs(a - b) for a, b in zip(values, new[key]))
            if gap > max(o.tolerance, worst.get(key[:2], (0,))[0]):
                worst[key[:2]] = (gap, key[2])
    gone, added = ({k[:2] for k in a} - {k[:2] for k in b} for a, b in ((old, new), (new, old)))
    for name, (gap, frame) in sorted(worst.items(), key=lambda item: -item[1][0])[:40]:
        print("COMPARE changed", " / ".join(filter(None, name)), "by", round(gap, 5), "at frame", frame)
    for name in sorted(gone):
        print("COMPARE missing", " / ".join(filter(None, name)))
    print("COMPARE added", len(added), "items")
    failed = bool(worst or gone or not old)
    print("COMPARE", "FAIL" if failed else "PASS", o.end - o.start + 1, "frames")
    sys.exit(failed)


if __name__ == "__main__":
    main()
