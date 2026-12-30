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
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "tools"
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
    "shape_keys": {},
    "drivers": {},
    "broken_drivers": [],
    "materials": [],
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
                        dpaths.append(fc.data_path)
                        if not fc.is_valid or not fc.driver.is_valid:
                            sig["broken_drivers"].append(f"{me.name}.{fc.data_path}: invalid driver")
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
            cprops = sorted(k for k in o.keys() if k != "_RNA_UI")
            sig["armatures"][o.name] = {"bones": bones, "custom_properties": cprops}
    sig["meshes"] = sorted(sig["meshes"])
    sig["materials"] = sorted(mats)
else:
    # Material-only asset masters may have no collection and expose a named material datablock
    mat = bpy.data.materials.get(col_name)
    if mat is not None:
        sig["materials"] = [mat.name]

own_report = ownership.validate_open_scene(registry_path=reg_path, scene_role="asset", asset_id=asset_id)
result = {"signature": sig, "ownership": own_report}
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


def _inspect_master(blender_exe: str, blend_path: Path, col_name: str, registry_path: Path, asset_id: str) -> dict[str, Any]:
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
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0 or not out_json.is_file():
            raise RuntimeError(f"Blender master inspection failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
        return json.loads(out_json.read_text(encoding="utf-8"))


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

    cur_drv = current_sig.get("drivers", {})
    cand_drv = candidate_sig.get("drivers", {})
    for me_name, dpaths in cur_drv.items():
        missing_d = sorted(set(dpaths) - set(cand_drv.get(me_name, [])))
        if missing_d:
            issues.append({
                "kind": "REMOVED_DRIVERS",
                "mesh": me_name,
                "expected": missing_d,
                "observed": cand_drv.get(me_name, []),
                "migration_required": f"Shape-key drivers removed on '{me_name}': {missing_d}.",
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

    inspected = _inspect_master(blender_exe, src, col_name, reg_file, asset_id)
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
    if rel_file.exists():
        raise FileExistsError(f"Immutable release already exists: {rel_file}")
    rel_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, rel_file)
    _atomic_copy(rel_file, active_file)
    sha = ownership.file_sha256(active_file)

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
                "sha256": sha,
                "promoted_at": ownership.utc_now_iso(),
            }
        ],
        "signature": sig,
    }
    ownership.save_registry(reg_file, reg)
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
    compat = compare_signatures(
        asset_info.get("signature", {}),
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

    inspected = _inspect_master(blender_exe, src, asset_info["collection_name"], reg_file, asset_id)
    if not inspected["ownership"]["pass"]:
        print(json.dumps({
            "ok": False,
            "blocked": True,
            "reason": "Candidate master failed ownership check (embedded duplicates or broken links)",
            "failures": inspected["ownership"]["failures"],
        }, indent=2))
        return 2

    compat = compare_signatures(
        asset_info.get("signature", {}),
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
    if rel_file.exists():
        raise FileExistsError(f"Immutable release '{rev}' already exists: {rel_file}")
    rel_file.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, rel_file)
    _atomic_copy(rel_file, active_file)
    new_sha = ownership.file_sha256(active_file)

    asset_info["approved_revision"] = rev
    asset_info["sha256"] = new_sha
    asset_info["signature"] = inspected["signature"]
    asset_info.setdefault("releases", []).append({
        "revision": rev,
        "path": ownership._rel_posix(rel_file, project_root),
        "sha256": new_sha,
        "promoted_at": ownership.utc_now_iso(),
    })

    stale_flagged = ownership.mark_stale_renders(reg, asset_id, rev, new_sha, reason=f"promoted {rev}")
    ownership.save_registry(reg_file, reg)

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
    actual_sha = ownership.file_sha256(rel_abs)
    if target_rel.get("sha256") and actual_sha != target_rel["sha256"]:
        raise RuntimeError(f"Immutable release SHA mismatch for {rel_abs}")

    inspected = _inspect_master(blender_exe, rel_abs, asset_info["collection_name"], reg_file, asset_id)
    active_file = project_root / asset_info["active_library_path"]
    _atomic_copy(rel_abs, active_file)

    asset_info["approved_revision"] = args.revision
    asset_info["sha256"] = actual_sha
    asset_info["signature"] = inspected["signature"]
    stale_flagged = ownership.mark_stale_renders(reg, asset_id, args.revision, actual_sha, reason=f"rolled back to {args.revision}")
    ownership.save_registry(reg_file, reg)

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
    raise SystemExit(main())
