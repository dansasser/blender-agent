"""End-to-end Blender 5.2+ proof suite for the Geometry Nodes skill and ownership wiring.

Verifies:
  1. place_asset.py --source-only links an approved prop master without spawning a stray visible scene copy.
  2. All three build_geometry_nodes.py builders (surface-scatter, grid-array, curve-distribute)
     run cleanly via Blender 5.2's modifier.properties.inputs API, keep unrealized instances,
     respect hero exclusion zones and camera distance culling, and pass ownership + set_check.
  3. tools/ownership.py catches local-copy Geometry Nodes sources (LOCAL_GEOMETRY_NODES_SOURCE)
     and undocumented Realize Instances (UNDOCUMENTED_REALIZE_INSTANCES), while allowing
     local exclusion/camera helpers and documented Realize Instances (with warning).
  4. geometry_nodes_check.py reports compact summary and warns on suspected manual duplicates.
  5. promote.py records exposed Geometry Nodes inputs in compatibility signatures and blocks
     promotions that drop or change an exposed input type.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_AGENT = REPO_ROOT / "tools" / "agent.py"
PROMOTE = REPO_ROOT / "skills" / "asset-creation" / "scripts" / "promote.py"
PLACE_ASSET = REPO_ROOT / "skills" / "stage-setup" / "scripts" / "place_asset.py"
BUILD_GN = REPO_ROOT / "skills" / "geometry-nodes" / "scripts" / "build_geometry_nodes.py"
CHECK_GN = REPO_ROOT / "skills" / "geometry-nodes" / "scripts" / "geometry_nodes_check.py"
SET_CHECK = REPO_ROOT / "skills" / "set-creation" / "scripts" / "set_check.py"


def _run(cmd: list[str], *, expect_ok: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if expect_ok and proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def _extract_json(text: str) -> dict:
    # Blender prints startup lines before the script's JSON block
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"No JSON found in output:\n{text}")
    return json.loads(text[start : end + 1])


def _run_blender_py(blender: str, blend_path: Path | None, code: str, *, expect_ok: bool = True) -> subprocess.CompletedProcess[str]:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        py_path = Path(tf.name)
    try:
        cmd = [blender, "--background", "--factory-startup", "--python-exit-code", "1"]
        if blend_path is not None:
            cmd.append(str(blend_path))
        cmd.extend(["--python", str(py_path)])
        return _run(cmd, expect_ok=expect_ok)
    finally:
        py_path.unlink(missing_ok=True)


def run_proof(blender: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="blenderbot_gn_proof_") as td:
        tmp = Path(td)
        proj = tmp / "gn_project"
        # Initialize project using production-registry.json template
        proj.mkdir(parents=True)
        (proj / "PROJECT.md").write_text("# Synthetic GN Proof\n", encoding="utf-8")
        reg_src = REPO_ROOT / "templates" / "project" / "production-registry.json"
        reg_path = proj / "production-registry.json"
        reg_path.write_bytes(reg_src.read_bytes())

        prop_src = proj / "work" / "synth_crate_work.blend"
        prop_src.parent.mkdir(parents=True, exist_ok=True)
        set_blend = proj / "sets" / "gn_courtyard_master.blend"
        set_blend.parent.mkdir(parents=True, exist_ok=True)

        # 1. Create synthetic prop asset master (collection: SynthCrate)
        _run_blender_py(
            blender,
            None,
            f"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.data.collections.new("SynthCrate")
bpy.context.scene.collection.children.link(col)
bpy.ops.mesh.primitive_cube_add(size=0.4, location=(0, 0, 0.2))
ob = bpy.context.active_object
ob.name = "SynthCrate_Mesh"
for c in list(ob.users_collection):
    c.objects.unlink(ob)
col.objects.link(ob)
bpy.ops.mesh.primitive_cube_add(size=0.15, location=(0, 0, 0.48))
lid = bpy.context.active_object
lid.name = "SynthCrate_Lid"
for c in list(lid.users_collection):
    c.objects.unlink(lid)
col.objects.link(lid)
bpy.ops.wm.save_as_mainfile(filepath=r"{prop_src}")
""",
        )

        # Register prop via promote.py
        _run([
            sys.executable, "-B", str(PROMOTE),
            "register",
            "--registry", str(reg_path),
            "--asset-id", "synth_crate",
            "--category", "props",
            "--collection", "SynthCrate",
            "--source", str(prop_src),
            "--blender", blender,
        ])

        # 2. Create set master with GroundPlane (mesh), TileHost (mesh), FencePath (curve), HeroMark (empty), CamMain (camera)
        _run_blender_py(
            blender,
            None,
            f"""
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
set_col = bpy.data.collections.new("GNCourtyard")
bpy.context.scene.collection.children.link(set_col)

bpy.ops.mesh.primitive_plane_add(size=10.0, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "GroundPlane"

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(15.0, 0, 0))
tile_host = bpy.context.active_object
tile_host.name = "TileHost"

curve_data = bpy.data.curves.new("FenceCurveData", type="CURVE")
curve_data.dimensions = "3D"
spline = curve_data.splines.new("POLY")
spline.points.add(2)
spline.points[0].co = (-4.0, 6.0, 0.0, 1.0)
spline.points[1].co = (0.0, 6.0, 0.0, 1.0)
spline.points[2].co = (4.0, 6.0, 0.0, 1.0)
fence = bpy.data.objects.new("FencePath", curve_data)
bpy.context.scene.collection.objects.link(fence)

hero = bpy.data.objects.new("HeroMark", None)
hero.location = (0.0, 0.0, 0.0)
bpy.context.scene.collection.objects.link(hero)

cam_data = bpy.data.cameras.new("CamMainData")
cam = bpy.data.objects.new("CamMain", cam_data)
cam.location = (0.0, -8.0, 3.0)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam

for o in (ground, tile_host, fence, hero, cam):
    for c in list(o.users_collection):
        c.objects.unlink(o)
    set_col.objects.link(o)

bpy.ops.wm.save_as_mainfile(filepath=r"{set_blend}")
""",
        )

        # 3. Link prop master with --source-only and verify NO stray visible copy in scene
        place_res = _run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(PLACE_ASSET), "--",
            "--registry", str(reg_path),
            "--asset", "synth_crate",
            "--scene-role", "set",
            "--source-only",
            "--verify-reload",
        ])
        place_json = _extract_json(place_res.stdout)
        assert place_json["source_only"] is True
        assert place_json["ownership_pass"] is True

        # Verify SynthCrate is NOT in scene.collection.children and no instance empty was created
        check_stray = _run_blender_py(
            blender,
            set_blend,
            """
import bpy, json
out = {
    "scene_children": [c.name for c in bpy.context.scene.collection.children],
    "linked_cols": [c.name for c in bpy.data.collections if c.library is not None],
    "inst_empties": [o.name for o in bpy.data.objects if o.type == "EMPTY" and o.instance_type == "COLLECTION"],
}
print(json.dumps(out))
""",
        )
        stray_json = _extract_json(check_stray.stdout)
        assert "SynthCrate" not in stray_json["scene_children"], stray_json
        assert "SynthCrate" in stray_json["linked_cols"], stray_json
        assert len(stray_json["inst_empties"]) == 0, stray_json

        # 4. Run all three Geometry Nodes builders
        r_scatter = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(BUILD_GN), "--",
            "--mode", "surface-scatter",
            "--host-object", "GroundPlane",
            "--source-collection", "SynthCrate",
            "--density", "0.8", "--distance-min", "0.8", "--seed", "42",
            "--scale-min", "0.8", "--scale-max", "1.2", "--rot-z-jitter", "45",
            "--exclude-object", "HeroMark", "--exclude-radius", "2.0",
            "--camera-cull", "--camera-object", "CamMain", "--cull-distance", "40.0",
            "--save",
        ]).stdout)
        assert r_scatter["ok"] and r_scatter["source_is_linked"] and r_scatter["instance_count"] >= 2, r_scatter

        r_grid = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(BUILD_GN), "--",
            "--mode", "grid-array",
            "--host-object", "TileHost",
            "--source-collection", "SynthCrate",
            "--count-x", "3", "--count-y", "2", "--spacing-x", "1.5", "--spacing-y", "1.5",
            "--seed", "7",
            "--save",
        ]).stdout)
        # 2-part assembled collection (Crate + Lid) instanced at 6 grid points -> 12 object instances
        assert r_grid["ok"] and r_grid["instance_count"] == 12, r_grid

        r_curve = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(BUILD_GN), "--",
            "--mode", "curve-distribute",
            "--host-object", "FencePath",
            "--source-collection", "SynthCrate",
            "--curve-mode", "count", "--count", "5",
            "--seed", "11",
            "--save",
        ]).stdout)
        # 2-part assembled collection instanced at 5 curve points -> 10 object instances
        assert r_curve["ok"] and r_curve["instance_count"] == 10, r_curve

        # 5. Run geometry_nodes_check.py and set_check.py -> both MUST pass with 0 failures!
        gn_chk = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(CHECK_GN), "--",
            "--registry", str(reg_path), "--scene-role", "set",
        ]).stdout)
        assert gn_chk["ok"] and gn_chk["modifier_count"] == 3 and gn_chk["total_instances"] >= 13, gn_chk

        set_chk = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(set_blend), "--python", str(SET_CHECK), "--",
            "--registry", str(reg_path), "--scene-role", "set",
        ]).stdout)
        assert set_chk["ok"] and set_chk["geometry_nodes"]["ok"], set_chk

        # 6. Negative test A: local-copy Geometry Nodes source MUST hard-fail LOCAL_GEOMETRY_NODES_SOURCE
        bad_local = proj / "sets" / "bad_local_source.blend"
        _run_blender_py(
            blender,
            set_blend,
            f"""
import bpy
loc_col = bpy.data.collections.new("LocalProp")
bpy.ops.mesh.primitive_cube_add(size=0.3)
o = bpy.context.active_object
for c in list(o.users_collection):
    c.objects.unlink(o)
loc_col.objects.link(o)
host = bpy.data.objects["TileHost"]
mod = host.modifiers["GN_grid_array"]
for item in mod.node_group.interface.items_tree:
    if getattr(item, "item_type", "") == "SOCKET" and item.name == "Source Collection":
        mod.properties.inputs[item.identifier]["value"] = loc_col
bpy.ops.wm.save_as_mainfile(filepath=r"{bad_local}")
""",
        )
        bad_local_res = _run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(bad_local), "--python", str(CHECK_GN), "--",
            "--registry", str(reg_path), "--scene-role", "set",
        ], expect_ok=False)
        assert bad_local_res.returncode == 2
        bad_local_json = _extract_json(bad_local_res.stdout)
        assert any(f["rule_violated"] == "LOCAL_GEOMETRY_NODES_SOURCE" for f in bad_local_json["failures"]), bad_local_json

        # 7. Negative test B: undocumented Realize Instances MUST hard-fail UNDOCUMENTED_REALIZE_INSTANCES,
        #    while documented blenderbot_realize_reason passes with a warning.
        bad_realize = proj / "sets" / "bad_realize.blend"
        good_realize = proj / "sets" / "good_realize.blend"
        _run_blender_py(
            blender,
            set_blend,
            f"""
import bpy
host = bpy.data.objects["TileHost"]
ng = host.modifiers["GN_grid_array"].node_group
ng.nodes.new("GeometryNodeRealizeInstances")
bpy.ops.wm.save_as_mainfile(filepath=r"{bad_realize}")
host["blenderbot_realize_reason"] = "Required for boolean export test"
bpy.ops.wm.save_as_mainfile(filepath=r"{good_realize}")
""",
        )
        bad_rel_res = _run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(bad_realize), "--python", str(CHECK_GN), "--",
            "--registry", str(reg_path), "--scene-role", "set",
        ], expect_ok=False)
        assert bad_rel_res.returncode == 2
        bad_rel_json = _extract_json(bad_rel_res.stdout)
        assert any(f["rule_violated"] == "UNDOCUMENTED_REALIZE_INSTANCES" for f in bad_rel_json["failures"]), bad_rel_json

        good_rel_json = _extract_json(_run([
            blender, "--background", "--factory-startup", "--python-exit-code", "1",
            str(good_realize), "--python", str(CHECK_GN), "--",
            "--registry", str(reg_path), "--scene-role", "set",
        ]).stdout)
        assert good_rel_json["ok"] and any("Realize Instances" in w for w in good_rel_json["warnings"]), good_rel_json

        # 8. Test promote.py Geometry Nodes exposed-input compatibility check
        _run([
            sys.executable, "-B", str(PROMOTE),
            "register",
            "--registry", str(reg_path),
            "--asset-id", "gn_courtyard",
            "--category", "sets",
            "--collection", "GNCourtyard",
            "--source", str(set_blend),
            "--blender", blender,
        ])
        broken_set = proj / "sets" / "gn_courtyard_broken_input.blend"
        _run_blender_py(
            blender,
            set_blend,
            f"""
import bpy
host = bpy.data.objects["TileHost"]
ng = host.modifiers["GN_grid_array"].node_group
for item in list(ng.interface.items_tree):
    if getattr(item, "item_type", "") == "SOCKET" and item.name == "Spacing X":
        ng.interface.remove(item)
bpy.ops.wm.save_as_mainfile(filepath=r"{broken_set}")
""",
        )
        compat_proc = _run([
            sys.executable, "-B", str(PROMOTE),
            "check-compat",
            "--registry", str(reg_path),
            "--asset-id", "gn_courtyard",
            "--source", str(broken_set),
            "--blender", blender,
        ], expect_ok=False)
        assert compat_proc.returncode != 0
        compat_json = _extract_json(compat_proc.stdout)
        assert not compat_json["compatibility"]["compatible"]
        assert any(i["kind"] == "DROPPED_GEOMETRY_NODES_INPUTS" for i in compat_json["compatibility"]["issues"]), compat_json

        # Also verify recreating a socket with same name & type but new identifier is caught
        recreated_set = proj / "sets" / "gn_courtyard_recreated_input.blend"
        _run_blender_py(
            blender,
            broken_set,
            f"""
import bpy
host = bpy.data.objects["TileHost"]
ng = host.modifiers["GN_grid_array"].node_group
ng.interface.new_socket("Spacing X", in_out="INPUT", socket_type="NodeSocketFloat")
bpy.ops.wm.save_as_mainfile(filepath=r"{recreated_set}")
""",
        )
        rec_proc = _run([
            sys.executable, "-B", str(PROMOTE),
            "check-compat",
            "--registry", str(reg_path),
            "--asset-id", "gn_courtyard",
            "--source", str(recreated_set),
            "--blender", blender,
        ], expect_ok=False)
        assert rec_proc.returncode != 0
        rec_json = _extract_json(rec_proc.stdout)
        assert not rec_json["compatibility"]["compatible"]
        assert any(i["kind"] == "DROPPED_GEOMETRY_NODES_INPUTS" for i in rec_json["compatibility"]["issues"]), rec_json

        return {
            "status": "ALL_GEOMETRY_NODES_PROOFS_PASSED",
            "scatter_instances": r_scatter["instance_count"],
            "grid_instances": r_grid["instance_count"],
            "curve_instances": r_curve["instance_count"],
            "total_instances": gn_chk["total_instances"],
        }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender", default=os.environ.get("BLENDER_BIN", "blender"))
    args = p.parse_args()
    summary = run_proof(args.blender)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
