"""Report every frame where an actor goes below the floor. Changes nothing.

blender -b shot.blend --python floor_check.py -- --actor "Mechanic" --start 0 --end 119
"""
import argparse
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True  # leave no cache files in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_meshes import members, meshes


def check(actor, start, end, floor=0.0, tolerance=.005):
    """Return (frames checked, failures). Each failure is (frame, lowest height, part)."""
    scene, owners, failures, checked = bpy.context.scene, members([actor]), [], 0
    keep = scene.frame_current
    try:
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            lowest = min(((min(p.z for p in points), name) for name, points, _ in meshes(owners)), default=None)
            if lowest is None:
                continue
            checked += 1
            if lowest[0] < floor - tolerance:
                failures.append((frame, round(lowest[0], 4), lowest[1]))
    finally:
        scene.frame_set(keep)
    return checked, failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="floor_check.py")
    parser.add_argument("--actor", required=True, help="collection or object")
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--floor", type=float, default=0.0)
    parser.add_argument("--tolerance", type=float, default=.005)
    o = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    checked, failures = check(o.actor, o.start, o.end, o.floor, o.tolerance)
    for item in failures:
        print("FLOOR frame", *item)
    complete = checked == o.end - o.start + 1 > 0
    print("FLOOR", "FAIL" if failures else "PASS" if complete else "OPEN", checked, "frames checked")
    sys.exit(0 if complete and not failures else 1)
