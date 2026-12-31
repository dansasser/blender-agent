"""Promote, verify compatibility, and roll back approved BlenderBot asset masters.

Stores immutable releases under assets/<category>/<id>/releases/<id>-v00X.blend
and atomically updates the canonical active master assets/<category>/<id>/<id>_approved.blend
(cross-platform, zero symlinks).

Subcommands:
  register      Register a new asset master (initial v001 release + active copy)
  check-compat  Compare a candidate master against the active approved master
  promote       Promote a compatible candidate to a new release + active master
  rollback      Atomically restore the active master from an immutable prior release
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import functools
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any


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


_INSPECT_HELPER = r"""
import bpy, json, os, sys
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:]
col_name = args[0]
reg_path = args[1]
asset_id = args[2]
tools_dir = args[3]
out_path = args[4]

# A private snapshot lives outside the candidate's directory. Resolve its direct
# library links from the original candidate directory before inspecting it.
if len(args) > 5:
    original_dir = Path(args[5]).resolve()
    snapshot_dir = Path(bpy.data.filepath).resolve().parent
    if original_dir != snapshot_dir:
        links = [(lib, lib.filepath or "") for lib in bpy.data.libraries if getattr(lib, "parent", None) is None]
        for lib, raw in links:
            if not raw.startswith("//"):
                continue
            target = (original_dir / raw[2:]).resolve()
            lib.filepath = "//" + Path(os.path.relpath(target, snapshot_dir)).as_posix()
            if target.is_file():
                lib.reload()
        if links:
            # Reopen a separate inspection copy so nested libraries and their
            # overrides load together. Preserve the exact publication snapshot.
            inspection_copy = Path(out_path).parent / "inspection_snapshot.blend"
            bpy.ops.wm.save_as_mainfile(
                filepath=str(inspection_copy),
                relative_remap=True,
                compress=False,
                copy=True,
            )
            bpy.ops.wm.open_mainfile(filepath=str(inspection_copy))

if tools_dir not in sys.path:
    sys.path.insert(0, tools_dir)
import ownership

col = bpy.data.collections.get(col_name)
sig = {
    "collection_found": col is not None,
    "collection_name": col_name,
    "objects": [],
    "meshes": [],
    "armatures": {},
    "object_custom_properties": {},
    "shape_keys": {},
    "drivers": {},
    "object_drivers": {},
    "broken_drivers": [],
    "materials": [],
    "geometry_nodes_inputs": {},
}

if col is not None:
    objs = sorted(col.all_objects, key=lambda o: o.name)
    sig["objects"] = [o.name for o in objs]
    mats = set()
    for o in objs:
        if o.type == "MESH" and o.data is not None:
            me = o.data
            if me.name not in sig["meshes"]:
                sig["meshes"].append(me.name)
            sk = getattr(me, "shape_keys", None)
            if sk is not None:
                sig["shape_keys"][me.name] = [kb.name for kb in sk.key_blocks]
                ad = getattr(sk, "animation_data", None)
                if ad and ad.drivers:
                    dpaths = []
                    for fc in ad.drivers:
                        dpaths.append(f"{fc.data_path}[{fc.array_index}]")
                        if not fc.is_valid or not fc.driver.is_valid:
                            sig["broken_drivers"].append(f"{me.name}.{fc.data_path}[{fc.array_index}]: invalid driver")
                        else:
                            for v in fc.driver.variables:
                                for t in v.targets:
                                    if t.id is None:
                                        sig["broken_drivers"].append(f"{me.name}.{fc.data_path}: missing target id")
                    sig["drivers"][me.name] = sorted(dpaths)
            for slot in o.material_slots:
                if slot.material is not None:
                    mats.add(slot.material.name)
        elif o.type == "ARMATURE" and o.data is not None:
            bones = sorted(b.name for b in o.data.bones)
            cprops = sorted(k for k in o.keys() if k not in ("_RNA_UI", "_blenderbot_publication"))
            pose_bone_props = {}
            if o.pose is not None:
                for pb in o.pose.bones:
                    pb_props = sorted(k for k in pb.keys() if k != "_RNA_UI" and not k.startswith("_"))
                    if pb_props:
                        pose_bone_props[pb.name] = pb_props
            sig["armatures"][o.name] = {
                "bones": bones,
                "custom_properties": cprops,
                "pose_bone_props": pose_bone_props,
            }
        gn_mods = {}
        for md in o.modifiers:
            if md.type == "NODES" and md.node_group is not None:
                gn_inputs = []
                for item in md.node_group.interface.items_tree:
                    if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT" and item.socket_type != "NodeSocketGeometry":
                        gn_inputs.append({"name": item.name, "identifier": item.identifier, "socket_type": item.socket_type})
                gn_mods[md.name] = gn_inputs
        if gn_mods:
            sig["geometry_nodes_inputs"][o.name] = gn_mods
        if o.type != "ARMATURE":
            cprops = sorted(
                k for k in o.keys()
                if k not in ("_RNA_UI", "_blenderbot_publication") and not k.startswith("_")
            )
            if cprops:
                sig["object_custom_properties"][o.name] = cprops
        for label, block in ((o.name, o), (f"{o.name}.data", o.data)):
            if block is None:
                continue
            ad = getattr(block, "animation_data", None)
            if not ad or not ad.drivers:
                continue
            dpaths = []
            for fc in ad.drivers:
                dpaths.append(f"{fc.data_path}[{fc.array_index}]")
                if not fc.is_valid or not fc.driver.is_valid:
                    sig["broken_drivers"].append(f"{label}.{fc.data_path}[{fc.array_index}]: invalid driver")
                else:
                    for v in fc.driver.variables:
                        for t in v.targets:
                            if t.id is None:
                                sig["broken_drivers"].append(f"{label}.{fc.data_path}: missing target id")
            sig["object_drivers"][label] = sorted(dpaths)
    sig["meshes"] = sorted(sig["meshes"])
    sig["materials"] = sorted(mats)
else:
    # Material-only asset masters may have no collection and expose a named material datablock
    mat = bpy.data.materials.get(col_name)
    if mat is not None:
        sig["materials"] = [mat.name]

own_report = ownership.validate_open_scene(registry_path=reg_path, scene_role="asset", asset_id=asset_id)
result = {"signature": sig, "ownership": own_report, "named_material_found": bpy.data.materials.get(col_name) is not None}
Path(out_path).write_text(json.dumps(result, indent=2), encoding="utf-8")
"""


def _resolve_blender(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("BLENDER")
    if env:
        return env
    found = shutil.which("blender")
    if found:
        return found
    raise FileNotFoundError("Blender executable not found; pass --blender or set BLENDER")


def _inspect_master(
    blender_exe: str, blend_path: Path, col_name: str, registry_path: Path, asset_id: str,
    *, source_dir: Path | None = None,
) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="blender_promote_") as tmpdir:
        helper = Path(tmpdir) / "inspect_master.py"
        out_json = Path(tmpdir) / "result.json"
        helper.write_text(_INSPECT_HELPER, encoding="utf-8")
        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            str(blend_path.resolve()),
            "--python",
            str(helper),
            "--",
            col_name,
            str(registry_path.resolve()),
            asset_id,
            str(TOOLS_DIR.resolve()),
            str(out_json),
        ]
        if source_dir is not None:
            cmd.append(str(source_dir.resolve()))
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not out_json.is_file():
            raise RuntimeError(f"Blender master inspection failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
        return json.loads(out_json.read_text(encoding="utf-8"))


def _current_signature(blender_exe: str, reg_file: Path, asset_info: dict[str, Any], asset_id: str) -> dict[str, Any]:
    """Return the registered signature, reading pose-bone controls from the active master for older registries."""
    current = asset_info.get("signature", {})
    legacy = [name for name, arm in current.get("armatures", {}).items() if "pose_bone_props" not in arm]
    legacy_objects = "object_custom_properties" not in current and bool(current.get("objects"))
    legacy_gn = "geometry_nodes_inputs" not in current and bool(current.get("objects"))
    if not legacy and not legacy_objects and not legacy_gn:
        return current
    import copy
    active = reg_file.parent / asset_info["active_library_path"]
    with ownership.registry_lock(reg_file):
        if not active.is_file():
            raise FileNotFoundError(f"Approved active master missing: {active}")
        expected_sha = asset_info.get("sha256", "")
        if expected_sha and ownership.file_sha256(active) != expected_sha:
            raise RuntimeError(f"Active master changed while checking compatibility: {active}")
        live = _inspect_master(blender_exe, active, asset_info["collection_name"], reg_file, asset_id)["signature"]
    result = copy.deepcopy(current)
    for name in legacy:
        live_arm = live.get("armatures", {}).get(name)
        if live_arm is None:
            raise RuntimeError(f"Registered armature '{name}' is missing from active master: {active}")
        result["armatures"][name]["pose_bone_props"] = live_arm["pose_bone_props"]
    if legacy_objects:
        result["object_custom_properties"] = live.get("object_custom_properties", {})
    if legacy_gn:
        result["geometry_nodes_inputs"] = live.get("geometry_nodes_inputs", {})
    return result


def _driver_missing(expected: list[str], observed: list[str]) -> list[str]:
    """Return expected driver identities missing from observed.

    Identities are 'data_path[array_index]'. Older registries stored only data_path,
    which matches any array index of that path.
    """
    missing = []
    for exp in expected:
        if exp in observed:
            continue
        if "[" not in exp and any(item == exp or item.startswith(exp + "[") for item in observed):
            continue
        missing.append(exp)
    return sorted(missing)


def compare_signatures(current_sig: dict[str, Any], candidate_sig: dict[str, Any], *, is_material_asset: bool = False) -> dict[str, Any]:
    """Check whether candidate_sig is structurally backward-compatible with current_sig."""
    issues: list[dict[str, Any]] = []

    if not is_material_asset and not candidate_sig.get("collection_found"):
        issues.append({
            "kind": "MISSING_COLLECTION",
            "expected": current_sig.get("collection_name"),
            "observed": None,
            "migration_required": f"Restore collection '{current_sig.get('collection_name')}' in candidate master.",
        })

    if candidate_sig.get("broken_drivers"):
        for bd in candidate_sig["broken_drivers"]:
            issues.append({
                "kind": "BROKEN_DRIVER",
                "expected": "All drivers valid",
                "observed": bd,
                "migration_required": f"Repair broken driver in candidate master: {bd}",
            })

    missing_objs = sorted(set(current_sig.get("objects", [])) - set(candidate_sig.get("objects", [])))
    if missing_objs:
        issues.append({
            "kind": "REMOVED_OR_RENAMED_OBJECTS",
            "expected": missing_objs,
            "observed": candidate_sig.get("objects", []),
            "migration_required": f"Objects removed or renamed: {missing_objs}. Explicit scene migration required.",
        })

    missing_meshes = sorted(set(current_sig.get("meshes", [])) - set(candidate_sig.get("meshes", [])))
    if missing_meshes:
        issues.append({
            "kind": "REMOVED_OR_RENAMED_MESHES",
            "expected": missing_meshes,
            "observed": candidate_sig.get("meshes", []),
            "migration_required": f"Mesh datablocks removed or renamed: {missing_meshes}.",
        })

    cur_arms = current_sig.get("armatures", {})
    cand_arms = candidate_sig.get("armatures", {})
    for arm_name, arm_info in cur_arms.items():
        if arm_name not in cand_arms:
            issues.append({
                "kind": "MISSING_ARMATURE",
                "expected": arm_name,
                "observed": sorted(cand_arms.keys()),
                "migration_required": f"Armature '{arm_name}' was removed or renamed.",
            })
            continue
        missing_bones = sorted(set(arm_info.get("bones", [])) - set(cand_arms[arm_name].get("bones", [])))
        if missing_bones:
            issues.append({
                "kind": "REMOVED_OR_RENAMED_BONES",
                "armature": arm_name,
                "expected": missing_bones,
                "observed": cand_arms[arm_name].get("bones", []),
                "migration_required": f"Bones removed/renamed on '{arm_name}': {missing_bones}. Promotion blocked; migrate animations explicitly.",
            })
        missing_props = sorted(set(arm_info.get("custom_properties", [])) - set(cand_arms[arm_name].get("custom_properties", [])))
        if missing_props:
            issues.append({
                "kind": "DROPPED_RIG_CONTROLS",
                "armature": arm_name,
                "expected": missing_props,
                "observed": cand_arms[arm_name].get("custom_properties", []),
                "migration_required": f"Rig controls/sliders dropped on '{arm_name}': {missing_props}. Promotion blocked; migrate curves explicitly.",
            })

        prev_arm = arm_info
        cand_arm = cand_arms[arm_name]
        cand_pose_props = cand_arm.get("pose_bone_props", {})
        for bone_name, prev_props in sorted(prev_arm.get("pose_bone_props", {}).items()):
            observed_props = cand_pose_props.get(bone_name, [])
            missing_pose_props = sorted(set(prev_props) - set(observed_props))
            if missing_pose_props:
                issues.append({
                    "kind": "DROPPED_POSE_BONE_CONTROLS",
                    "armature": arm_name,
                    "bone": bone_name,
                    "expected": missing_pose_props,
                    "observed": observed_props,
                    "migration_required": f"Pose bone controls dropped on '{arm_name}.{bone_name}': {missing_pose_props}. Promotion blocked; migrate curves explicitly.",
                })

    cur_sk = current_sig.get("shape_keys", {})
    cand_sk = candidate_sig.get("shape_keys", {})
    for me_name, keys in cur_sk.items():
        missing_keys = sorted(set(keys) - set(cand_sk.get(me_name, [])))
        if missing_keys:
            issues.append({
                "kind": "REMOVED_SHAPE_KEYS",
                "mesh": me_name,
                "expected": missing_keys,
                "observed": cand_sk.get(me_name, []),
                "migration_required": f"Shape keys removed on '{me_name}': {missing_keys}.",
            })

    cur_obj_drv = current_sig.get("object_drivers", {})
    cand_obj_drv = candidate_sig.get("object_drivers", {})
    for label, dpaths in cur_obj_drv.items():
        missing_d = _driver_missing(list(dpaths), list(cand_obj_drv.get(label, [])))
        if missing_d:
            issues.append({
                "kind": "REMOVED_OBJECT_DRIVERS",
                "owner": label,
                "expected": missing_d,
                "observed": cand_obj_drv.get(label, []),
                "migration_required": f"Object/armature drivers removed on '{label}': {missing_d}.",
            })

    cur_drv = current_sig.get("drivers", {})
    cand_drv = candidate_sig.get("drivers", {})
    for me_name, dpaths in cur_drv.items():
        missing_d = _driver_missing(list(dpaths), list(cand_drv.get(me_name, [])))
        if missing_d:
            issues.append({
                "kind": "REMOVED_DRIVERS",
                "mesh": me_name,
                "expected": missing_d,
                "observed": cand_drv.get(me_name, []),
                "migration_required": f"Shape-key drivers removed on '{me_name}': {missing_d}.",
            })

    cur_obj_props = current_sig.get("object_custom_properties", {})
    cand_obj_props = candidate_sig.get("object_custom_properties", {})
    for obj_name, props in sorted(cur_obj_props.items()):
        observed_props = cand_obj_props.get(obj_name, [])
        missing_obj_props = sorted(set(props) - set(observed_props))
        if missing_obj_props:
            issues.append({
                "kind": "DROPPED_OBJECT_CONTROLS",
                "object": obj_name,
                "expected": missing_obj_props,
                "observed": observed_props,
                "migration_required": f"Custom control properties dropped on '{obj_name}': {missing_obj_props}. Promotion blocked; migrate curves explicitly.",
            })

    cur_gn = current_sig.get("geometry_nodes_inputs", {})
    cand_gn = candidate_sig.get("geometry_nodes_inputs", {})
    for obj_name, mods in sorted(cur_gn.items()):
        cand_mods = cand_gn.get(obj_name, {})
        for mod_name, expected_inputs in sorted(mods.items()):
            observed_inputs = cand_mods.get(mod_name)
            if observed_inputs is None:
                issues.append({
                    "kind": "DROPPED_GEOMETRY_NODES_MODIFIER",
                    "object": obj_name,
                    "modifier": mod_name,
                    "expected": expected_inputs,
                    "observed": None,
                    "migration_required": f"Geometry Nodes modifier '{mod_name}' removed from '{obj_name}'.",
                })
                continue
            obs_by_id = {i["identifier"]: (i["name"], i["socket_type"]) for i in observed_inputs}
            missing_or_changed = []
            for exp in expected_inputs:
                obs = obs_by_id.get(exp["identifier"])
                if obs is None:
                    missing_or_changed.append(f"{exp['name']}[{exp['identifier']}] (missing identifier)")
                elif obs[1] != exp["socket_type"]:
                    missing_or_changed.append(f"{exp['name']}[{exp['identifier']}] ({exp['socket_type']} -> {obs[1]})")
            if missing_or_changed:
                issues.append({
                    "kind": "DROPPED_GEOMETRY_NODES_INPUTS",
                    "object": obj_name,
                    "modifier": mod_name,
                    "expected": expected_inputs,
                    "observed": observed_inputs,
                    "migration_required": f"Geometry Nodes exposed inputs changed or removed on '{obj_name}.{mod_name}': {missing_or_changed}.",
                })

    if is_material_asset:
        missing_mats = sorted(set(current_sig.get("materials", [])) - set(candidate_sig.get("materials", [])))
        if missing_mats:
            issues.append({
                "kind": "REMOVED_OR_RENAMED_MATERIALS",
                "expected": missing_mats,
                "observed": candidate_sig.get("materials", []),
                "migration_required": f"Material datablocks removed or renamed: {missing_mats}.",
            })

    return {"compatible": len(issues) == 0, "issue_count": len(issues), "issues": issues}



_REBASE_HELPER = r"""
import bpy, json, os, sys
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:]
dest = Path(args[0]).resolve()
source_dir = Path(args[1]).resolve()
out_path = Path(args[2])

def rebase_raw(raw):
    if not raw or not raw.startswith("//"):
        return raw, None
    original_abs = (source_dir / raw[2:]).resolve()
    new_rel = os.path.relpath(original_abs, dest.parent)
    return "//" + Path(new_rel).as_posix(), str(original_abs)

changed = []
missing = []
bpy.ops.wm.open_mainfile(filepath=str(dest))

for lib in bpy.data.libraries:
    if getattr(lib, "parent", None) is not None:
        continue
    new_fp, original_abs = rebase_raw(lib.filepath or "")
    if original_abs is None:
        continue
    if new_fp != lib.filepath:
        changed.append({"kind": "library", "name": lib.name, "from": lib.filepath, "to": new_fp})
        lib.filepath = new_fp
    if not Path(original_abs).is_file():
        missing.append({"kind": "library", "name": lib.name, "expected": original_abs})

MEDIA = [
    ("images", "image"),
    ("movieclips", "movieclip"),
    ("sounds", "sound"),
    ("fonts", "font"),
    ("cache_files", "cache_file"),
    ("volumes", "volume"),
    ("texts", "text"),
]

def media_is_packed(block):
    if getattr(block, "packed_file", None) is not None:
        return True
    packed = getattr(block, "packed_files", None)
    if packed is not None and len(packed) > 0:
        # Tiled images store packing separately for each tile.
        tiles = getattr(block, "tiles", None)
        if getattr(block, "source", None) != "TILED" or tiles is None or len(packed) >= len(tiles):
            return True
    return False

def external_media():
    for attr, kind in MEDIA:
        for block in getattr(bpy.data, attr, ()):
            if getattr(block, "library", None) is not None:
                continue
            if media_is_packed(block):
                continue
            raw = getattr(block, "filepath", "") or ""
            if raw.startswith("//"):
                yield block, kind, raw

def media_paths(block, path):
    text = str(path)
    if isinstance(block, bpy.types.Image) and getattr(block, "source", None) == "TILED":
        result = []
        for tile in block.tiles:
            number = tile.number
            if "<UDIM>" in text or "%(UDIM)d" in text:
                result.append(Path(text.replace("<UDIM>", str(number)).replace("%(UDIM)d", str(number))))
            elif "<UVTILE>" in text or "%(UVTILE)s" in text:
                u = (number - 1001) % 10 + 1
                v = (number - 1001) // 10 + 1
                tile_name = f"u{u}_v{v}"
                result.append(Path(text.replace("<UVTILE>", tile_name).replace("%(UVTILE)s", tile_name)))
        if result:
            return result
    return [path]

for block, kind, raw in list(external_media()):
    new_fp, original_abs = rebase_raw(raw)
    if original_abs is None:
        continue
    if new_fp != raw:
        changed.append({"kind": kind, "name": block.name, "from": raw, "to": new_fp})
        block.filepath = new_fp
    for target in media_paths(block, Path(original_abs)):
        if not target.is_file():
            missing.append({"kind": kind, "name": block.name, "expected": str(target)})

stamp = len(args) > 3 and args[3] == "stamp"
if stamp:
    import uuid
    token = uuid.uuid4().hex
    marker = "BLENDERBOT_PUBLICATION_" + token
    if not len(bpy.data.scenes):
        raise RuntimeError("Cannot publish a master without a scene")
    owner_scenes = [scene for scene in bpy.data.scenes if scene.library is None]
    if not owner_scenes:
        raise RuntimeError("Cannot publish a master without a local scene")
    for scene in owner_scenes:
        scene["_blenderbot_publication_owner"] = "BLENDERBOT_PUBLICATION_OWNER_" + token
    for block in bpy.data.all_ids:
        if getattr(block, "library", None) is not None or getattr(block, "override_library", None) is not None:
            continue
        if getattr(block, "is_embedded_data", False):
            continue
        if isinstance(block, (bpy.types.Library, bpy.types.Screen, bpy.types.WindowManager,
                              bpy.types.WorkSpace, bpy.types.Scene)):
            continue
        try:
            block["_blenderbot_publication"] = marker
        except (AttributeError, TypeError, RuntimeError):
            continue

if changed or stamp:
    bpy.ops.wm.save_as_mainfile(filepath=str(dest))

# Re-open and confirm every direct relative dependency resolves to the original absolute target.
bpy.ops.wm.open_mainfile(filepath=str(dest))
unresolved = []
for lib in bpy.data.libraries:
    if getattr(lib, "parent", None) is not None:
        continue
    raw = lib.filepath or ""
    if not raw.startswith("//"):
        continue
    resolved = Path(bpy.path.abspath(raw)).resolve()
    if not resolved.is_file() or getattr(lib, "is_missing", False):
        unresolved.append({"kind": "library", "name": lib.name, "filepath": raw, "resolved": str(resolved)})

# MEDIA collections refer to the reopened file through bpy.data.
for block, kind, raw in external_media():
    resolved = Path(bpy.path.abspath(raw)).resolve()
    for target in media_paths(block, resolved):
        if not target.is_file():
            item = {"kind": kind, "name": block.name, "expected": str(target)}
            if item not in missing:
                missing.append(item)

out_path.write_text(json.dumps({"changed": changed, "missing_targets": missing, "unresolved": unresolved}, indent=2), encoding="utf-8")
"""


def _with_candidate_snapshots(function):
    """Keep candidate snapshots alive until the publishing command exits."""
    @functools.wraps(function)
    def wrapped(args: argparse.Namespace) -> int:
        with ExitStack() as stack:
            scoped = argparse.Namespace(**vars(args))
            scoped._snapshot_stack = stack
            return function(scoped)
    return wrapped


def _snapshot_candidate(args: argparse.Namespace, src: Path) -> tuple[Path, str]:
    stack: ExitStack = args._snapshot_stack
    tmpdir = stack.enter_context(tempfile.TemporaryDirectory(prefix="blender_candidate_"))
    directory = Path(tmpdir).resolve()
    try:
        os.path.relpath(src.parent, directory)
    except ValueError:
        # Windows cannot express relative paths across drives. Keep the snapshot
        # beside the candidate so its relative library links remain usable.
        directory = src.parent
    fd, name = tempfile.mkstemp(prefix=".blenderbot-candidate-", suffix=".blend", dir=directory)
    os.close(fd)
    snapshot = Path(name)

    def cleanup():
        if snapshot.exists():
            snapshot.unlink()

    stack.callback(cleanup)
    shutil.copyfile(src, snapshot)
    return snapshot, ownership.file_sha256(snapshot)


def _verify_candidate_snapshot(snapshot: Path, expected_sha: str) -> None:
    if not snapshot.is_file() or ownership.file_sha256(snapshot) != expected_sha:
        raise RuntimeError("Candidate snapshot changed after inspection; nothing was published. Retry.")


class MissingExternalDependencies(RuntimeError):
    pass


def _install_master_copy(blender_exe: str, src: Path, dest: Path, *, original_source: Path | None = None) -> None:
    """Copy src to a sibling temporary file, rebase it, then publish with os.replace.

    A byte copy keeps // paths relative to the source directory. Releases live in
    releases/, one level below the active master, so those paths must be rewritten
    to keep pointing at the same files. Indirect libraries stay relative to their
    parent library and are not rewritten. The live destination is replaced only
    after the temporary file is complete and validated.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    origin = original_source if original_source is not None else src
    if origin.resolve() == dest.resolve():
        return
    tmp = dest.with_name(dest.stem + ".__publish__.blend")
    if tmp.exists():
        tmp.unlink()
    shutil.copy2(src, tmp)
    try:
        stamp_active = dest.name.endswith("_approved.blend")
        with tempfile.TemporaryDirectory(prefix="blender_rebase_") as tmpdir:
            helper = Path(tmpdir) / "rebase.py"
            out_json = Path(tmpdir) / "rebase.json"
            helper.write_text(_REBASE_HELPER, encoding="utf-8")
            cmd = [
                blender_exe, "-b", "--factory-startup",
                "--python", str(helper), "--",
                str(tmp.resolve()), str(origin.parent.resolve()), str(out_json),
                "stamp" if stamp_active else "no-stamp",
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0 or not out_json.is_file():
                raise RuntimeError(f"Failed to rebase relative dependencies for {dest} (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
            report = json.loads(out_json.read_text(encoding="utf-8"))
            if report.get("missing_targets"):
                raise MissingExternalDependencies(
                    "Cannot publish master to " + str(dest)
                    + ": external dependencies are missing: "
                    + json.dumps(report["missing_targets"])
                )
            if report.get("unresolved"):
                raise RuntimeError(
                    "Relative dependencies did not resolve after copying master to "
                    + str(dest) + ": " + json.dumps(report["unresolved"])
                )
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            tmp.unlink()
        # Blender writes numbered backups when it saves over the temporary copy.
        for backup_file in tmp.parent.glob(tmp.name + "[0-9]*"):
            if backup_file.is_file() and backup_file.name[len(tmp.name):].isdigit():
                backup_file.unlink()


def _atomic_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".tmp")
    shutil.copy2(src, tmp)
    os.replace(tmp, dst)


def _verify_dependents(blender_exe: str, reg_file: Path, reg: dict[str, Any], asset_id: str) -> list[dict[str, Any]]:
    project_root = reg_file.parent
    results: list[dict[str, Any]] = []
    for scene_rel, sinfo in reg.get("scenes", {}).items():
        if asset_id not in sinfo.get("linked_assets", []):
            continue
        scene_abs = (project_root / scene_rel).resolve()
        if not scene_abs.is_file():
            results.append({"scene": scene_rel, "pass": False, "error": "Scene file missing on disk"})
            continue
        cmd = [
            blender_exe,
            "-b",
            "--factory-startup",
            str(scene_abs),
            "--python",
            str(TOOLS_DIR / "ownership.py"),
            "--",
            "--registry",
            str(reg_file),
            "--scene-role",
            sinfo.get("role", "stage"),
            "--require-pass",
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        results.append({
            "scene": scene_rel,
            "pass": proc.returncode == 0,
            "exit_code": proc.returncode,
            "output_tail": proc.stdout[-600:] if proc.returncode != 0 else "ok",
        })
    return results



def _publish_with_recovery(active_file: Path, rel_file: Path | None, publish, commit):
    """Keep the previous active master until the registry commit succeeds."""
    backup = None
    if active_file.exists():
        backup = active_file.with_suffix(active_file.suffix + ".bak")
        shutil.copy2(active_file, backup)
    rel_existed = bool(rel_file and rel_file.exists())
    try:
        publish()
        commit()
    except Exception:
        if backup and backup.exists():
            os.replace(backup, active_file)
        elif active_file.exists() and backup is None:
            active_file.unlink()
        if rel_file and rel_file.exists() and not rel_existed:
            rel_file.unlink()
        raise
    finally:
        if backup and backup.exists():
            backup.unlink()



def _commit_registry(reg_file: Path, mutator) -> dict:
    with ownership.registry_lock(reg_file):
        _, fresh = ownership.load_registry(reg_file)
        mutator(fresh)
        ownership.save_registry(reg_file, fresh)
        return fresh


def _material_error(category: str, name: str, inspected: dict[str, Any], source: Path) -> str | None:
    if category == "materials" and not inspected["named_material_found"]:
        return f"Material '{name}' not found in {source}. Check the material name or add the material to the candidate master."
    return None


@_with_candidate_snapshots
def cmd_register(args: argparse.Namespace) -> int:
    reg_file, reg = ownership.load_registry(args.registry)
    project_root = reg_file.parent
    blender_exe = _resolve_blender(args.blender)
    src = Path(args.source).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Source master not found: {src}")

    asset_id = args.asset_id
    category = args.category
    col_name = args.collection
    rev = args.revision or "v001"
    is_mat = category == "materials"
    if asset_id in reg.get("assets", {}):
        print(json.dumps({
            "ok": False,
            "error": f"Asset '{asset_id}' is already registered. Use promote instead of register.",
        }, indent=2))
        return 2

    snapshot, snapshot_sha = _snapshot_candidate(args, src)
    inspected = _inspect_master(blender_exe, snapshot, col_name, reg_file, asset_id, source_dir=src.parent)
    material_error = _material_error(category, col_name, inspected, src)
    if material_error:
        print(json.dumps({"ok": False, "error": material_error}, indent=2))
        return 2
    sig = inspected["signature"]
    own = inspected["ownership"]
    if not own["pass"]:
        print(json.dumps({"ok": False, "error": "Candidate master failed ownership check", "failures": own["failures"]}, indent=2))
        return 2
    if not is_mat and not sig.get("collection_found"):
        print(json.dumps({"ok": False, "error": f"Collection '{col_name}' not found in {src}"}, indent=2))
        return 2
    if sig.get("broken_drivers"):
        print(json.dumps({"ok": False, "error": "Candidate master has broken drivers", "broken_drivers": sig["broken_drivers"]}, indent=2))
        return 2

    asset_dir = project_root / "assets" / category / asset_id
    rel_file = asset_dir / "releases" / f"{asset_id}-{rev}.blend"
    active_file = asset_dir / f"{asset_id}_approved.blend"
    rel_file.parent.mkdir(parents=True, exist_ok=True)
    with ownership.registry_lock(reg_file):
        if rel_file.exists():
            raise FileExistsError(f"Immutable release already exists: {rel_file}")
        backup = active_file.with_suffix(active_file.suffix + ".bak") if active_file.exists() else None
        if backup:
            shutil.copy2(active_file, backup)
        try:
            _verify_candidate_snapshot(snapshot, snapshot_sha)
            _install_master_copy(blender_exe, snapshot, rel_file, original_source=src)
            _verify_candidate_snapshot(snapshot, snapshot_sha)
            _install_master_copy(blender_exe, snapshot, active_file, original_source=src)
        except Exception:
            if rel_file.exists():
                rel_file.unlink()
            if backup and backup.exists():
                os.replace(backup, active_file)
            elif active_file.exists():
                active_file.unlink()
            raise
        sha = ownership.file_sha256(active_file)
        rel_sha = ownership.file_sha256(rel_file)

        reg.setdefault("assets", {})[asset_id] = {
            "asset_id": asset_id,
            "category": category,
            "collection_name": col_name,
            "active_library_path": ownership._rel_posix(active_file, project_root),
            "approved_revision": rev,
            "sha256": sha,
            "releases": [
                {
                    "revision": rev,
                    "path": ownership._rel_posix(rel_file, project_root),
                    "sha256": rel_sha,
                    "promoted_at": ownership.utc_now_iso(),
                }
            ],
            "signature": sig,
        }
        entry = reg["assets"][asset_id]

        def _register_commit(fresh):
            if asset_id in fresh.get("assets", {}):
                raise RuntimeError(f"Asset '{asset_id}' is already registered. Use promote instead of register.")
            fresh.setdefault("assets", {})[asset_id] = entry

        try:
            _commit_registry(reg_file, _register_commit)
        except Exception:
            if rel_file.exists():
                rel_file.unlink()
            if backup and backup.exists():
                os.replace(backup, active_file)
            elif active_file.exists():
                active_file.unlink()
            raise
        finally:
            if backup and backup.exists():
                backup.unlink()
    print(json.dumps({
        "ok": True,
        "action": "register",
        "asset_id": asset_id,
        "revision": rev,
        "active_library_path": reg["assets"][asset_id]["active_library_path"],
        "sha256": sha,
    }, indent=2))
    return 0


def cmd_check_compat(args: argparse.Namespace) -> int:
    reg_file, reg = ownership.load_registry(args.registry)
    blender_exe = _resolve_blender(args.blender)
    asset_info = reg.get("assets", {}).get(args.asset_id)
    if not asset_info:
        raise KeyError(f"Asset '{args.asset_id}' not registered")
    src = Path(args.source).expanduser().resolve()
    inspected = _inspect_master(blender_exe, src, asset_info["collection_name"], reg_file, args.asset_id)
    material_error = _material_error(asset_info["category"], asset_info["collection_name"], inspected, src)
    if material_error:
        print(json.dumps({"ok": False, "error": material_error}, indent=2))
        return 3
    compat = compare_signatures(
        _current_signature(blender_exe, reg_file, asset_info, args.asset_id),
        inspected["signature"],
        is_material_asset=(asset_info.get("category") == "materials"),
    )
    out = {
        "ok": compat["compatible"] and inspected["ownership"]["pass"],
        "asset_id": args.asset_id,
        "compatibility": compat,
        "ownership_pass": inspected["ownership"]["pass"],
        "ownership_failures": inspected["ownership"]["failures"],
    }
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 3


@_with_candidate_snapshots
def cmd_promote(args: argparse.Namespace) -> int:
    reg_file, reg = ownership.load_registry(args.registry)
    project_root = reg_file.parent
    blender_exe = _resolve_blender(args.blender)
    asset_id = args.asset_id
    asset_info = reg.get("assets", {}).get(asset_id)
    if not asset_info:
        raise KeyError(f"Asset '{asset_id}' not registered; use 'register' first.")

    src = Path(args.source).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Candidate master not found: {src}")

    snapshot, snapshot_sha = _snapshot_candidate(args, src)
    inspected = _inspect_master(blender_exe, snapshot, asset_info["collection_name"], reg_file, asset_id, source_dir=src.parent)
    material_error = _material_error(asset_info["category"], asset_info["collection_name"], inspected, src)
    if material_error:
        print(json.dumps({"ok": False, "blocked": True, "reason": material_error}, indent=2))
        return 2
    if not inspected["ownership"]["pass"]:
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "reason": "Candidate master failed ownership check (embedded duplicates or broken links)",
            "failures": inspected["ownership"]["failures"],
        }, indent=2))
        return 2

    compat = compare_signatures(
        _current_signature(blender_exe, reg_file, asset_info, asset_id),
        inspected["signature"],
        is_material_asset=(asset_info.get("category") == "materials"),
    )
    if not compat["compatible"]:
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "reason": "Incompatible structural change detected; promotion stopped",
            "migration_report": compat,
        }, indent=2))
        return 3

    category = asset_info["category"]
    rev = args.revision
    asset_dir = project_root / "assets" / category / asset_id
    rel_file = asset_dir / "releases" / f"{asset_id}-{rev}.blend"
    active_file = project_root / asset_info["active_library_path"]
    rel_file.parent.mkdir(parents=True, exist_ok=True)
    with ownership.registry_lock(reg_file):
        _, latest = ownership.load_registry(reg_file)
        latest_info = latest.get("assets", {}).get(asset_id)
        if not latest_info or latest_info.get("sha256") != asset_info.get("sha256") or latest_info.get("approved_revision") != asset_info.get("approved_revision"):
            raise RuntimeError("Asset changed while promotion was preparing; retry.")
        asset_info = latest_info
        if rel_file.exists():
            raise FileExistsError(f"Immutable release '{rev}' already exists: {rel_file}")
        backup = active_file.with_suffix(active_file.suffix + ".bak") if active_file.exists() else None
        if backup:
            shutil.copy2(active_file, backup)
        try:
            _verify_candidate_snapshot(snapshot, snapshot_sha)
            _install_master_copy(blender_exe, snapshot, rel_file, original_source=src)
            _verify_candidate_snapshot(snapshot, snapshot_sha)
            _install_master_copy(blender_exe, snapshot, active_file, original_source=src)
        except Exception:
            if rel_file.exists():
                rel_file.unlink()
            if backup and backup.exists():
                os.replace(backup, active_file)
            raise
        new_sha = ownership.file_sha256(active_file)
        rel_sha = ownership.file_sha256(rel_file)

        asset_info["approved_revision"] = rev
        asset_info["sha256"] = new_sha
        asset_info["signature"] = inspected["signature"]
        asset_info.setdefault("releases", []).append({
            "revision": rev,
            "path": ownership._rel_posix(rel_file, project_root),
            "sha256": rel_sha,
            "promoted_at": ownership.utc_now_iso(),
        })

        new_release = asset_info["releases"][-1]
        stale_holder = []

        def _promote_commit(fresh):
            current = fresh.get("assets", {}).get(asset_id)
            if not current:
                raise KeyError(f"Asset '{asset_id}' not registered; use 'register' first.")
            releases = list(current.get("releases", []))
            if not any(item.get("revision") == rev for item in releases):
                releases.append(new_release)
            current["approved_revision"] = rev
            current["sha256"] = new_sha
            current["signature"] = inspected["signature"]
            current["releases"] = releases
            stale_holder.append(ownership.mark_stale_renders(fresh, asset_id, rev, new_sha, reason=f"promoted {rev}"))

        try:
            _commit_registry(reg_file, _promote_commit)
        except Exception:
            if rel_file.exists():
                rel_file.unlink()
            if backup and backup.exists():
                os.replace(backup, active_file)
            raise
        finally:
            if backup and backup.exists():
                backup.unlink()
    stale_flagged = stale_holder[0] if stale_holder else []

    dep_results = _verify_dependents(blender_exe, reg_file, reg, asset_id) if args.verify_dependents else []
    deps_ok = all(r["pass"] for r in dep_results)
    print(json.dumps({
        "ok": deps_ok,
        "action": "promote",
        "asset_id": asset_id,
        "revision": rev,
        "sha256": new_sha,
        "stale_renders_flagged": stale_flagged,
        "dependent_scenes": dep_results,
    }, indent=2))
    return 0 if deps_ok else 4


@_with_candidate_snapshots
def cmd_rollback(args: argparse.Namespace) -> int:
    reg_file, reg = ownership.load_registry(args.registry)
    project_root = reg_file.parent
    blender_exe = _resolve_blender(args.blender)
    asset_id = args.asset_id
    asset_info = reg.get("assets", {}).get(asset_id)
    if not asset_info:
        raise KeyError(f"Asset '{asset_id}' not registered")

    target_rel = None
    for entry in asset_info.get("releases", []):
        if entry.get("revision") == args.revision:
            target_rel = entry
            break
    if not target_rel:
        raise ValueError(f"Release '{args.revision}' not found for asset '{asset_id}'")

    rel_abs = (project_root / target_rel["path"]).resolve()
    if not rel_abs.is_file():
        raise FileNotFoundError(f"Immutable release file missing: {rel_abs}")
    snapshot, snapshot_sha = _snapshot_candidate(args, rel_abs)
    actual_sha = snapshot_sha
    if target_rel.get("sha256") and actual_sha != target_rel["sha256"]:
        raise RuntimeError(f"Immutable release SHA mismatch for {rel_abs}")

    inspected = _inspect_master(blender_exe, snapshot, asset_info["collection_name"], reg_file, asset_id, source_dir=rel_abs.parent)
    compat = compare_signatures(
        _current_signature(blender_exe, reg_file, asset_info, asset_id),
        inspected["signature"],
        is_material_asset=(asset_info.get("category") == "materials"),
    )
    if not inspected["ownership"]["pass"]:
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "action": "rollback",
            "reason": "Archived release failed ownership check; rollback stopped",
            "failures": inspected["ownership"]["failures"],
        }, indent=2))
        return 2
    if not compat["compatible"]:
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "action": "rollback",
            "reason": "Incompatible structural change detected; rollback stopped. Migrate dependent scenes and animations explicitly before rolling back.",
            "migration_report": compat,
        }, indent=2))
        return 3
    active_file = project_root / asset_info["active_library_path"]
    with ownership.registry_lock(reg_file):
        _, latest = ownership.load_registry(reg_file)
        latest_info = latest.get("assets", {}).get(asset_id)
        if not latest_info or latest_info.get("sha256") != asset_info.get("sha256") or latest_info.get("approved_revision") != asset_info.get("approved_revision"):
            raise RuntimeError("Asset changed while rollback was preparing; retry.")
        asset_info = latest_info
        backup = active_file.with_suffix(active_file.suffix + ".bak") if active_file.exists() else None
        if backup:
            shutil.copy2(active_file, backup)
        try:
            _verify_candidate_snapshot(snapshot, snapshot_sha)
            _install_master_copy(blender_exe, snapshot, active_file, original_source=rel_abs)
        except Exception:
            if backup and backup.exists():
                os.replace(backup, active_file)
            raise
        actual_sha = ownership.file_sha256(active_file)

        asset_info["approved_revision"] = args.revision
        asset_info["sha256"] = actual_sha
        asset_info["signature"] = inspected["signature"]
        stale_holder = []

        def _rollback_commit(fresh):
            current = fresh.get("assets", {}).get(asset_id)
            if not current:
                raise KeyError(f"Asset '{asset_id}' not registered")
            current["approved_revision"] = args.revision
            current["sha256"] = actual_sha
            current["signature"] = inspected["signature"]
            stale_holder.append(ownership.mark_stale_renders(
                fresh, asset_id, args.revision, actual_sha, reason=f"rolled back to {args.revision}",
                match_revision_only=True,
            ))

        try:
            _commit_registry(reg_file, _rollback_commit)
        except Exception:
            if backup and backup.exists():
                os.replace(backup, active_file)
            raise
        finally:
            if backup and backup.exists():
                backup.unlink()
    stale_flagged = stale_holder[0] if stale_holder else []

    dep_results = _verify_dependents(blender_exe, reg_file, reg, asset_id) if args.verify_dependents else []
    deps_ok = all(r["pass"] for r in dep_results)
    print(json.dumps({
        "ok": deps_ok,
        "action": "rollback",
        "asset_id": asset_id,
        "revision": args.revision,
        "sha256": actual_sha,
        "stale_renders_flagged": stale_flagged,
        "dependent_scenes": dep_results,
    }, indent=2))
    return 0 if deps_ok else 4


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_reg = sub.add_parser("register", help="Register initial approved asset master")
    p_reg.add_argument("--registry", required=True)
    p_reg.add_argument("--asset-id", required=True)
    p_reg.add_argument("--category", required=True, choices=("characters", "props", "vehicles", "materials", "sets"))
    p_reg.add_argument("--collection", required=True, help="Authoritative collection name (or material name for category=materials)")
    p_reg.add_argument("--source", required=True, help="Path to approved candidate .blend")
    p_reg.add_argument("--revision", default="v001")
    p_reg.add_argument("--blender")

    p_chk = sub.add_parser("check-compat", help="Check structural compatibility of a candidate master")
    p_chk.add_argument("--registry", required=True)
    p_chk.add_argument("--asset-id", required=True)
    p_chk.add_argument("--source", required=True)
    p_chk.add_argument("--blender")

    p_pro = sub.add_parser("promote", help="Promote compatible candidate master")
    p_pro.add_argument("--registry", required=True)
    p_pro.add_argument("--asset-id", required=True)
    p_pro.add_argument("--revision", required=True)
    p_pro.add_argument("--source", required=True)
    p_pro.add_argument("--blender")
    p_pro.add_argument("--verify-dependents", action="store_true")

    p_rb = sub.add_parser("rollback", help="Roll back active master to a prior immutable release")
    p_rb.add_argument("--registry", required=True)
    p_rb.add_argument("--asset-id", required=True)
    p_rb.add_argument("--revision", required=True)
    p_rb.add_argument("--blender")
    p_rb.add_argument("--verify-dependents", action="store_true")

    args = parser.parse_args()
    if args.command == "register":
        return cmd_register(args)
    if args.command == "check-compat":
        return cmd_check_compat(args)
    if args.command == "promote":
        return cmd_promote(args)
    if args.command == "rollback":
        return cmd_rollback(args)
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MissingExternalDependencies as exc:
        print(json.dumps({"ok": False, "blocked": True, "error": str(exc)}, indent=2))
        raise SystemExit(2)
