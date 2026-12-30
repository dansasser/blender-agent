"""Render numbered PNG frames one at a time, using the camera each timeline marker names.

blender -b shot.blend --python draft.py -- renders/clip01-v001 --percent 50 --start 0 --end 119
blender -b shot.blend --python draft.py -- review/stills --percent 25 --frames 0,48,96

Rendering a range in one go can leave the first frame after a camera switch showing the old shot.
Setting the camera for every frame avoids that. The .blend file is never saved.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

import bpy


def _find_tools_dir(start: Path) -> Path:
    """Locate tools/ownership.py for both repo checkouts and copied skill folders."""
    import os
    here = start.resolve()
    for parent in (here, *here.parents):
        candidate = parent / "tools" / "ownership.py"
        if candidate.is_file():
            return parent / "tools"
        note = parent / "AGENTS.md"
        if note.is_file():
            for line in note.read_text(encoding="utf-8").splitlines():
                token = line.strip().strip(chr(96)).strip()
                if not token or token.startswith("#"):
                    continue
                try:
                    pkg = Path(token)
                    if not pkg.is_absolute():
                        pkg = (parent / token).resolve()
                    if (pkg / "tools" / "ownership.py").is_file():
                        return pkg / "tools"
                except (OSError, ValueError):
                    # Project instructions also contain prose that is not a valid path.
                    continue
    env = os.environ.get("BLENDER_AGENT_ROOT")
    if env and (Path(env) / "tools" / "ownership.py").is_file():
        return Path(env) / "tools"
    raise ModuleNotFoundError(
        "Could not locate tools/ownership.py. Run from the Blender Agent package, "
        "or set BLENDER_AGENT_ROOT to that package folder."
    )

_TOOLS_DIR = _find_tools_dir(Path(__file__).resolve().parent)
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
    # Capture the caller's state before any temporary render-setting changes.
    initially_dirty = bool(bpy.data.is_dirty)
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
    def _scene_disk_sha():
        try:
            return ownership.file_sha256(bpy.data.filepath) if bpy.data.filepath and Path(bpy.data.filepath).is_file() else ""
        except FileNotFoundError:
            return ""

    initial_scene_path = bpy.data.filepath
    initial_scene_sha = _scene_disk_sha()

    def _reject_changed_scene():
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "stage": "draft_render",
            "rule_violated": "SCENE_CHANGED_DURING_RENDER",
            "scene": initial_scene_path or None,
            "error": (
                f"Scene file changed on disk during rendering: {initial_scene_path}. "
                "Reopen the saved scene and render into a new output folder."
            ),
        }, indent=2))
        sys.exit(2)

    def _require_unchanged_scene():
        if bpy.data.filepath != initial_scene_path or _scene_disk_sha() != initial_scene_sha:
            _reject_changed_scene()

    # Hard-stop on ownership violations BEFORE creating folders or rendering any frame.
    own = ownership.validate_open_scene(registry_path=o.registry, scene_role=o.scene_role)
    if not own["pass"]:
        print(json.dumps({"ok": False, "blocked": True, "stage": "draft_render", "ownership": own}, indent=2))
        sys.exit(2)
    # Provenance hashes the saved file, so the open scene must match a saved .blend.
    scene_file = bpy.data.filepath
    missing_file = not scene_file or not Path(scene_file).is_file()
    dirty = initially_dirty or bool(bpy.data.is_dirty)
    if missing_file or dirty:
        reason = (
            "The open scene has never been saved, or its saved .blend file is missing."
            if missing_file else "The open scene has unsaved changes."
        )
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "stage": "draft_render",
            "rule_violated": "UNSAVED_SCENE",
            "scene": scene_file or None,
            "error": reason + " Save the .blend before rendering so provenance matches the exact rendered scene.",
        }, indent=2))
        sys.exit(2)

    _require_unchanged_scene()
    if own.get("scene_sha256") != initial_scene_sha:
        _reject_changed_scene()
    snapshot_asset_revisions = copy.deepcopy(own.get("asset_revisions", {}))

    # Blender reads a bare relative render path from the drive root. Make it absolute here.
    folder = o.folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    retained_frames = sorted(folder.glob("f_*.png"))
    existing_frames = [folder / f"f_{frame:04d}.png" for frame in frames if (folder / f"f_{frame:04d}.png").exists()]
    if retained_frames and not o.resume:
        parser.error("That folder already has frames. Use a new version, or --resume")

    def _folder_records(reg, reg_file):
        root = reg_file.parent
        folder_rel = ownership._rel_posix(folder, root)
        found = []
        for item in reg.get("renders", []):
            recorded = str(item.get("output_path", "")).replace("\\", "/")
            if recorded == folder_rel or recorded.startswith(folder_rel + "/"):
                found.append(item)
        return found

    def _provenance_mismatch(records, current_scene_sha, current_revisions):
        if not records:
            return True
        for previous in records:
            if previous.get("stale"):
                return True
            if previous.get("scene_sha256") != current_scene_sha:
                return True
            if previous.get("asset_revisions", {}) != current_revisions:
                return True
        return False

    current_scene_sha = initial_scene_sha
    records = []
    reg_file = None
    if own.get("registry"):
        reg_file, reg = ownership.load_registry(own["registry"])
        records = _folder_records(reg, reg_file)

    # Retained frames anywhere in the folder, including ranges disjoint from this request,
    # must keep the provenance they were rendered with.
    if o.resume and retained_frames and own.get("registry"):
        if _provenance_mismatch(records, current_scene_sha, snapshot_asset_revisions):
            print(json.dumps({
                "ok": False,
                "blocked": True,
                "stage": "draft_resume",
                "error": "Retained frames do not have matching provenance for the current scene and asset revisions.",
                "previous": records,
            }, indent=2))
            sys.exit(2)

    # A locked destination keeps its record. Do not render a different scene or revision into it,
    # even when the PNGs were deleted.
    if own.get("registry"):
        locked_records = [item for item in records if item.get("locked")]
        if locked_records and _provenance_mismatch(locked_records, current_scene_sha, snapshot_asset_revisions):
            print(json.dumps({
                "ok": False,
                "blocked": True,
                "stage": "draft_locked",
                "error": "Locked destination has different provenance. Use a new output path.",
                "previous": locked_records,
            }, indent=2))
            sys.exit(2)

    def _action_name():
        for obj in bpy.context.scene.objects:
            if obj.type == "ARMATURE" and obj.animation_data and obj.animation_data.action:
                return obj.animation_data.action.name
        return ""

    def _covered_range():
        numbers = []
        for path in folder.glob("f_*.png"):
            stem = path.stem
            if stem.startswith("f_") and stem[2:].isdigit():
                numbers.append(int(stem[2:]))
        numbers.extend(frames)
        return (min(numbers), max(numbers))

    if own.get("registry") and not (o.resume and retained_frames and records):
        active_cam = camera_at(bpy.context.scene, frames[0])
        # Provisional provenance stays unlocked so an interrupted or failed render can be retried.
        try:
            ownership.record_render_provenance(
                own["registry"],
                output_path=folder,
                scene_path=initial_scene_path,
                camera=active_cam.name if active_cam else "",
                action=_action_name(),
                frame_range=(min(frames), max(frames)),
                asset_revisions=snapshot_asset_revisions,
                locked=False,
                scene_sha256=initial_scene_sha,
            )
        except ownership.RenderSceneChangedError:
            _reject_changed_scene()
    scene = bpy.context.scene
    scene.render.resolution_percentage = o.percent
    scene.render.use_file_extension = True
    scene.render.image_settings.file_format = "PNG"
    if o.samples:
        scene.eevee.taa_render_samples = o.samples
    for frame in frames:
        _require_unchanged_scene()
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
    _require_unchanged_scene()
    if not missing and own.get("registry"):
        active_cam = camera_at(scene, frames[0])
        try:
            ownership.record_render_provenance(
                own["registry"],
                output_path=folder,
                scene_path=initial_scene_path,
                camera=active_cam.name if active_cam else "",
                action=_action_name(),
                frame_range=_covered_range(),
                asset_revisions=snapshot_asset_revisions,
                locked=o.locked,
                scene_sha256=initial_scene_sha,
            )
        except ownership.RenderSceneChangedError:
            _reject_changed_scene()
    print("DRAFT", "FAIL missing " + str(missing) if missing else "DONE", len(frames), "frames")
    sys.exit(bool(missing))


if __name__ == "__main__":
    main()
