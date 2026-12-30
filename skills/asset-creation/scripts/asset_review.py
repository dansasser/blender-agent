"""Validate a Blender asset collection and optionally render neutral gray 4-angle stills.

With --render-dir and --reference <image>, also renders a front close-up of the
upper part of the asset and writes a side-by-side reference sheet
(compare_ref.png) and a front reference overlay (overlay_front.png) for visual
likeness checks. Image compositing uses only Blender's bundled Python and numpy.

Never modifies or saves over the input .blend file.

Example (background Blender):
  blender --background hero_v001.blend --python asset_review.py -- \
    --collection Hero --render-dir renders/hero_v001_gray --gray-override \
    --report renders/hero_v001_gray/report.json

Reference comparison (requires --render-dir):
  blender --background hero_v001.blend --python asset_review.py -- \
    --collection Hero --render-dir renders/hero_v001_gray --gray-override \
    --reference references/hero_front.png --report renders/hero_v001_gray/report.json
"""
from pathlib import Path
import argparse
import json
import math
import os
import sys

import numpy as np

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
from mathutils import Vector

SCALE_TOL = 1e-4
ORIGIN_Z_TOL = 0.01
ORIGIN_BOUNDS_MARGIN_RATIO = 0.10
RENDERABLE_TYPES = {"MESH", "CURVE", "SURFACE", "FONT", "CURVES"}
GEOMETRY_TYPES = RENDERABLE_TYPES | {"ARMATURE"}
RENDER_VIEWS = (
    ("front", 0.0, 6.0),
    ("side", 90.0, 6.0),
    ("three_quarter", 35.0, 12.0),
    ("back", 180.0, 8.0),
)
FRONT_VIEW = RENDER_VIEWS[0]
CLOSEUP_FRACTION = 0.45
CLOSEUP_NAME = "closeup_front"
COMPARE_NAME = "compare_ref"
OVERLAY_NAME = "overlay_front"
SHEET_BACKGROUND = 0.16
SHEET_DIVIDER = 0.42
OVERLAY_ALPHA = 0.48


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", required=True, help="Asset root collection name")
    parser.add_argument("--render-dir", help="Optional output folder for 4-angle stills")
    parser.add_argument("--gray-override", action="store_true",
                        help="Apply non-destructive neutral gray clay review shader for renders")
    parser.add_argument("--report", help="Optional JSON output path for validation metrics")
    parser.add_argument("--registry", help="Optional production-registry.json for Gate 6 dependency-closure check")
    parser.add_argument("--asset-id", help="Registered asset_id when running Gate 6 dependency-closure check")
    parser.add_argument("--size", default="960x960", help="Render size WIDTHxHEIGHT (default: 960x960)")
    parser.add_argument("--samples", type=int, default=32, help="Render samples where supported")
    parser.add_argument(
        "--reference",
        help=(
            "Optional reference image. Requires --render-dir. Adds closeup_front.png, "
            "compare_ref.png (reference | front | close-up) and overlay_front.png"
        ),
    )
    return parser.parse_args(argv)


def iter_collection_objects(collection):
    seen = set()
    stack = [collection]
    while stack:
        col = stack.pop()
        for obj in col.objects:
            if obj.name not in seen:
                seen.add(obj.name)
                yield obj
        stack.extend(col.children)


def _original(obj):
    return getattr(obj, "original", obj)


def _in_allowed(obj, allowed):
    if obj is None:
        return False
    return obj in allowed or _original(obj) in allowed


def _expand_bounds(eval_obj, matrix, mins, maxs):
    corners = getattr(eval_obj, "bound_box", None)
    if not corners:
        return False
    found = False
    for corner in corners:
        world_pt = matrix @ Vector(corner)
        found = True
        for axis in range(3):
            mins[axis] = min(mins[axis], world_pt[axis])
            maxs[axis] = max(maxs[axis], world_pt[axis])
    return found


def world_bounds(objects, depsgraph):
    """World bounds of collection geometry, including collection-instance contents."""
    allowed = set()
    for obj in objects:
        allowed.add(obj)
        allowed.add(_original(obj))

    mins = [math.inf, math.inf, math.inf]
    maxs = [-math.inf, -math.inf, -math.inf]
    found = False

    for inst in depsgraph.object_instances:
        obj = inst.object
        if obj.type not in RENDERABLE_TYPES:
            continue
        if obj.hide_render:
            continue
        if inst.is_instance:
            parent = inst.parent
            if parent is not None and parent.hide_render:
                continue
            if not _in_allowed(parent, allowed):
                continue
        elif not _in_allowed(obj, allowed):
            continue
        if _expand_bounds(obj, inst.matrix_world, mins, maxs):
            found = True

    if not found:
        return None
    size = [round(maxs[i] - mins[i], 4) for i in range(3)]
    center = [round((mins[i] + maxs[i]) * 0.5, 4) for i in range(3)]
    return {
        "min": [round(v, 4) for v in mins],
        "max": [round(v, 4) for v in maxs],
        "size_m": size,
        "center": center,
    }


def _is_collection_instance(obj):
    return obj.type == "EMPTY" and getattr(obj, "instance_type", None) == "COLLECTION"


def _is_named_root(obj):
    base = obj.name.split(".")[0].strip().lower()
    return base == "root" or base.endswith("_root") or base.startswith("root_")


def _root_objects(objects):
    """Objects that carry the asset-level pivot and must sit at the ground origin.

    Armatures and objects named as a root always count. A plain empty also counts
    when it is a top-level parent of other objects in the collection, whatever it
    is named (for example Hero or Blender's default Empty). When the collection
    holds a single geometry object and no armature, that object is the whole asset.
    Other objects are articulated sub-parts, which may pivot at their own joints.
    """
    members = set(objects)
    roots = {obj.name for obj in objects if obj.type == "ARMATURE" or _is_named_root(obj)}
    for obj in objects:
        if obj.type != "EMPTY" or _is_collection_instance(obj):
            continue
        if obj.parent is not None and obj.parent in members:
            continue
        if any(child in members for child in obj.children):
            roots.add(obj.name)
    asset_objects = [
        obj for obj in objects
        if obj.type in GEOMETRY_TYPES or _is_collection_instance(obj)
    ]
    has_armature = any(obj.type == "ARMATURE" for obj in objects)
    if not has_armature and len(asset_objects) == 1:
        roots.add(asset_objects[0].name)
    return roots


def _origin_near_bounds(loc, bounds):
    """True when the origin is inside or near the asset bounds, None when bounds are unknown."""
    if bounds is None:
        return None
    margin = max(ORIGIN_Z_TOL, ORIGIN_BOUNDS_MARGIN_RATIO * max(bounds["size_m"]))
    for axis in range(3):
        value = float(loc[axis])
        if value < bounds["min"][axis] - margin or value > bounds["max"][axis] + margin:
            return False
    return True


def _origin_report(objects, bounds):
    roots = _root_objects(objects)
    origins = []
    off_pivot = []
    for obj in objects:
        loc = obj.matrix_world.translation
        world_origin = [round(float(v), 4) for v in loc]
        near_ground = abs(float(loc.z)) <= ORIGIN_Z_TOL
        is_root = obj.name in roots
        near_bounds = _origin_near_bounds(loc, bounds)
        issue = None
        if is_root and not near_ground:
            issue = "root origin is not near ground Z=0"
        elif not is_root and near_bounds is False:
            issue = "sub-part origin is outside the asset bounds"
        elif not is_root and near_bounds is None:
            issue = "sub-part origin could not be checked because the asset has no evaluated bounds"
        origins.append({
            "name": obj.name,
            "type": obj.type,
            "world_origin": world_origin,
            "origin_z_near_ground": near_ground,
            "role": "root" if is_root else "sub_part",
            "origin_inside_or_near_bounds": near_bounds,
            "issue": issue,
        })
        if issue:
            off_pivot.append(obj.name)
    return origins, off_pivot


def validate_collection(name, *, registry=None, asset_id=None):
    col = bpy.data.collections.get(name)
    if col is None:
        raise ValueError(f"Collection not found: {name!r}")

    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    objects = list(iter_collection_objects(col))

    type_counts = {}
    unapplied_scale = []
    stray_lights = []
    stray_cameras = []

    for obj in objects:
        type_counts[obj.type] = type_counts.get(obj.type, 0) + 1
        if obj.type in {"MESH", "CURVE", "SURFACE", "ARMATURE"}:
            if any(abs(s - 1.0) > SCALE_TOL for s in obj.scale):
                unapplied_scale.append({
                    "name": obj.name,
                    "scale": [round(float(s), 5) for s in obj.scale],
                })
        if obj.type == "LIGHT":
            stray_lights.append(obj.name)
        elif obj.type == "CAMERA":
            stray_cameras.append(obj.name)

    bounds = world_bounds(objects, depsgraph)
    origins, off_pivot = _origin_report(objects, bounds)
    grounded = bounds is not None and abs(bounds["min"][2]) <= ORIGIN_Z_TOL
    warnings = []
    if not objects:
        warnings.append("Collection is empty.")
    if unapplied_scale:
        warnings.append(f"{len(unapplied_scale)} object(s) have unapplied scale.")
    if stray_lights:
        warnings.append(f"{len(stray_lights)} stray light(s) inside asset collection.")
    if stray_cameras:
        warnings.append(f"{len(stray_cameras)} stray camera(s) inside asset collection.")
    if bounds is not None and not grounded:
        warnings.append(
            f"Ground contact: lowest bound Z is {bounds['min'][2]} m (expected near 0.0 m if the geometry is grounded)."
        )
    if off_pivot:
        details = ", ".join(
            f"{entry['name']} ({entry['issue']})" for entry in origins if entry["issue"]
        )
        warnings.append(
            f"Object origin: {len(off_pivot)} origin(s) failed the origin check "
            f"(root and single-object origins must sit near ground Z=0.0 m; articulated sub-part "
            f"origins may sit at their joint pivot but must stay inside or near the asset bounds; "
            f"checked separately from geometry contact): " + details
        )

    ownership_report = ownership.validate_open_scene(registry_path=registry, scene_role="asset", asset_id=asset_id) if registry else None
    ownership_failed = ownership_report is not None and not ownership_report.get("pass", False)
    if ownership_failed:
        warnings.append("Ownership validation failed; see ownership.failures.")

    return {
        "file": bpy.data.filepath or "<unsaved>",
        "collection": name,
        "object_count": len(objects),
        "types": dict(sorted(type_counts.items())),
        "bounds": bounds,
        "ground_contact": {
            "lowest_bound_z": None if bounds is None else bounds["min"][2],
            "grounded": grounded,
            "tolerance_m": ORIGIN_Z_TOL,
        },
        "origins": origins,
        "origin_check": {
            "expected_pivot": (
                "root, armature and single-object origins at ground level (Z=0); "
                "articulated sub-part origins at the ground origin or at their joint pivot, "
                "inside or near the asset bounds"
            ),
            "tolerance_m": ORIGIN_Z_TOL,
            "bounds_margin_ratio": ORIGIN_BOUNDS_MARGIN_RATIO,
            "origins_off_expected_pivot": off_pivot,
            "ok": len(off_pivot) == 0,
        },
        "unapplied_scale": unapplied_scale,
        "stray_lights": stray_lights,
        "stray_cameras": stray_cameras,
        "front_convention": "-Y forward, +Z up",
        "ownership": ownership_report,
        "warnings": warnings,
        "ok": len(warnings) == 0 and not ownership_failed,
    }


def make_gray_material(name="_AssetReview_GrayClay"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (0.5, 0.5, 0.5, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.68
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.35
        bsdf.inputs["Metallic"].default_value = 0.0
    return mat


def _point_at(obj, target):
    direction = target - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def _parse_size(spec):
    parts = spec.lower().split("x")
    if len(parts) != 2:
        raise ValueError(f"Expected WIDTHxHEIGHT, got {spec!r}")
    w, h = int(parts[0]), int(parts[1])
    if w <= 0 or h <= 0:
        raise ValueError(f"Render size must be positive, got {spec!r}")
    return w, h


def _sample_targets(scene):
    targets = []
    if hasattr(scene, "cycles") and hasattr(scene.cycles, "samples"):
        targets.append((scene.cycles, "samples"))
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        targets.append((scene.eevee, "taa_render_samples"))
    return targets


def _set_samples(scene, samples):
    engine = scene.render.engine
    if engine == "CYCLES" and hasattr(scene, "cycles"):
        scene.cycles.samples = samples
    elif hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples


def _guard_report_path(report):
    if not report or not bpy.data.filepath:
        return
    report_path = Path(report).expanduser().resolve()
    blend_path = Path(bpy.data.filepath).expanduser().resolve()
    if os.path.normcase(str(report_path)) == os.path.normcase(str(blend_path)):
        raise ValueError("--report must not target the open .blend file")


def _asset_lights(collection):
    return [obj for obj in iter_collection_objects(collection) if obj.type == "LIGHT"]


def _same_path(a, b):
    return os.path.normcase(str(a)) == os.path.normcase(str(b))


def _collides(a, b):
    """True when two resolved paths name the same file, including through hard links."""
    if _same_path(a, b):
        return True
    try:
        return a.exists() and b.exists() and os.path.samefile(a, b)
    except OSError:
        return False


def _check_reference(args):
    """Validate --reference and return its resolved path, or None when not requested."""
    if not args.reference:
        return None
    if not args.render_dir:
        raise ValueError(
            "--reference requires --render-dir, because closeup_front.png, compare_ref.png "
            "and overlay_front.png are written into the render folder"
        )
    ref = Path(args.reference).expanduser().resolve()
    if not ref.exists():
        raise ValueError(f"--reference file not found: {args.reference}")
    if not ref.is_file():
        raise ValueError(f"--reference must be an image file, not a folder: {args.reference}")
    # Decode once up front so an unreadable reference fails before any render is written.
    _load_rgba(ref)
    return ref


def _planned_images(args):
    if not args.render_dir:
        return []
    out_dir = Path(args.render_dir).expanduser().resolve()
    names = [name for name, _, _ in RENDER_VIEWS]
    if args.reference:
        names += [CLOSEUP_NAME, COMPARE_NAME, OVERLAY_NAME]
    return [out_dir / f"{name}.png" for name in names]


def _check_output_collisions(args, ref):
    '''Reject outputs that would overwrite the open .blend, the reference, or another output.'''
    blend = Path(bpy.data.filepath).expanduser().resolve() if bpy.data.filepath else None
    images = _planned_images(args)
    report = Path(args.report).expanduser().resolve() if args.report else None
    for out in images + ([report] if report is not None else []):
        # Resolve each output itself so a symlinked output file cannot slip past the check.
        target = out.resolve()
        if blend is not None and _collides(target, blend):
            raise ValueError(f"Output {out} would overwrite the open .blend file")
        if ref is not None and _collides(target, ref):
            raise ValueError(f"Output {out} would overwrite the --reference image; choose another folder or name")
    if report is not None:
        for image in images:
            if _collides(report.resolve(), image.resolve()):
                raise ValueError(f"--report {report} would overwrite the rendered image {image}; choose another report path")


def _load_rgba(path):
    """Load an image as a bottom-up float32 (H, W, 4) array of stored display values."""
    try:
        img = bpy.data.images.load(str(path), check_existing=False)
    except RuntimeError as exc:
        raise ValueError(f"Could not load image {path}: {exc}") from exc
    try:
        width, height = int(img.size[0]), int(img.size[1])
        channels = int(img.channels)
        if width <= 0 or height <= 0 or channels <= 0:
            raise ValueError(f"Could not read image (unsupported or unreadable image file): {path}")
        buf = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(buf)
        # 8-bit images return their stored display values, but float buffers (16-bit PNG,
        # TIFF, EXR) return scene-linear values. Encode those to sRGB so the reference
        # keeps its normal brightness in the comparison images.
        linear = bool(img.is_float) and img.colorspace_settings.name != "Non-Color"
        premultiplied = img.alpha_mode == "PREMUL"
    finally:
        bpy.data.images.remove(img)
    if buf.size != width * height * channels:
        raise ValueError(f"Unexpected pixel layout in image: {path}")
    data = buf.reshape(height, width, channels)
    rgba = np.ones((height, width, 4), dtype=np.float32)
    if channels >= 3:
        rgba[..., :3] = data[..., :3]
        if channels >= 4:
            rgba[..., 3] = data[..., 3]
    else:
        rgba[..., :3] = data[..., :1]
        if channels == 2:
            rgba[..., 3] = data[..., 1]
    if premultiplied:
        alpha = rgba[..., 3:4]
        rgba[..., :3] = np.where(alpha > 1e-6, rgba[..., :3] / np.maximum(alpha, 1e-6), 0.0)
    if linear:
        rgba[..., :3] = _linear_to_srgb(rgba[..., :3])
    return np.clip(rgba, 0.0, 1.0)


def _linear_to_srgb(values):
    values = np.clip(values, 0.0, 1.0)
    return np.where(values <= 0.0031308, values * 12.92, 1.055 * np.power(values, 1.0 / 2.4) - 0.055)


def _save_rgba(path, rgba):
    """Save a bottom-up float32 (H, W, 4) array as PNG without changing its stored values."""
    height, width = rgba.shape[:2]
    img = bpy.data.images.new("_AssetReview_Composite", width=width, height=height, alpha=True)
    try:
        # Byte images keep pixel values as stored, so the PNG matches the source renders
        # instead of being re-encoded through the scene view transform.
        img.pixels.foreach_set(np.ascontiguousarray(np.clip(rgba, 0.0, 1.0), dtype=np.float32).ravel())
        img.filepath_raw = str(path)
        img.file_format = "PNG"
        img.save()
    finally:
        bpy.data.images.remove(img)


def _resize_bilinear(src, out_h, out_w):
    """Resize an (H, W, C) array with bilinear sampling in pure numpy."""
    in_h, in_w = src.shape[:2]
    if (in_h, in_w) == (out_h, out_w):
        return src.copy()
    ys = np.clip((np.arange(out_h, dtype=np.float64) + 0.5) * in_h / out_h - 0.5, 0, in_h - 1)
    xs = np.clip((np.arange(out_w, dtype=np.float64) + 0.5) * in_w / out_w - 0.5, 0, in_w - 1)
    y0 = np.floor(ys).astype(np.intp)
    x0 = np.floor(xs).astype(np.intp)
    y1 = np.minimum(y0 + 1, in_h - 1)
    x1 = np.minimum(x0 + 1, in_w - 1)
    wy = (ys - y0).astype(np.float32)[:, None, None]
    wx = (xs - x0).astype(np.float32)[None, :, None]
    work = src
    if src.shape[2] == 4:
        # Interpolate premultiplied color so transparent pixels do not bleed dark fringes.
        work = src.copy()
        work[..., :3] *= work[..., 3:4]
    top = work[y0][:, x0] * (1.0 - wx) + work[y0][:, x1] * wx
    bottom = work[y1][:, x0] * (1.0 - wx) + work[y1][:, x1] * wx
    out = (top * (1.0 - wy) + bottom * wy).astype(np.float32)
    if src.shape[2] == 4:
        alpha = out[..., 3:4]
        out[..., :3] = np.where(alpha > 1e-6, out[..., :3] / np.maximum(alpha, 1e-6), 0.0)
    return out


def _fit_size(src_h, src_w, box_h, box_w):
    scale = min(box_h / src_h, box_w / src_w)
    return max(1, min(box_h, int(round(src_h * scale)))), max(1, min(box_w, int(round(src_w * scale))))


def _flatten(rgba, background):
    alpha = rgba[..., 3:4]
    rgb = rgba[..., :3] * alpha + background * (1.0 - alpha)
    return np.concatenate([rgb, np.ones_like(alpha)], axis=2)


def _fit_into(canvas, image, top, left, box_h, box_w, background=None):
    """Aspect-fit image into the canvas box and center it. Returns the placed rectangle."""
    fit_h, fit_w = _fit_size(image.shape[0], image.shape[1], box_h, box_w)
    fitted = _resize_bilinear(image, fit_h, fit_w)
    off_y = top + (box_h - fit_h) // 2
    off_x = left + (box_w - fit_w) // 2
    region = canvas[off_y:off_y + fit_h, off_x:off_x + fit_w]
    if background is None:
        region[...] = fitted
    else:
        alpha = fitted[..., 3:4]
        region[..., :3] = fitted[..., :3] * alpha + region[..., :3] * (1.0 - alpha)
        region[..., 3] = 1.0
    return off_y, off_x, fit_h, fit_w


def build_reference_comparisons(reference, out_dir, front_path, closeup_path):
    """Write compare_ref.png and overlay_front.png next to the turnaround renders."""
    ref = _load_rgba(reference)
    front = _load_rgba(front_path)
    closeup = _load_rgba(closeup_path)
    height, width = front.shape[:2]

    divider = max(2, int(round(width / 240)))
    sheet = np.empty((height, width * 3 + divider * 2, 4), dtype=np.float32)
    sheet[..., :3] = SHEET_BACKGROUND
    sheet[..., 3] = 1.0
    for index, panel in enumerate((ref, front, closeup)):
        left = index * (width + divider)
        _fit_into(sheet, panel, 0, left, height, width, background=SHEET_BACKGROUND)
        if index < 2:
            sheet[:, left + width:left + width + divider, :3] = SHEET_DIVIDER
    compare_path = out_dir / f"{COMPARE_NAME}.png"
    _save_rgba(compare_path, sheet)

    overlay = _flatten(front, SHEET_BACKGROUND)
    fit_h, fit_w = _fit_size(ref.shape[0], ref.shape[1], height, width)
    fitted = _resize_bilinear(ref, fit_h, fit_w)
    off_y = (height - fit_h) // 2
    off_x = (width - fit_w) // 2
    region = overlay[off_y:off_y + fit_h, off_x:off_x + fit_w]
    weight = OVERLAY_ALPHA * fitted[..., 3:4]
    region[..., :3] = region[..., :3] * (1.0 - weight) + fitted[..., :3] * weight
    overlay_path = out_dir / f"{OVERLAY_NAME}.png"
    _save_rgba(overlay_path, overlay)
    return compare_path, overlay_path


def _ownership_failed(report):
    own = report.get("ownership")
    return own is not None and not own.get("pass", False)


def render_turnarounds(report, render_dir, gray_override, size_spec, samples, collection_name, reference=None):
    if _ownership_failed(report):
        raise RuntimeError("Cannot render turnarounds: ownership validation failed.")
    bounds = report["bounds"]
    if bounds is None:
        raise ValueError("Cannot render turnarounds: no renderable geometry in collection.")

    asset_col = bpy.data.collections.get(collection_name)
    if asset_col is None:
        raise ValueError(f"Collection not found: {collection_name!r}")

    out_dir = Path(render_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = _parse_size(size_spec)

    window = bpy.context.window
    original_scene = window.scene if window is not None else bpy.context.scene
    original_samples = [(owner, attr, getattr(owner, attr)) for owner, attr in _sample_targets(original_scene)]
    hidden_lights = []

    review_scene = bpy.data.scenes.new("_AssetReview_Scene")
    temp_col = bpy.data.collections.new("_AssetReview_Temp")
    created_objs = []
    created_data = []
    gray_mat = None
    rendered = []
    neutral_world = None
    closeup_file = None

    try:
        review_scene.collection.children.link(asset_col)
        review_scene.collection.children.link(temp_col)
        review_scene.render.engine = original_scene.render.engine
        # Match the source frame so keyed transforms and shape keys render the validated state.
        review_scene.frame_set(original_scene.frame_current, subframe=original_scene.frame_subframe)

        # Neutral world so production HDRIs and colored worlds do not tint the clay review.
        neutral_world = bpy.data.worlds.new("_AssetReview_World")
        neutral_world.use_nodes = True
        background = next((n for n in neutral_world.node_tree.nodes if n.type == "BACKGROUND"), None)
        if background is not None:
            background.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1.0)
            background.inputs["Strength"].default_value = 0.6
        review_scene.world = neutral_world

        if window is not None:
            window.scene = review_scene
        view_layer = review_scene.view_layers[0]

        # Hide lights that belong to the asset so only the temporary review rig lights the turnaround.
        # Do not hide source geometry: collection instances still need their source meshes.
        for light in _asset_lights(asset_col):
            hidden_lights.append((light, light.hide_render))
            light.hide_render = True

        center = Vector(bounds["center"])
        size = Vector(bounds["size_m"])
        radius = max(size.length * 0.5, 0.25)

        cam_data = bpy.data.cameras.new("_AssetReview_Camera")
        cam_data.lens = 50.0
        cam_data.sensor_fit = "HORIZONTAL"
        cam_data.clip_start = max(0.005, radius * 0.005)
        cam_data.clip_end = max(100.0, radius * 20.0)
        cam_obj = bpy.data.objects.new("_AssetReview_Camera", cam_data)
        temp_col.objects.link(cam_obj)
        created_objs.append(cam_obj)
        created_data.append(cam_data)
        review_scene.camera = cam_obj

        # Neutral balanced 3-point studio lighting for honest form inspection
        lights = (
            ("Key", 42.0, 32.0, 1.0, (1.0, 0.99, 0.97), 2.8),
            ("Fill", -55.0, 18.0, 0.95, (0.94, 0.97, 1.0), 1.1),
            ("Rim", 155.0, 38.0, 1.1, (1.0, 1.0, 1.0), 1.6),
        )
        light_dist = radius * 3.5
        for label, az_deg, el_deg, scale_f, color, power_factor in lights:
            az = math.radians(az_deg)
            el = math.radians(el_deg)
            loc = center + Vector((
                math.sin(az) * math.cos(el),
                -math.cos(az) * math.cos(el),
                math.sin(el),
            )) * (light_dist * scale_f)
            ldata = bpy.data.lights.new(f"_AssetReview_{label}", type="AREA")
            ldata.color = color
            ldata.size = max(radius * 1.4, 0.5)
            ldata.energy = max(25.0, power_factor * (light_dist ** 2) * 8.0)
            lobj = bpy.data.objects.new(f"_AssetReview_{label}", ldata)
            lobj.location = loc
            _point_at(lobj, center)
            temp_col.objects.link(lobj)
            created_objs.append(lobj)
            created_data.append(ldata)

        if gray_override:
            gray_mat = make_gray_material()
            view_layer.material_override = gray_mat

        review_scene.render.resolution_x = width
        review_scene.render.resolution_y = height
        review_scene.render.resolution_percentage = 100
        review_scene.render.image_settings.file_format = "PNG"
        _set_samples(review_scene, samples)

        # Fit both axes from the output aspect ratio. sensor_fit HORIZONTAL keeps
        # angle_x on the width, but angle_y follows the camera sensor (often 3:2),
        # not the render resolution, so derive the vertical half-angle from --size.
        half_h = cam_data.angle_x * 0.5
        aspect_w = width * review_scene.render.pixel_aspect_x
        aspect_h = height * review_scene.render.pixel_aspect_y
        half_v = math.atan(math.tan(half_h) * (aspect_h / max(aspect_w, 1e-8)))
        half_fov = min(half_h, half_v)
        fit_dist = max(radius / max(math.sin(half_fov), 0.15) * 1.25, 0.6)

        views = [(view_name, az_deg, el_deg, center, fit_dist) for view_name, az_deg, el_deg in RENDER_VIEWS]
        if reference is not None:
            # Front close-up of the upper part of the asset (face, head, upper body or focal area).
            upper_h = max(float(size.z) * CLOSEUP_FRACTION, 1e-4)
            close_center = Vector((center.x, center.y, bounds["max"][2] - upper_h * 0.5))
            # Frame the upper band by its height (plus the front-to-back depth) so wide or
            # elongated assets still get a real close-up; the sides may crop horizontally.
            close_half = max(upper_h, float(size.y)) * 0.5
            close_fit = max(close_half / max(math.tan(half_v), 0.05) * 1.25, 0.3)
            views.append((CLOSEUP_NAME, FRONT_VIEW[1], FRONT_VIEW[2], close_center, close_fit))

        for view_name, az_deg, el_deg, view_center, view_fit in views:
            az = math.radians(az_deg)
            el = math.radians(el_deg)
            # 0 deg sits on -Y looking toward +Y (standard Blender front view).
            cam_obj.location = view_center + Vector((
                math.sin(az) * math.cos(el),
                -math.cos(az) * math.cos(el),
                math.sin(el),
            )) * view_fit
            _point_at(cam_obj, view_center)
            out_file = out_dir / f"{view_name}.png"
            review_scene.render.filepath = str(out_file)
            bpy.ops.render.render(write_still=True, scene=review_scene.name)
            if view_name == CLOSEUP_NAME:
                closeup_file = out_file
            else:
                rendered.append(str(out_file))
    finally:
        for light, was_hidden in hidden_lights:
            light.hide_render = was_hidden
        for owner, attr, value in original_samples:
            setattr(owner, attr, value)
        if window is not None and window.scene != original_scene:
            window.scene = original_scene
        for obj in created_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for datablock in created_data:
            if isinstance(datablock, bpy.types.Camera):
                bpy.data.cameras.remove(datablock, do_unlink=True)
            elif isinstance(datablock, bpy.types.Light):
                bpy.data.lights.remove(datablock, do_unlink=True)
        if gray_mat is not None:
            bpy.data.materials.remove(gray_mat, do_unlink=True)
        if temp_col.name in bpy.data.collections:
            bpy.data.collections.remove(temp_col)
        if review_scene.name in bpy.data.scenes:
            bpy.data.scenes.remove(review_scene)
        if neutral_world is not None and neutral_world.users == 0:
            bpy.data.worlds.remove(neutral_world)

    if reference is None:
        return rendered

    front_file = out_dir / "front.png"
    compare_path, overlay_path = build_reference_comparisons(reference, out_dir, front_file, closeup_file)
    return rendered, {
        "reference": str(reference),
        "closeup_front": str(closeup_file),
        "compare_ref": str(compare_path),
        "overlay_front": str(overlay_path),
    }


def main():
    args = parse_args()
    _guard_report_path(args.report)
    reference = _check_reference(args)
    _check_output_collisions(args, reference)
    report = validate_collection(args.collection, registry=args.registry, asset_id=args.asset_id)
    ownership_failed = _ownership_failed(report)
    if ownership_failed and args.render_dir:
        report["renders"] = []
    elif args.render_dir:
        result = render_turnarounds(
            report, args.render_dir, args.gray_override, args.size, args.samples, args.collection, reference
        )
        if reference is None:
            report["renders"] = result
        else:
            report["renders"], comparison = result
            report.update(comparison)
        report["gray_override"] = bool(args.gray_override)
    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        _guard_report_path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if ownership_failed:
        raise SystemExit(2)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"asset_review error: {exc}")
