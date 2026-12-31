# Adapted from https://github.com/EL4CTEO/blender-skills (MIT License).
# Copyright (c) 2026 EL4CTEO
# Modifications for Blender Agent: standalone helpers inlined; see the repository README credits.

"""Check a camera against evaluated subject bounds or fit a new static camera across sampled frames.

Adapted from EL4CTEO/blender-skills (skills/blender-camera-framing/scripts/camera_frame.py), MIT
License, Copyright (c) 2026 EL4CTEO. Standalone: no shared helper module is needed.

Usage:
  blender -b shot.blend --python camera_frame.py -- --objects Body Bag --camera Main --frames 1-96:4
  blender -b shot.blend --python camera_frame.py -- --collection Product --vertices --frames 1-48 --min-fill 0.9
  blender -b shot.blend --python camera_frame.py -- --objects Chair --create Product --activate
      --safe 0.06 0.08 0.65 0.92 --azimuth 30 --elevation 12 --lens 70 --save framed.blend
  Python: camera_frame.run(objects=["Hero"], frames="1,12,24", create="Portrait", projection="ORTHO")
Prints one JSON object with "pass", "fill", "bounds", "failed_count" and "failures".
Exit status: 0 when the check ran (even if "pass" is false), 1 on an execution error, and
1 when --require-pass is given and "pass" is false. Argument errors exit 2.
"""
import math
import os
import sys

from pathlib import Path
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
import numpy as np
from mathutils import Vector

# ---- Standalone helpers adapted from shared/_bpyx.py (MIT, Copyright (c) 2026 EL4CTEO) ----
import argparse
import json
import re


def _argv():
    """Arguments after '--' (Blender ignores them)."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def _default(o):
    if isinstance(o, (set, frozenset)):
        return sorted(o)
    if hasattr(o, "__len__") and not isinstance(o, str):
        try:
            return [round(v, 5) if isinstance(v, float) else v for v in o]
        except TypeError:
            pass
    return str(o)


def _emit(data):
    """Print the result as one JSON object."""
    print(json.dumps(data, indent=2, default=_default, allow_nan=False), flush=True)
    return data


def _r(v, n=4):
    """Round a float or a vector for compact JSON."""
    if isinstance(v, float):
        return round(v, n)
    return [round(x, n) for x in v]


def _objects(names=None, types=("MESH",)):
    """Resolve names -> objects. No names: selected of the given types, else all visible of those types."""
    if names is not None:
        if isinstance(names, str):
            names = [names]
        names = list(dict.fromkeys(names))
        if not names:
            raise ValueError("empty object list: pass names or omit objects for default scope")
        missing = [n for n in names if n not in bpy.data.objects]
        if missing:
            raise KeyError(f"objects not found: {missing}")
        return [bpy.data.objects[n] for n in names]
    bpy.context.view_layer.update()
    pool = [o for o in bpy.context.view_layer.objects if not types or o.type in types]
    sel = [o for o in pool if o.select_get()]
    return sel or [o for o in pool if o.visible_get()]


def _frame_numbers(spec, scene):
    """Parse comma-separated frames and inclusive ranges. A stride still samples the endpoint."""
    if spec is None:
        return [scene.frame_current]
    frames = []
    for token in str(spec).split(","):
        match = re.fullmatch(r"(-?\d+)(?:-(-?\d+)(?::(\d+))?)?", token.strip())
        if not match:
            raise ValueError(f"invalid frame {token!r}: use 1,4,8 or 1-48:4")
        start, end, step = match.groups()
        start, end, step = int(start), int(end or start), int(step or 1)
        if not -1048574 <= start <= end <= 1048574 or step < 1:
            raise ValueError(f"invalid frame range or stride: {token}")
        frames.extend(range(start, end + 1, step))
        if frames[-1] != end:
            frames.append(end)
    return list(dict.fromkeys(frames))
# ---- end standalone helpers ----

DEFAULT_SAFE = (0.05, 0.05, 0.95, 0.95)
SIDES = ("left", "bottom", "right", "top")
SUBJECTS = {"MESH", "CURVE", "SURFACE", "FONT", "CURVES", "VOLUME", "POINTCLOUD", "GREASEPENCIL"}


def _points(objects, depsgraph, vertices=False):
    """Return coordinates detached from evaluated datablocks before the next frame_set."""
    points = []
    target_originals = {ob.original for ob in objects}
    gn_points_by_orig = {}
    # Extract instance world coordinates immediately inside the depsgraph iterator
    # (Blender forbids retaining DepsgraphObjectInstance wrappers past iteration).
    for inst in depsgraph.object_instances:
        if not (inst.is_instance and inst.parent is not None and inst.parent.original in target_originals):
            continue
        iob = inst.object
        if vertices and iob.type == "MESH" and iob.data.vertices:
            ilocal = np.empty((len(iob.data.vertices), 3), dtype=np.float32)
            iob.data.vertices.foreach_get("co", ilocal.ravel())
        else:
            ilocal = np.array(iob.bound_box, dtype=float)
            if ilocal.shape != (8, 3) or np.all(ilocal == -1):
                continue
        imat = np.array(inst.matrix_world, dtype=float)
        iworld = ilocal @ imat[:3, :3].T + imat[:3, 3]
        if np.isfinite(iworld).all():
            gn_points_by_orig.setdefault(inst.parent.original, []).append(iworld)
    for ob in objects:
        evaluated = ob.evaluated_get(depsgraph)
        gn_pts = gn_points_by_orig.get(ob.original, [])
        if gn_pts:
            points.extend(gn_pts)
            if evaluated.type != "MESH" or not evaluated.data.vertices:
                continue
        if vertices:
            if evaluated.type != "MESH" or not evaluated.data.vertices:
                raise ValueError(f"{ob.name}: --vertices needs evaluated mesh vertices")
            local = np.empty((len(evaluated.data.vertices), 3), dtype=np.float32)
            evaluated.data.vertices.foreach_get("co", local.ravel())
        else:
            local = np.array(evaluated.bound_box, dtype=float)
            if local.shape != (8, 3) or np.all(local == -1):
                raise ValueError(f"{ob.name}: no evaluated bounds")
        matrix = np.array(evaluated.matrix_world, dtype=float)
        world = local @ matrix[:3, :3].T + matrix[:3, 3]
        if not np.isfinite(world).all():
            raise ValueError(f"{ob.name}: non-finite world bounds")
        points.append(world)
    return np.concatenate(points)


def _window(data, scene):
    """Camera-plane coordinates at unit depth, including sensor fit, lens shift and pixel aspect."""
    if data.type not in {"PERSP", "ORTHO"}:
        raise ValueError(f"{data.type} needs a non-linear projection check")
    corners = np.array(data.view_frame(scene=scene))
    plane = corners[:, :2]
    if data.type == "PERSP":
        plane = plane / -corners[:, 2:3]
    return plane.min(axis=0), plane.max(axis=0)


def _axes(cam, scene, safe, azimuth, elevation):
    az, el = math.radians(azimuth), math.radians(elevation)
    forward = Vector((-math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), -math.sin(el)))
    rotation = forward.to_track_quat("-Z", "Y")
    cam.rotation_euler = rotation.to_euler()
    data = cam.data
    if data.type == "ORTHO":
        data.ortho_scale = 1.0
    lo, hi = _window(data, scene)
    left = lo + safe[:2] * (hi - lo)
    right = lo + safe[2:] * (hi - lo)
    return np.array(rotation.to_matrix()), left, right


def _support(points, basis, left, right):
    """Keep extrema of each linear constraint in _fit, at most 10 points per sample."""
    local = points @ basis
    xy, z = local[:, :2], local[:, 2:3]
    indices = np.concatenate([local.argmin(axis=0), local.argmax(axis=0),
                              (xy + z * right).argmax(axis=0), (xy + z * left).argmin(axis=0)])
    return points[indices]


def _fit(cam, points, basis, left, right):
    data = cam.data
    origin = (points.min(axis=0) + points.max(axis=0)) / 2
    local = (points - origin) @ basis
    xy, z = local[:, :2], local[:, 2:3]
    size = np.linalg.norm(np.ptp(local, axis=0))
    if size < 1e-7:
        raise ValueError("the combined subject has zero extent")
    if data.type == "PERSP":
        # For each point, left <= (x - cx) / (distance - z) <= right.
        # Intersect the permissible camera positions along both axes, then center in the slack.
        lower = (xy + z * right).max(axis=0)
        upper = (xy + z * left).min(axis=0)
        distance = max(((lower - upper) / (right - left)).max(), z.max() + max(size * 0.01, 0.001))
        offset = (lower + upper - (left + right) * distance) / 2
    else:
        scale = (np.ptp(xy, axis=0) / (right - left)).max()
        if scale <= 0:
            raise ValueError("subject projects to a point from this direction")
        data.ortho_scale = float(scale)
        distance = z.max() + max(size, 0.001)
        offset = (xy.min(axis=0) + xy.max(axis=0) - (left + right) * scale) / 2
    cam.location = origin + basis @ np.array([*offset, distance])
    data.clip_start = float(min(data.clip_start, (distance - z.max()) / 2))
    data.clip_end = float(max(data.clip_end, distance - z.min() + size))
    data.dof.focus_distance = float(distance)


def _project(cam, scene, points, safe):
    data = cam.data
    lo, hi = _window(data, scene)
    view = np.array(cam.matrix_world.normalized().inverted())
    local = points @ view[:3, :3].T + view[:3, 3]
    depth = -local[:, 2]
    failures = []
    if depth.min() < data.clip_start:
        failures.append("behind" if depth.min() <= 0 else "near_clip")
    if depth.max() > data.clip_end:
        failures.append("far_clip")
    if data.type == "PERSP" and depth.min() <= 0:
        return None, failures
    plane = local[:, :2] if data.type == "ORTHO" else local[:, :2] / depth[:, None]
    uv = (plane - lo) / (hi - lo)
    bounds = np.concatenate((uv.min(axis=0), uv.max(axis=0)))
    margins = (bounds - safe) * [1, 1, -1, -1]
    failures.extend(side for side, margin in zip(SIDES, margins)
                    if margin < -1e-5)
    return bounds, failures


def run(objects=None, camera=None, create=None, activate=False, projection="PERSP", lens=50.0,
        azimuth=30.0, elevation=15.0, safe=DEFAULT_SAFE, frames=None, collection=None,
        vertices=False, min_fill=None, registry=None, scene_role="stage"):
    own = ownership.validate_open_scene(registry_path=registry, scene_role=scene_role)
    if not own["pass"]:
        return {
            "ok": False,
            "pass": False,
            "error": "Ownership validation failed",
            "ownership": own,
        }
    if (objects is None) == (collection is None):
        raise ValueError("choose subjects with --objects or --collection")
    if min_fill is not None and not 0 <= min_fill <= 1:
        raise ValueError("--min-fill must be a fraction in [0,1]")
    if camera and create or activate and not create:
        raise ValueError("use --camera to check, or --create with optional --activate to fit a new camera")
    if create and create in bpy.data.objects:
        raise ValueError(f"{create!r} exists. Choose a new name or use --camera to check it")
    safe = np.asarray(safe, dtype=float)
    if safe.shape != (4,) or not (np.all(safe[:2] >= 0) and np.all(safe[2:] <= 1)
                                  and np.all(safe[:2] < safe[2:])):
        raise ValueError("--safe needs left bottom right top in [0,1] with positive width and height")
    if projection not in {"PERSP", "ORTHO"} or not 1 <= lens <= 5000 or not -90 <= elevation <= 90:
        raise ValueError("check projection, lens (1–5000 mm) and elevation (-90 to 90)")
    if not math.isfinite(azimuth):
        raise ValueError("azimuth must be finite")
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    if collection is not None:
        group = bpy.data.collections.get(collection)
        targets = [o for o in group.all_objects if o.type in SUBJECTS] if group else []
        if not targets:
            raise ValueError(f"{collection!r}: collection not found or contains no geometry")
    else:
        targets = _objects(objects)
    for ob in targets:
        if ob.type not in SUBJECTS:
            raise ValueError(f"{ob.name}: select the geometry under this {ob.type}")
        if bpy.context.view_layer.objects.get(ob.name) != ob:
            raise ValueError(f"{ob.name} is outside the active view layer")
    active = scene.camera
    cam = scene.objects.get(camera) if camera else active
    if not create and (cam is None or cam.type != "CAMERA"):
        raise ValueError("no camera to check. Pass --camera NAME or --create NEW_NAME")
    sample = _frame_numbers(frames, scene)
    old_frame = scene.frame_current, scene.frame_subframe
    observations, samples, failed = [], [], []
    warnings = [f"{o.name} is hidden for rendering" for o in targets if o.hide_render]
    if scene.render.use_border:
        warnings.append("Render region enabled. Bounds refer to the full frame.")
    if any(m.camera for m in scene.timeline_markers):
        warnings.append("Camera markers can switch the render camera. This check uses one camera throughout.")
    new_cam = None
    try:
        if create:
            data = bpy.data.cameras.new(create)
            new_cam = cam = bpy.data.objects.new(create, data)
            data.type, data.lens = projection, lens
            axes = _axes(cam, scene, safe, azimuth, elevation)
        for frame in sample:
            scene.frame_set(frame)
            dg = bpy.context.evaluated_depsgraph_get()
            points = _points(targets, dg, vertices)
            if create:
                samples.append(_support(points, *axes) if vertices else points)
            else:
                observations.append(_project(cam.evaluated_get(dg), scene, points, safe))
        if create:
            _fit(cam, np.concatenate(samples), *axes)
            scene.collection.objects.link(cam)
            bpy.context.view_layer.update()
            # A different vertex may be closest to an edge after perspective division.
            # Re-evaluate one frame at a time instead of retaining the entire animation.
            for frame, points in zip(sample, samples):
                if vertices:
                    scene.frame_set(frame)
                    points = _points(targets, bpy.context.evaluated_depsgraph_get(), True)
                observations.append(_project(cam, scene, points, safe))
        boxes, projected_frames = [], []
        for frame, (box, issues) in zip(sample, observations):
            if box is not None:
                boxes.append(box)
                projected_frames.append(frame)
            if issues:
                failed.append({"frame": frame, "issues": issues, "bounds": _r(box, 6) if box is not None else None})
        union = tightest = fill = None
        if boxes:
            low, high = np.min(boxes, axis=0)[:2], np.max(boxes, axis=0)[2:]
            union = _r([*low, *high], 6)
            fill = float(np.max((high - low) / (safe[2:] - safe[:2])))
            indices = np.argmin(np.asarray(boxes) * [1, 1, -1, -1], axis=0)
            tightest = {edge: projected_frames[i] for edge, i in zip(SIDES, indices)}
        underfilled = min_fill is not None and (fill is None or fill < min_fill - 1e-5)
        result = {"ok": True, "pass": not failed and not underfilled, "camera": cam.name, "created": bool(create),
                  "method": "vertices" if vertices else "boxes", "fill": round(fill, 6) if fill is not None else None,
                  "min_fill": min_fill, "underfilled": underfilled,
                  "subjects": [ob.name for ob in targets], "safe": safe.tolist(), "bounds": union,
                  "tightest_frames": tightest,
                  "samples": len(sample), "failed_count": len(failed), "failures": failed[:20],
                  "warnings": warnings}
    except Exception:
        if new_cam is not None:
            data = new_cam.data
            bpy.data.objects.remove(new_cam, do_unlink=True)
            if not data.users:
                bpy.data.cameras.remove(data)
        raise
    finally:
        scene.frame_set(old_frame[0], subframe=old_frame[1])
        if scene.camera != active:
            scene.camera = active
    if activate:
        scene.camera = cam
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                allow_abbrev=False)
    subjects = p.add_mutually_exclusive_group(required=True)
    subjects.add_argument("--objects", nargs="+", help="geometry to keep in shot")
    subjects.add_argument("--collection", help="include geometry in this collection and its children")
    p.add_argument("--vertices", action="store_true", help="project evaluated mesh vertices instead of box corners")
    p.add_argument("--min-fill", type=float, help="minimum fraction of safe width or height used across the shot")
    p.add_argument("--camera", help="check this existing camera (default: scene camera)")
    p.add_argument("--create", help="fit a new static camera with a unique name")
    p.add_argument("--activate", action="store_true", help="set the newly fitted camera as the render camera")
    p.add_argument("--projection", default="PERSP", choices=["PERSP", "ORTHO"])
    p.add_argument("--lens", type=float, default=50.0, help="perspective focal length in mm for --create")
    p.add_argument("--azimuth", type=float, default=30.0, help="degrees from -Y toward +X")
    p.add_argument("--elevation", type=float, default=15.0, help="degrees above the horizontal plane")
    p.add_argument("--safe", type=float, nargs=4, default=DEFAULT_SAFE, help="left bottom right top in [0,1]")
    p.add_argument("--frames", help="e.g. 1,12,24 or 1-120:4 (include endpoints)")
    p.add_argument("--save", help="save the resulting .blend")
    p.add_argument("--registry", help="Optional path to production-registry.json (auto-discovered if omitted)")
    p.add_argument("--require-pass", action="store_true",
                   help='exit with status 1 when the result has "pass": false')
    p.prog = os.path.basename(__file__)
    args = vars(p.parse_args(_argv()))
    require_pass = args.pop("require_pass")
    save = args.pop("save", None)
    registry = args.pop("registry", None)
    try:
        own = ownership.validate_open_scene(registry_path=registry, scene_role="stage")
        if not own["pass"]:
            _emit({"ok": False, "pass": False, "error": "Ownership validation failed", "ownership": own})
            sys.exit(2)
        if save and not save.lower().endswith(".blend"):
            raise ValueError("--save needs a .blend filename")
        result = run(**args, registry=registry)
        if result.get("error") == "Ownership validation failed":
            _emit(result)
            sys.exit(2)
        if save and result.get("ok", True):
            path = os.path.abspath(bpy.path.abspath(save))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            status = bpy.ops.wm.save_as_mainfile(filepath=path)
            if status != {"FINISHED"} or not os.path.isfile(path) or not os.path.getsize(path):
                raise RuntimeError(f"could not save {path}: {sorted(status)}")
            result["saved"] = path
    except Exception as e:  # report, don't dump a traceback into agent context
        _emit({"ok": False, "error": f"{type(e).__name__}: {e}"})
        sys.exit(1)
    _emit(result)
    if require_pass and not result.get("pass"):
        sys.exit(1)
