"""Audit a Blender set .blend file for library link integrity, collections, stray lights/cameras and bounds.

Read-only: never modifies or saves over the .blend file.

Example (background Blender):
  blender --background set_kitchen_v001.blend --python set_check.py -- \
    --report renders/set_kitchen_v001_check.json
"""
from pathlib import Path
import argparse
import json
import math
import os
import sys

import bpy
from mathutils import Vector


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
for _gn_cand in (
    Path(__file__).resolve().parents[2] / "geometry-nodes" / "scripts",
    _TOOLS_DIR.parent / "skills" / "geometry-nodes" / "scripts",
):
    if _gn_cand.is_dir():
        if str(_gn_cand) not in sys.path:
            sys.path.insert(0, str(_gn_cand))
        break
import geometry_nodes_check  # noqa: E402

ASSET_NAME_HINTS = ("asset", "prop", "char", "character", "hero", "mascot", "studio", "lookdev")
RENDERABLE_TYPES = {"MESH", "CURVE", "SURFACE", "FONT", "CURVES"}


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", help="Optional JSON output path for audit results")
    parser.add_argument("--registry", help="Optional path to production-registry.json (auto-discovered if omitted)")
    parser.add_argument("--scene-role", choices=("set", "stage"), default="set")
    return parser.parse_args(argv)



def _guard_report_path(report):
    if not report or not bpy.data.filepath:
        return
    report_path = Path(report).expanduser().resolve()
    blend_path = Path(bpy.data.filepath).expanduser().resolve()
    if os.path.normcase(str(report_path)) == os.path.normcase(str(blend_path)):
        raise ValueError("--report must not target the open .blend file")


def audit_libraries():
    libraries = []
    missing = []
    absolute = []
    for lib in sorted(bpy.data.libraries, key=lambda item: item.name):
        raw_path = lib.filepath
        is_relative = raw_path.startswith("//")
        resolved = Path(bpy.path.abspath(raw_path)).resolve() if raw_path else None
        is_file = bool(resolved and resolved.is_file())
        blender_missing = bool(getattr(lib, "is_missing", False))
        exists = is_file and not blender_missing
        entry = {
            "name": lib.name,
            "filepath": raw_path,
            "is_relative": is_relative,
            "resolved": str(resolved) if resolved else "",
            "exists": exists,
            "is_missing": blender_missing or not is_file,
        }
        libraries.append(entry)
        if not exists:
            missing.append(lib.name)
        if raw_path and not is_relative:
            absolute.append(lib.name)
    return libraries, missing, absolute


def _is_asset_like_collection(col):
    if col.library is not None or getattr(col, "override_library", None) is not None:
        return True
    low = col.name.lower()
    return any(hint in low for hint in ASSET_NAME_HINTS)


def _asset_collections():
    """Asset-like collections plus every descendant, inheriting the parent classification."""
    marked = set()

    def mark(col):
        if col in marked:
            return
        marked.add(col)
        for child in col.children:
            mark(child)

    for col in bpy.data.collections:
        if _is_asset_like_collection(col):
            mark(col)
    return marked


def _is_approved_practical(obj):
    if obj.type != "LIGHT":
        return False
    if obj.name.lower().startswith("practical_"):
        return True
    value = obj.get("practical_light", False)
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return bool(value)


def audit_collections_and_strays():
    collections = []
    stray_lights = []
    stray_cameras = []
    seen_strays = set()
    asset_cols = _asset_collections()

    for col in sorted(bpy.data.collections, key=lambda item: item.name):
        direct_objects = list(col.objects)
        entry = {
            "name": col.name,
            "object_count": len(direct_objects),
            "child_collections": len(col.children),
            "linked_from": col.library.name if col.library else None,
            "is_override": getattr(col, "override_library", None) is not None,
        }
        collections.append(entry)

        if col not in asset_cols:
            continue
        for obj in direct_objects:
            key = (col.name, obj.name)
            if key in seen_strays:
                continue
            if obj.type == "LIGHT":
                if _is_approved_practical(obj):
                    continue
                seen_strays.add(key)
                stray_lights.append({
                    "collection": col.name,
                    "object": obj.name,
                    "linked_from": obj.library.name if obj.library else None,
                })
            elif obj.type == "CAMERA":
                seen_strays.add(key)
                stray_cameras.append({
                    "collection": col.name,
                    "object": obj.name,
                    "linked_from": obj.library.name if obj.library else None,
                })

    # Also catch directly linked/overridden light or camera objects even outside asset-named collections
    for obj in sorted(bpy.data.objects, key=lambda item: item.name):
        if obj.type not in {"LIGHT", "CAMERA"}:
            continue
        if obj.library is None and getattr(obj, "override_library", None) is None:
            continue
        if obj.type == "LIGHT" and _is_approved_practical(obj):
            continue
        key = ("<linked>", obj.name)
        if key in seen_strays:
            continue
        if any(item["object"] == obj.name for item in (stray_lights if obj.type == "LIGHT" else stray_cameras)):
            continue
        seen_strays.add(key)
        bucket = stray_lights if obj.type == "LIGHT" else stray_cameras
        bucket.append({
            "collection": obj.users_collection[0].name if obj.users_collection else "<scene>",
            "object": obj.name,
            "linked_from": obj.library.name if obj.library else None,
        })

    return collections, stray_lights, stray_cameras


def scene_bounds():
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mins = [math.inf, math.inf, math.inf]
    maxs = [-math.inf, -math.inf, -math.inf]
    mesh_count = 0

    for inst in depsgraph.object_instances:
        obj = inst.object
        if obj.type not in RENDERABLE_TYPES or obj.hide_render:
            continue
        if inst.is_instance and inst.parent is not None and inst.parent.hide_render:
            continue
        corners = getattr(obj, "bound_box", None)
        if not corners:
            continue
        mesh_count += 1
        for corner in corners:
            pt = inst.matrix_world @ Vector(corner)
            for axis in range(3):
                mins[axis] = min(mins[axis], pt[axis])
                maxs[axis] = max(maxs[axis], pt[axis])

    if mesh_count == 0:
        return None
    return {
        "mesh_objects": mesh_count,
        "min": [round(v, 4) for v in mins],
        "max": [round(v, 4) for v in maxs],
        "size_m": [round(maxs[i] - mins[i], 4) for i in range(3)],
    }


def main():
    args = parse_args()
    _guard_report_path(args.report)
    libraries, missing, absolute = audit_libraries()
    collections, stray_lights, stray_cameras = audit_collections_and_strays()
    bounds = scene_bounds()
    own = ownership.validate_open_scene(registry_path=args.registry, scene_role=args.scene_role)
    gn = geometry_nodes_check.audit_geometry_nodes(registry_path=args.registry, scene_role=args.scene_role)

    warnings = []
    if not own["pass"]:
        warnings.append(str(own["failure_count"]) + " asset ownership violation(s) detected (see ownership.failures).")
    if not gn["ok"]:
        warnings.append(str(gn["failure_count"]) + " Geometry Nodes violation(s) detected (see geometry_nodes.failures).")
    if missing:
        warnings.append(f"{len(missing)} missing linked library file(s): {', '.join(missing)}")
    if absolute:
        warnings.append(f"{len(absolute)} absolute (non-relative) library path(s): {', '.join(absolute)}")
    if stray_lights:
        warnings.append(f"{len(stray_lights)} light(s) found inside asset/linked collections.")
    if stray_cameras:
        warnings.append(f"{len(stray_cameras)} camera(s) found inside asset/linked collections.")

    report = {
        "file": bpy.data.filepath or "<unsaved>",
        "library_count": len(libraries),
        "missing_links": missing,
        "absolute_links": absolute,
        "libraries": libraries,
        "collection_count": len(collections),
        "collections": collections,
        "stray_lights": stray_lights,
        "stray_cameras": stray_cameras,
        "scene_bounds": bounds,
        "ownership": own,
        "geometry_nodes": gn,
        "warnings": warnings,
        "ok": len(warnings) == 0 and own["pass"] and gn["ok"],
    }

    if args.report:
        report_path = Path(args.report).expanduser().resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"set_check error: {exc}")
