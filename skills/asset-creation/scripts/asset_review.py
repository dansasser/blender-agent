"""Validate a Blender asset collection and optionally render neutral gray 4-angle stills.

Never modifies or saves over the input .blend file.

Example (background Blender):
  blender --background hero_v001.blend --python asset_review.py -- \
    --collection Hero --render-dir renders/hero_v001_gray --gray-override \
    --report renders/hero_v001_gray/report.json
"""
from pathlib import Path
import argparse
import json
import math
import sys

import bpy
from mathutils import Vector

SCALE_TOL = 1e-4
ORIGIN_Z_TOL = 0.01
RENDER_VIEWS = (
    ("front", 0.0, 6.0),
    ("side", 90.0, 6.0),
    ("three_quarter", 35.0, 12.0),
    ("back", 180.0, 8.0),
)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", required=True, help="Asset root collection name")
    parser.add_argument("--render-dir", help="Optional output folder for 4-angle stills")
    parser.add_argument("--gray-override", action="store_true",
                        help="Apply non-destructive neutral gray clay review shader for renders")
    parser.add_argument("--report", help="Optional JSON output path for validation metrics")
    parser.add_argument("--size", default="960x960", help="Render size WIDTHxHEIGHT (default: 960x960)")
    parser.add_argument("--samples", type=int, default=32, help="Render samples where supported")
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


def world_bounds(objects, depsgraph):
    mins = [math.inf, math.inf, math.inf]
    maxs = [-math.inf, -math.inf, -math.inf]
    found = False
    for obj in objects:
        if obj.type not in {"MESH", "CURVE", "SURFACE", "FONT"}:
            continue
        if obj.hide_render:
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        for corner in eval_obj.bound_box:
            world_pt = eval_obj.matrix_world @ Vector(corner)
            found = True
            for axis in range(3):
                mins[axis] = min(mins[axis], world_pt[axis])
                maxs[axis] = max(maxs[axis], world_pt[axis])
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


def validate_collection(name):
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
    warnings = []
    if not objects:
        warnings.append("Collection is empty.")
    if unapplied_scale:
        warnings.append(f"{len(unapplied_scale)} object(s) have unapplied scale.")
    if stray_lights:
        warnings.append(f"{len(stray_lights)} stray light(s) inside asset collection.")
    if stray_cameras:
        warnings.append(f"{len(stray_cameras)} stray camera(s) inside asset collection.")
    if bounds is not None and abs(bounds["min"][2]) > ORIGIN_Z_TOL:
        warnings.append(
            f"Lowest bound Z is {bounds['min'][2]} m (expected near 0.0 m if grounded at origin)."
        )

    return {
        "file": bpy.data.filepath or "<unsaved>",
        "collection": name,
        "object_count": len(objects),
        "types": dict(sorted(type_counts.items())),
        "bounds": bounds,
        "unapplied_scale": unapplied_scale,
        "stray_lights": stray_lights,
        "stray_cameras": stray_cameras,
        "front_convention": "-Y forward, +Z up",
        "warnings": warnings,
        "ok": len(warnings) == 0,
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


def _set_samples(scene, samples):
    engine = scene.render.engine
    if engine == "CYCLES" and hasattr(scene, "cycles"):
        scene.cycles.samples = samples
    elif hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = samples


def render_turnarounds(report, render_dir, gray_override, size_spec, samples):
    bounds = report["bounds"]
    if bounds is None:
        raise ValueError("Cannot render turnarounds: no renderable geometry in collection.")

    out_dir = Path(render_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = _parse_size(size_spec)

    scene = bpy.context.scene
    view_layer = bpy.context.view_layer

    prev_camera = scene.camera
    prev_override = view_layer.material_override
    prev_res = (scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage)
    prev_path = scene.render.filepath
    prev_fmt = scene.render.image_settings.file_format

    temp_col = bpy.data.collections.new("_AssetReview_Temp")
    scene.collection.children.link(temp_col)
    created_objs = []
    created_data = []
    gray_mat = None
    rendered = []

    try:
        center = Vector(bounds["center"])
        size = Vector(bounds["size_m"])
        radius = max(size.length * 0.5, 0.25)

        cam_data = bpy.data.cameras.new("_AssetReview_Camera")
        cam_data.lens = 50.0
        cam_data.clip_start = max(0.005, radius * 0.005)
        cam_data.clip_end = max(100.0, radius * 20.0)
        cam_obj = bpy.data.objects.new("_AssetReview_Camera", cam_data)
        temp_col.objects.link(cam_obj)
        created_objs.append(cam_obj)
        created_data.append(cam_data)
        scene.camera = cam_obj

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

        scene.render.resolution_x = width
        scene.render.resolution_y = height
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        _set_samples(scene, samples)

        half_fov = cam_data.angle * 0.5
        fit_dist = max(radius / max(math.sin(half_fov), 0.15) * 1.25, 0.6)

        for view_name, az_deg, el_deg in RENDER_VIEWS:
            az = math.radians(az_deg)
            el = math.radians(el_deg)
            # 0 deg sits on -Y looking toward +Y (standard Blender front view).
            cam_obj.location = center + Vector((
                math.sin(az) * math.cos(el),
                -math.cos(az) * math.cos(el),
                math.sin(el),
            )) * fit_dist
            _point_at(cam_obj, center)
            out_file = out_dir / f"{view_name}.png"
            scene.render.filepath = str(out_file)
            bpy.ops.render.render(write_still=True)
            rendered.append(str(out_file))
    finally:
        view_layer.material_override = prev_override
        scene.camera = prev_camera
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = prev_res
        scene.render.filepath = prev_path
        scene.render.image_settings.file_format = prev_fmt
        for obj in created_objs:
            bpy.data.objects.remove(obj, do_unlink=True)
        for datablock in created_data:
            if isinstance(datablock, bpy.types.Camera):
                bpy.data.cameras.remove(datablock, do_unlink=True)
            elif isinstance(datablock, bpy.types.Light):
                bpy.data.lights.remove(datablock, do_unlink=True)
        if gray_mat is not None:
            bpy.data.materials.remove(gray_mat, do_unlink=True)
        bpy.data.collections.remove(temp_col)

    return rendered


def main():
    args = parse_args()
    report = validate_collection(args.collection)
    if args.render_dir:
        report["renders"] = render_turnarounds(
            report, args.render_dir, args.gray_override, args.size, args.samples
        )
        report["gray_override"] = bool(args.gray_override)
    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"asset_review error: {exc}")
