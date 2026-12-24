"""Report every frame where an actor's surface crosses an obstacle. Changes nothing.

blender -b shot.blend --python clearance_check.py -- --actor "Mechanic" --obstacle "Car" --start 0 --end 119

Add --ignore for parts that are meant to touch. A part completely inside a solid object crosses no
surface, so look at the picture too.
"""
import argparse
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True  # leave no cache files in the skill folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_meshes import members, meshes


def surfaces(owners, ignore=()):
    return [(name, BVHTree.FromPolygons(points, faces)) for name, points, faces in meshes(owners)
            if name not in ignore]


def check(actor, obstacles, start, end, ignore=()):
    """Return (frames checked, failures). Each failure is (frame, sorted pairs)."""
    scene, actors, blocks = bpy.context.scene, members([actor]), members(obstacles)
    if actors & blocks:
        raise ValueError("The actor and the obstacle share objects")
    keep, failures, checked = scene.frame_current, [], 0
    try:
        for frame in range(start, end + 1):
            scene.frame_set(frame)
            ours, theirs = surfaces(actors, ignore), surfaces(blocks, ignore)
            if not ours or not theirs:
                continue
            checked += 1
            hits = sorted({a + " / " + b for a, x in ours for b, y in theirs if x.overlap(y)})
            if hits:
                failures.append((frame, hits))
    finally:
        scene.frame_set(keep)
    return checked, failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(prog="clearance_check.py")
    parser.add_argument("--actor", required=True, help="collection or object")
    parser.add_argument("--obstacle", required=True, action="append", help="repeat for each one")
    parser.add_argument("--ignore", action="append", default=[], help="part allowed to touch")
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    o = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    checked, failures = check(o.actor, o.obstacle, o.start, o.end, o.ignore)
    for frame, hits in failures:
        print("CLEARANCE frame", frame, "; ".join(hits))
    complete = checked == o.end - o.start + 1 > 0
    print("CLEARANCE", "FAIL" if failures else "PASS" if complete else "OPEN", checked, "frames checked")
    sys.exit(0 if complete and not failures else 1)
