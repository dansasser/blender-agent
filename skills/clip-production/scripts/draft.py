"""Render numbered PNG frames one at a time, using the camera each timeline marker names.

blender -b shot.blend --python draft.py -- renders/clip01-v001 --percent 50 --start 0 --end 119
blender -b shot.blend --python draft.py -- review/stills --percent 25 --frames 0,48,96

Rendering a range in one go can leave the first frame after a camera switch showing the old shot.
Setting the camera for every frame avoids that. The .blend file is never saved.
"""
import argparse
import json
from pathlib import Path
import sys

import bpy

_TOOLS_DIR = Path(__file__).resolve().parents[3] / 'tools'
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))
import ownership  # noqa: E402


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
    parser.add_argument("--registry", help="Path to production-registry.json (auto-discovered if omitted)")
    parser.add_argument("--scene-role", choices=("stage", "set"), default="stage")
    parser.add_argument("--locked", action="store_true", help="Mark recorded render provenance as locked footage")
    o = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if o.frames:
        frames = [int(x) for x in o.frames.split(",")]
    elif o.start is not None and o.end is not None and o.start <= o.end:
        frames = list(range(o.start, o.end + 1))
    else:
        parser.error("Give --start and --end, or --frames")
    # Hard-stop on ownership violations BEFORE creating folders or rendering any frame.
    own = ownership.validate_open_scene(registry_path=o.registry, scene_role=o.scene_role)
    if not own["pass"]:
        print(json.dumps({"ok": False, "blocked": True, "stage": "draft_render", "ownership": own}, indent=2))
        sys.exit(2)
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
    if not missing and own.get("registry"):
        active_cam = camera_at(scene, frames[0])
        action_name = ""
        for obj in scene.objects:
            if obj.type == "ARMATURE" and obj.animation_data and obj.animation_data.action:
                action_name = obj.animation_data.action.name
                break
        out_target = folder / f"f_{frames[0]:04d}.png" if len(frames) == 1 else folder
        ownership.record_render_provenance(
            own["registry"],
            output_path=out_target,
            scene_path=bpy.data.filepath,
            camera=active_cam.name if active_cam else "",
            action=action_name,
            frame_range=(min(frames), max(frames)),
            asset_revisions=own.get("asset_revisions", {}),
            locked=o.locked,
        )
    print("DRAFT", "FAIL missing " + str(missing) if missing else "DONE", len(frames), "frames")
    sys.exit(bool(missing))


if __name__ == "__main__":
    main()
