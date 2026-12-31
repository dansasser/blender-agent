"""Link an approved production asset master into a set or stage scene with minimal Library Overrides.

Example:
  blender -b scenes/take_01.blend --python skills/stage-setup/scripts/place_asset.py -- \
    --registry production-registry.json --asset synth_actor --override --location 0 0 0 --verify-reload
"""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import subprocess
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

TOOLS_DIR = _find_tools_dir(Path(__file__).resolve().parent)
REPO_ROOT = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import ownership  # noqa: E402

_MATERIAL_SCENE_KEY = "blenderbot_linked_materials"
_SOURCE_COLLECTION_SCENE_KEY = "blenderbot_gn_sources"


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", help="Path to production-registry.json (auto-discovered if omitted)")
    parser.add_argument("--asset", required=True, help="Registered asset_id in production-registry.json")
    parser.add_argument("--override", action="store_true", help="Create minimal Library Overrides for animation/posing")
    parser.add_argument("--source-only", action="store_true", help="Link collection into the file for Geometry Nodes without spawning a visible scene copy")
    parser.add_argument("--instance-name", help="Optional name for a linked collection instance empty (non-override)")
    parser.add_argument("--location", nargs=3, type=float, metavar=("X", "Y", "Z"), help="Optional placement location")
    parser.add_argument("--rotation", nargs=3, type=float, metavar=("RX", "RY", "RZ"), help="Optional Euler XYZ rotation in degrees")
    parser.add_argument("--target-object", help="Local object to receive a linked material master (materials category only)")
    parser.add_argument("--material-slot", type=int, help="Zero-based material slot on --target-object to replace (default: append a slot)")
    parser.add_argument("--scene-role", choices=("stage", "set"), default="stage")
    parser.add_argument("--verify-reload", action="store_true", help="Reopen saved scene in a fresh Blender process to verify ownership")
    return parser.parse_args(argv)


def _has_collection(children, collection) -> bool:
    """Match a collection by datablock identity, including its library source."""
    return any(child == collection for child in children)


def _has_collection_or_override(children, collection) -> bool:
    for child in children:
        if child == collection:
            return True
        ov = getattr(child, "override_library", None)
        if ov is not None and ov.reference == collection:
            return True
    return False


def _apply_transform(obj, location, rotation_deg) -> None:
    if location is not None:
        obj.location = tuple(location)
    if rotation_deg is not None:
        obj.rotation_euler = tuple(math.radians(a) for a in rotation_deg)


def _offset_roots(roots, location, rotation_deg) -> None:
    """Move every hierarchy root by the same placement delta so part spacing stays intact."""
    from mathutils import Euler, Vector
    delta = Vector(location) if location is not None else Vector((0.0, 0.0, 0.0))
    rot = Euler(tuple(math.radians(a) for a in rotation_deg), "XYZ") if rotation_deg is not None else None
    for root in roots:
        if rot is not None:
            root.location = rot.to_matrix() @ Vector(root.location)
            root.rotation_euler.rotate(rot)
        if location is not None:
            root.location = Vector(root.location) + delta


def place_asset(
    *,
    asset_id: str,
    registry_path: str | Path | None = None,
    override: bool = False,
    source_only: bool = False,
    instance_name: str | None = None,
    location: tuple[float, float, float] | None = None,
    rotation_deg: tuple[float, float, float] | None = None,
    scene_role: str = "stage",
    verify_reload: bool = False,
    target_object: str | None = None,
    material_slot: int | None = None,
) -> dict:
    if not bpy.data.filepath:
        raise RuntimeError("Save the target .blend file before calling place_asset.py so relative '//' links can be resolved.")

    scene_path = Path(bpy.data.filepath).resolve()
    # Hold the scene lock before reading or changing the scene so another placement
    # cannot save between this load and our save/verification.
    scene_guard = ownership.registry_lock(scene_path)
    scene_guard.__enter__()
    try:
        if bpy.data.is_dirty:
            raise RuntimeError(
                f"Cannot place an asset into {scene_path}: the open scene has unsaved changes. "
                "Save or discard those changes in Blender before placing assets. "
                "Nothing was reloaded or saved."
            )
        before_bytes = None
        if scene_path.exists():
            # Another process may have saved this scene while this one waited for the lock.
            result = bpy.ops.wm.open_mainfile(filepath=str(scene_path))
            if result != {"FINISHED"} or not bpy.data.filepath or Path(bpy.data.filepath).resolve() != scene_path:
                raise RuntimeError(f"Could not reload the latest saved scene: {scene_path}")
            scene_path = Path(bpy.data.filepath).resolve()
            before_bytes = scene_path.read_bytes()
        return _place_asset_body(
            scene_path=scene_path,
            before_bytes=before_bytes,
            registry_path=registry_path,
            asset_id=asset_id,
            override=override,
            source_only=source_only,
            instance_name=instance_name,
            location=location,
            rotation_deg=rotation_deg,
            scene_role=scene_role,
            verify_reload=verify_reload,
            target_object=target_object,
            material_slot=material_slot,
        )
    finally:
        scene_guard.__exit__(None, None, None)


def _place_asset_body(
    *,
    scene_path,
    before_bytes,
    registry_path,
    asset_id,
    override,
    source_only,
    instance_name,
    location,
    rotation_deg,
    scene_role,
    verify_reload,
    target_object,
    material_slot,
):
    reg_file = Path(registry_path).expanduser().resolve() if registry_path else ownership.find_registry(scene_path)
    if not reg_file or not reg_file.is_file():
        raise FileNotFoundError("Could not find production-registry.json")
    reg_file, reg = ownership.load_registry(reg_file)
    project_root = reg_file.parent

    asset_info = reg.get("assets", {}).get(asset_id)
    if not asset_info:
        raise KeyError(f"Asset '{asset_id}' is not registered in {reg_file}")

    active_rel = asset_info["active_library_path"]
    active_abs = (project_root / active_rel).resolve()
    if not active_abs.is_file():
        raise FileNotFoundError(f"Approved active master missing: {active_abs}")

    expected_sha = asset_info.get("sha256", "")
    actual_sha = ownership.file_sha256(active_abs)
    if expected_sha and actual_sha != expected_sha:
        raise RuntimeError(
            f"SHA-256 mismatch on '{active_rel}' (expected {expected_sha[:12]}, got {actual_sha[:12]}). "
            "Promote or roll back cleanly before placing."
        )

    col_name = asset_info["collection_name"]
    rel_lib = bpy.path.relpath(str(active_abs))
    if not rel_lib.startswith("//"):
        raise RuntimeError(f"Could not compute relative '//' path from {scene_path} to {active_abs}: got {rel_lib}")

    is_material = asset_info.get("category") == "materials"
    if is_material:
        if override or source_only or instance_name or location is not None or rotation_deg is not None:
            raise ValueError("--override, --source-only, --instance-name, --location, and --rotation do not apply to material masters.")
        target = None
        if target_object is not None:
            target = bpy.context.scene.objects.get(target_object) if bpy.context.scene else None
            if target is None:
                raise ValueError(f"Target object '{target_object}' not found in the current scene.")
            if target.library is not None or target.override_library is not None:
                raise ValueError(f"Target object '{target_object}' is linked or overridden. Assign the material in its asset master instead.")
            if not hasattr(target.data, "materials"):
                raise ValueError(f"Target object '{target_object}' cannot receive materials.")
            if material_slot is not None:
                if material_slot < 0 or material_slot >= len(target.material_slots):
                    raise ValueError(f"Material slot {material_slot} does not exist on '{target_object}' ({len(target.material_slots)} slots).")
            elif target.data.library is not None or target.data.override_library is not None:
                raise ValueError(f"Target object '{target_object}' uses linked data. Specify an existing --material-slot.")
        elif material_slot is not None:
            raise ValueError("--material-slot requires --target-object.")

        with bpy.data.libraries.load(rel_lib, link=True, relative=True) as (data_from, data_to):
            if col_name not in data_from.materials:
                raise ValueError(f"Material '{col_name}' not found in {active_rel}; found {list(data_from.materials)}")
            data_to.materials = [col_name]
        linked_mat = data_to.materials[0]
        if linked_mat is None:
            raise ValueError(f"Could not link material '{col_name}' from {active_rel}.")

        # Keep an unassigned linked material alive when the scene is saved and reopened.
        scene = bpy.context.scene
        retained = scene.get(_MATERIAL_SCENE_KEY)
        if retained is None:
            scene[_MATERIAL_SCENE_KEY] = {}
            retained = scene[_MATERIAL_SCENE_KEY]
        retained[asset_id] = linked_mat

        if target is not None:
            if material_slot is None:
                target.data.materials.append(linked_mat)
            else:
                slot = target.material_slots[material_slot]
                if slot.link == "DATA" and (target.data.library is not None or target.data.override_library is not None):
                    slot.link = "OBJECT"
                slot.material = linked_mat
        placed_names = [linked_mat.name]
    else:
        if target_object is not None or material_slot is not None:
            raise ValueError("--target-object and --material-slot apply only to material masters.")
        if source_only and (override or instance_name or location is not None or rotation_deg is not None):
            raise ValueError("--source-only cannot be combined with --override, --instance-name, --location, or --rotation.")
        with bpy.data.libraries.load(rel_lib, link=True, relative=True) as (data_from, data_to):
            if col_name not in data_from.collections:
                raise ValueError(f"Collection '{col_name}' not found in {active_rel}; found {list(data_from.collections)}")
            data_to.collections = [col_name]

        linked_col = data_to.collections[0]
        placed_names = []

        if source_only:
            scene = bpy.context.scene
            retained = scene.get(_SOURCE_COLLECTION_SCENE_KEY)
            if retained is None:
                scene[_SOURCE_COLLECTION_SCENE_KEY] = {}
                retained = scene[_SOURCE_COLLECTION_SCENE_KEY]
            retained[asset_id] = linked_col
            placed_names.append(linked_col.name)
        elif override:
            # Link temporarily to scene root if needed, then build minimal Library Override hierarchy
            if not _has_collection(bpy.context.scene.collection.children, linked_col):
                bpy.context.scene.collection.children.link(linked_col)
            ov_col = linked_col.override_hierarchy_create(
                bpy.context.scene,
                bpy.context.view_layer,
                do_fully_editable=False,
            )
            # Ensure the raw linked collection is not double-linked alongside the overridden hierarchy
            if _has_collection(bpy.context.scene.collection.children, linked_col) and linked_col != ov_col:
                bpy.context.scene.collection.children.unlink(linked_col)
            members = set(ov_col.all_objects)
            roots = [o for o in ov_col.all_objects if o.parent is None or o.parent not in members]
            _offset_roots(roots, location, rotation_deg)
            placed_names.extend(root.name for root in roots)
        elif instance_name or location is not None or rotation_deg is not None:
            inst = bpy.data.objects.new(instance_name or f"{col_name}_Instance", None)
            inst.instance_type = "COLLECTION"
            inst.instance_collection = linked_col
            bpy.context.scene.collection.objects.link(inst)
            _apply_transform(inst, location, rotation_deg)
            placed_names.append(inst.name)
        else:
            if not _has_collection_or_override(bpy.context.scene.collection.children, linked_col):
                bpy.context.scene.collection.children.link(linked_col)
            placed_names.append(linked_col.name)

    if before_bytes is None:
        raise FileNotFoundError(f"Target scene does not exist: {scene_path}")
    original_bytes = before_bytes
    report = ownership.validate_open_scene(registry_path=reg_file, scene_role=scene_role)
    if not report["pass"]:
        raise RuntimeError("Placement failed ownership validation:\n" + json.dumps(report["failures"], indent=2))
    # Detect writes from tools that do not take the placement lock.
    if not scene_path.is_file() or scene_path.read_bytes() != original_bytes:
        raise RuntimeError(
            f"Scene {scene_path} changed on disk during placement. Reopen it and retry; nothing was saved."
        )
    saved = bpy.ops.wm.save_as_mainfile(filepath=str(scene_path))
    if saved != {"FINISHED"}:
        # The save itself may have replaced part of the file.
        if not scene_path.is_file() or scene_path.read_bytes() != original_bytes:
            scene_path.write_bytes(original_bytes)
        raise RuntimeError(f"Could not save placement to {scene_path}")

    # Register scene dependency in production-registry.json
    scene_rel = ownership._rel_posix(scene_path, project_root)
    registry_guard = ownership.registry_lock(reg_file)
    registry_guard.__enter__()
    reg_file, reg = ownership.load_registry(reg_file)
    scenes = reg.setdefault("scenes", {})
    had_prev = scene_rel in scenes
    prev_scene_entry = copy.deepcopy(reg.get("scenes", {}).get(scene_rel))
    s_entry = scenes.setdefault(scene_rel, {"role": scene_role, "linked_assets": []})
    s_entry["role"] = scene_role
    s_entry["sha256"] = ownership.file_sha256(scene_path)
    linked = set(s_entry.get("linked_assets", []))
    linked.add(asset_id)
    linked.update(report.get("asset_revisions", {}).keys())
    s_entry["linked_assets"] = sorted(linked)
    if is_material:
        s_entry.setdefault("linked_materials", {})[asset_id] = {
            "material": col_name,
            "library_path": active_rel,
        }
    ownership.save_registry(reg_file, reg)
    placed_scene_entry = copy.deepcopy(s_entry)
    registry_guard.__exit__(None, None, None)
    placed_bytes = scene_path.read_bytes()

    reload_ok = None
    if verify_reload:
        cmd = [
            bpy.app.binary_path,
            "-b",
            "--factory-startup",
            str(scene_path),
            "--python",
            str(TOOLS_DIR / "ownership.py"),
            "--",
            "--registry",
            str(reg_file),
            "--scene-role",
            scene_role,
            "--require-pass",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        reload_ok = proc.returncode == 0
        if not reload_ok:
            with ownership.registry_lock(reg_file):
                _, latest = ownership.load_registry(reg_file)
                latest_scenes = latest.setdefault("scenes", {})
                current_bytes = scene_path.read_bytes()
                # Only undo this placement. A later save of the same scene must stay.
                if current_bytes == placed_bytes:
                    scene_path.write_bytes(original_bytes)
                    current_entry = latest_scenes.get(scene_rel)
                    if current_entry == placed_scene_entry:
                        if had_prev:
                            latest_scenes[scene_rel] = prev_scene_entry
                        else:
                            latest_scenes.pop(scene_rel, None)
                        ownership.save_registry(reg_file, latest)
            raise RuntimeError(
                f"Fresh reload ownership verification failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )

    return {
        "ok": True,
        "asset_id": asset_id,
        **({"material": col_name} if is_material else {"collection": col_name}),
        "library_path": rel_lib,
        "override": override,
        "source_only": source_only,
        "placed": placed_names,
        "reload_verified": reload_ok,
        "ownership_pass": report["pass"],
    }


def main() -> int:
    args = parse_args()
    result = place_asset(
        asset_id=args.asset,
        registry_path=args.registry,
        override=args.override,
        source_only=args.source_only,
        instance_name=args.instance_name,
        location=tuple(args.location) if args.location else None,
        rotation_deg=tuple(args.rotation) if args.rotation else None,
        scene_role=args.scene_role,
        verify_reload=args.verify_reload,
        target_object=args.target_object,
        material_slot=args.material_slot,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
