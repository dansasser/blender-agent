"""Render numbered PNG frames one at a time, using the camera each timeline marker names.

blender -b shot.blend --python draft.py -- renders/clip01-v001 --percent 50 --start 0 --end 119
blender -b shot.blend --python draft.py -- review/stills --percent 25 --frames 0,48,96

Rendering a range in one go can leave the first frame after a camera switch showing the old shot.
Setting the camera for every frame avoids that. The .blend file is never saved.
"""
import argparse
from pathlib import Path
import sys

import bpy


def camera_at(scene, frame):
    cuts = {}
    for marker in scene.timeline_markers:
        if marker.camera and cuts.setdefault(marker.frame, marker.camera) != marker.camera:
            raise ValueError(f"Two cameras are marked at frame {marker.frame}")
    past = [f for f in cuts if f <= frame]
    return cuts[max(past)] if past else scene.camera


def main():
    parser = argparse.ArgumentParser(prog="draft.py")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--percent", type=int, default=50)
    parser.add_argument("--start", type=int)
    parser.add_argument("--end", type=int)
    parser.add_argument("--frames", help="comma list for stills")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--resume", action="store_true", help="keep frames already in the folder")
    o = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if o.frames:
        frames = [int(x) for x in o.frames.split(",")]
    elif o.start is not None and o.end is not None and o.start <= o.end:
        frames = list(range(o.start, o.end + 1))
    else:
        parser.error("Give --start and --end, or --frames")
    # Blender reads a bare relative render path from the drive root. Make it absolute here.
    folder = o.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.glob("f_*.png")) and not o.resume:
        parser.error("That folder already has frames. Use a new version, or --resume")
    scene = bpy.context.scene
    scene.render.resolution_percentage = o.percent
    scene.render.use_file_extension = True
    scene.render.image_settings.file_format = "PNG"
    if o.samples:
        scene.eevee.taa_render_samples = o.samples
    for frame in frames:
        path = folder / f"f_{frame:04d}.png"
        if path.exists():
            continue
        camera = camera_at(scene, frame)
        if not camera:
            raise ValueError(f"No camera at frame {frame}")
        # frame_set can switch to the marker camera, so set ours after it.
        scene.frame_set(frame)
        scene.camera = camera
        bpy.context.view_layer.update()
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
    missing = [f for f in frames if not (folder / f"f_{f:04d}.png").is_file()]
    print("DRAFT", "FAIL missing " + str(missing) if missing else "DONE", len(frames), "frames")
    sys.exit(bool(missing))


if __name__ == "__main__":
    main()
