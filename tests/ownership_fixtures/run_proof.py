"""Reproducible synthetic Blender 5.2 LTS proof suite for the BlenderBot Asset Ownership Contract.

Runs all 5 development demonstrations live in headless Blender using 100% synthetic
assets (zero private project paths):
  1. Baseline (unified routine: full set + minimal studio set + linked actor/prop/vehicle/material)
  2. Independence (per-take slider/timing edits, camera switch, neutral reset)
  3. Propagation (master nose +80 mm, prop, vehicle, material, set updates across all scenes)
  4. Rejection (8 negative fixtures + 2 positive pass cases through ownership.py, draft.py, promote.py)
  5. Recovery, Relocation & Stale Footage (rollback v002->v001, locked footage intact, project copy, trial_copy)

Usage:
  python -B tests/ownership_fixtures/run_proof.py --blender "<path-to-blender.exe>" [--out-dir "<temp-dir>"]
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

REPO_ROOT = Path(__file__).resolve().parents[2]
TOOLS_DIR = REPO_ROOT / "tools"
SCRIPTS_STAGE = REPO_ROOT / "skills" / "stage-setup" / "scripts"
SCRIPTS_ASSET = REPO_ROOT / "skills" / "asset-creation" / "scripts"
SCRIPTS_CLIP = REPO_ROOT / "skills" / "clip-production" / "scripts"
SCRIPTS_MOTION = REPO_ROOT / "skills" / "editable-motion-paths" / "scripts"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))
if str(SCRIPTS_MOTION) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_MOTION))

import ownership  # noqa: E402
import trial_copy  # noqa: E402


_BLENDER_HELPER = r"""
import bpy, json, math, os, sys
from pathlib import Path
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
cmd = argv[0]
params = json.loads(argv[1])


def _setup_fast_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 320
    scene.render.resolution_y = 240
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = 4
    if not scene.world:
        w = bpy.data.worlds.new("ProofWorld")
        scene.world = w
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.18, 0.20, 0.24, 1.0)
        bg.inputs[1].default_value = 0.8


def _make_box_mesh(name, sx, sy, sz, cz=0.0):
    me = bpy.data.meshes.new(name)
    hx, hy, hz = sx / 2.0, sy / 2.0, sz / 2.0
    verts = [
        (-hx, -hy, cz - hz), (hx, -hy, cz - hz), (hx, hy, cz - hz), (-hx, hy, cz - hz),
        (-hx, -hy, cz + hz), (hx, -hy, cz + hz), (hx, hy, cz + hz), (-hx, hy, cz + hz),
    ]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    me.from_pydata(verts, [], faces)
    me.update()
    return me


if cmd == "create_material":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mat = bpy.data.materials.new("SynthMaterial")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = tuple(params["color"])
    mat.use_fake_user = True
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "create_prop":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("SynthProp")
    bpy.context.scene.collection.children.link(col)
    h = float(params["height"])
    me = _make_box_mesh("SynthProp_Mesh", 0.20, 0.20, h, cz=h / 2.0)
    obj = bpy.data.objects.new("SynthProp_Obj", me)
    col.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "create_vehicle":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("SynthVehicle")
    bpy.context.scene.collection.children.link(col)
    length = float(params["length"])
    me = _make_box_mesh("SynthVehicle_BodyMesh", length, 1.2, 0.8, cz=0.5)
    obj = bpy.data.objects.new("SynthVehicle_Body", me)
    col.objects.link(obj)
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "create_studio_set":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("SynthStudioSet")
    bpy.context.scene.collection.children.link(col)
    me = _make_box_mesh("SynthStudioSet_SweepMesh", 6.0, 6.0, 0.05, cz=-0.025)
    sweep = bpy.data.objects.new("SynthStudioSet_Sweep", me)
    col.objects.link(sweep)
    anchor = bpy.data.objects.new("SynthStudioSet_Anchor", None)
    col.objects.link(anchor)
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "create_full_set":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])
    col = bpy.data.collections.new("SynthSet")
    bpy.context.scene.collection.children.link(col)
    marker_z = float(params.get("marker_z", 0.0))
    me = _make_box_mesh("SynthSet_FloorMesh", 10.0, 10.0, 0.1, cz=-0.05 + marker_z)
    floor = bpy.data.objects.new("SynthSet_Floor", me)
    col.objects.link(floor)
    wall_me = _make_box_mesh("SynthSet_BackWallMesh", 10.0, 0.2, 4.0, cz=2.0)
    wall = bpy.data.objects.new("SynthSet_BackWall", wall_me)
    wall.location = (0.0, 4.5, 0.0)
    col.objects.link(wall)
    # Link SynthMaterial if provided
    if params.get("mat_lib"):
        rel = bpy.path.relpath(params["mat_lib"])
        with bpy.data.libraries.load(rel, link=True, relative=True) as (df, dt):
            dt.materials = ["SynthMaterial"]
        if dt.materials:
            wall.data.materials.append(dt.materials[0])
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "create_actor":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])
    col = bpy.data.collections.new("SynthActor")
    bpy.context.scene.collection.children.link(col)

    arm_data = bpy.data.armatures.new("SynthActor_RigData")
    arm_obj = bpy.data.objects.new("SynthActor_Rig", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    root = arm_data.edit_bones.new("Root")
    root.head = (0, 0, 0); root.tail = (0, 0, 0.4)
    head_name = params.get("head_bone_name", "Head")
    head_b = arm_data.edit_bones.new(head_name)
    head_b.head = (0, 0, 1.4); head_b.tail = (0, 0, 1.8); head_b.parent = root
    grip_b = arm_data.edit_bones.new("HandR")
    grip_b.head = (0.45, -0.1, 1.0); grip_b.tail = (0.55, -0.2, 1.0); grip_b.parent = root
    bpy.ops.object.mode_set(mode="OBJECT")

    if not params.get("drop_smile_prop", False):
        arm_obj["Smile"] = 0.0
        arm_obj.id_properties_ui("Smile").update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0)
        arm_obj.property_overridable_library_set('["Smile"]', True)

    # Body mesh
    body_me = _make_box_mesh("SynthActor_BodyMesh", 0.5, 0.3, 1.2, cz=0.8)
    body_obj = bpy.data.objects.new("SynthActor_Body", body_me)
    col.objects.link(body_obj)
    body_obj.parent = arm_obj

    # Garment mesh
    garm_me = _make_box_mesh("SynthActor_GarmentMesh", 0.54, 0.34, 0.6, cz=1.0)
    garm_obj = bpy.data.objects.new("SynthActor_Garment", garm_me)
    col.objects.link(garm_obj)
    garm_obj.parent = arm_obj

    # Head mesh with nose landmark (vert 8) and mouth landmark (vert 9)
    nose_y = float(params.get("nose_y", -0.30))
    head_me = bpy.data.meshes.new("SynthActor_HeadMesh")
    verts = [
        (-0.2,-0.2,1.4),(0.2,-0.2,1.4),(0.2,0.2,1.4),(-0.2,0.2,1.4),
        (-0.2,-0.2,1.8),(0.2,-0.2,1.8),(0.2,0.2,1.8),(-0.2,0.2,1.8),
        (0.0, nose_y, 1.60),   # vert 8: Nose tip
        (0.0, -0.22, 1.50),    # vert 9: Mouth center
    ]
    faces = [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
    head_me.from_pydata(verts, [], faces)
    head_me.update()
    head_obj = bpy.data.objects.new("SynthActor_Head", head_me)
    col.objects.link(head_obj)
    head_obj.parent = arm_obj

    # Link SynthMaterial to body & head if provided
    if params.get("mat_lib"):
        rel = bpy.path.relpath(params["mat_lib"])
        with bpy.data.libraries.load(rel, link=True, relative=True) as (df, dt):
            dt.materials = ["SynthMaterial"]
        if dt.materials:
            body_me.materials.append(dt.materials[0])
            head_me.materials.append(dt.materials[0])

    sk_basis = head_obj.shape_key_add(name="Basis", from_mix=False)
    sk_smile = head_obj.shape_key_add(name="Smile", from_mix=False)
    sk_smile.data[8].co = Vector((0.0, nose_y, 1.60))  # preserve nose across shape keys
    sk_smile.data[9].co = Vector((0.0, -0.22, 1.56))   # +60 mm mouth lift at Smile=1.0

    fc = sk_smile.driver_add("value")
    drv = fc.driver
    drv.type = "SCRIPTED"
    drv.expression = "smile"
    v = drv.variables.new()
    v.name = "smile"
    v.type = "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"
    v.targets[0].id = arm_obj
    v.targets[0].data_path = '["Smile"]'

    if params.get("embed_prop_duplicate"):
        dup_me = _make_box_mesh("SynthProp_Mesh", 0.2, 0.2, 0.3, cz=0.15)
        dup_obj = bpy.data.objects.new("SynthProp_Obj", dup_me)
        col.objects.link(dup_obj)

    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "init_stage":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    _setup_fast_render(scene)
    # Add stage key light
    ldata = bpy.data.lights.new("Stage_KeyLight", type="AREA")
    ldata.energy = 300.0
    lobj = bpy.data.objects.new("Stage_KeyLight", ldata)
    lobj.location = (2.5, -3.0, 3.5)
    lobj.rotation_euler = (math.radians(55), 0.0, math.radians(35))
    scene.collection.objects.link(lobj)
    # Add cameras
    for idx, cdef in enumerate(params["cameras"]):
        cdata = bpy.data.cameras.new(cdef["name"])
        cdata.lens = float(cdef.get("lens", 50.0))
        cobj = bpy.data.objects.new(cdef["name"], cdata)
        cobj.location = tuple(cdef["location"])
        direction = Vector(cdef["target"]) - Vector(cdef["location"])
        cobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(cobj)
        if idx == 0:
            scene.camera = cobj
    bpy.ops.wm.save_as_mainfile(filepath=params["out"])

elif cmd == "animate_take":
    bpy.ops.wm.open_mainfile(filepath=params["scene"])
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and o.override_library]
    rig = rigs[0]
    rig["Smile"] = float(params["smile"])
    rig.keyframe_insert(data_path='["Smile"]', frame=int(params.get("frame", 1)))
    if "head_rot_z_deg" in params:
        pb = rig.pose.bones["Head"]
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.0, 0.0, math.radians(float(params["head_rot_z_deg"])))
        pb.keyframe_insert(data_path="rotation_euler", frame=int(params.get("frame", 1)))
    if params.get("switch_camera"):
        bpy.context.scene.camera = bpy.data.objects[params["switch_camera"]]
    bpy.ops.wm.save_as_mainfile(filepath=params["scene"])

elif cmd == "measure_scene":
    bpy.ops.wm.open_mainfile(filepath=params["scene"])
    scene = bpy.context.scene
    scene.frame_set(int(params.get("frame", 1)))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    rig = next((o for o in bpy.data.objects if o.type == "ARMATURE" and (o.override_library or not o.library)), None)
    head = next((o for o in bpy.data.objects if o.name.startswith("SynthActor_Head") and (o.override_library or not o.library)), None)
    nose_y = None
    mouth_z = None
    smile_val = None
    rig_loc = None
    head_rot_z = None
    if rig is not None:
        smile_val = float(rig["Smile"]) if "Smile" in rig.keys() else None
        rig_loc = [round(v, 6) for v in rig.location]
        if "Head" in rig.pose.bones:
            head_rot_z = round(math.degrees(rig.pose.bones["Head"].rotation_euler.z), 4)
    if head is not None:
        ev = head.evaluated_get(depsgraph)
        me = ev.to_mesh()
        nose_y = round(float(me.vertices[8].co.y), 6)
        mouth_z = round(float(me.vertices[9].co.z), 6)
        ev.to_mesh_clear()

    # Check prop height, vehicle length, material color, floor z if present
    prop_h = None
    veh_len = None
    floor_z = None
    mat_rgb = None
    for inst in depsgraph.object_instances:
        ob = inst.object
        if ob.name.startswith("SynthProp_Obj") and ob.type == "MESH":
            zs = [(inst.matrix_world @ v.co).z for v in ob.data.vertices]
            prop_h = round(max(zs) - min(zs), 6)
        elif ob.name.startswith("SynthVehicle_Body") and ob.type == "MESH":
            xs = [(inst.matrix_world @ v.co).x for v in ob.data.vertices]
            veh_len = round(max(xs) - min(xs), 6)
        elif ob.name.startswith("SynthSet_Floor") and ob.type == "MESH":
            zs = [(inst.matrix_world @ v.co).z for v in ob.data.vertices]
            floor_z = round(max(zs), 6)
    mat = bpy.data.materials.get("SynthMaterial")
    if mat and mat.use_nodes:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            mat_rgb = [round(float(c), 4) for c in bsdf.inputs["Base Color"].default_value[:3]]

    # Neutral reset test (without saving)
    neutral_mouth_z = None
    if rig is not None and head is not None and "Smile" in rig.keys():
        saved_s = rig["Smile"]
        rig["Smile"] = 0.0
        rig.update_tag()
        bpy.context.view_layer.update()
        dg2 = bpy.context.evaluated_depsgraph_get()
        ev2 = head.evaluated_get(dg2)
        me2 = ev2.to_mesh()
        neutral_mouth_z = round(float(me2.vertices[9].co.z), 6)
        ev2.to_mesh_clear()
        rig["Smile"] = saved_s

    out = {
        "scene": os.path.basename(params["scene"]),
        "camera": scene.camera.name if scene.camera else None,
        "smile": smile_val,
        "rig_loc": rig_loc,
        "head_rot_z_deg": head_rot_z,
        "nose_y_m": nose_y,
        "mouth_z_m": mouth_z,
        "neutral_mouth_z_m": neutral_mouth_z,
        "prop_height_m": prop_h,
        "vehicle_length_m": veh_len,
        "floor_top_z_m": floor_z,
        "material_rgb": mat_rgb,
    }
    Path(params["out_json"]).write_text(json.dumps(out, indent=2), encoding="utf-8")

elif cmd == "make_neg_fixture":
    kind = params["kind"]
    out = params["out"]
    bpy.ops.wm.open_mainfile(filepath=params["base_scene"])
    bpy.ops.wm.save_as_mainfile(filepath=out)

    if kind == "neg_01_appended_actor":
        # Remove linked actor and append instead (link=False)
        for obj in list(bpy.data.objects):
            if "SynthActor" in obj.name:
                bpy.data.objects.remove(obj, do_unlink=True)
        for col in list(bpy.data.collections):
            if "SynthActor" in col.name:
                bpy.data.collections.remove(col)
        with bpy.data.libraries.load(params["actor_active"], link=False) as (df, dt):
            dt.collections = ["SynthActor"]
        bpy.context.scene.collection.children.link(dt.collections[0])

    elif kind == "neg_02_localized_head":
        head = next(o for o in bpy.data.objects if o.name.startswith("SynthActor_Head") and o.override_library)
        head.make_local()
        head.data.make_local()  # localize Head object & Mesh datablock under linked rig

    elif kind == "neg_03_nested_take":
        # Create an intermediary non-master take file with local geometry, then link its collection
        inter = params["nested_source"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        c = bpy.data.collections.new("NestedTakeCol")
        bpy.context.scene.collection.children.link(c)
        m = _make_box_mesh("SynthActor_HeadMesh", 0.4, 0.4, 0.4, cz=1.6)
        o = bpy.data.objects.new("SynthActor_Head", m)
        c.objects.link(o)
        bpy.ops.wm.save_as_mainfile(filepath=inter)

        bpy.ops.wm.open_mainfile(filepath=params["base_scene"])
        bpy.ops.wm.save_as_mainfile(filepath=out)
        rel = bpy.path.relpath(inter)
        with bpy.data.libraries.load(rel, link=True, relative=True) as (df, dt):
            dt.collections = ["NestedTakeCol"]
        bpy.context.scene.collection.children.link(dt.collections[0])

    elif kind == "neg_04_local_duplicate":
        head = next(o for o in bpy.data.objects if o.name.startswith("SynthActor_Head"))
        dup = bpy.data.objects.new("SynthActor_Head.001", head.data.copy())
        dup.location = (2.0, 0.0, 0.0)
        bpy.context.scene.collection.objects.link(dup)

    elif kind == "neg_05_missing_library":
        lib = next(l for l in bpy.data.libraries if "synth_actor" in l.filepath.lower())
        lib.filepath = "//assets/characters/synth_actor/MISSING_MASTER.blend"

    elif kind == "neg_06_stale_revision":
        lib = next(l for l in bpy.data.libraries if "synth_actor" in l.filepath.lower())
        lib.filepath = bpy.path.relpath(params["actor_v001"])

    elif kind == "neg_07_broken_driver":
        head = next(o for o in bpy.data.objects if o.name.startswith("SynthActor_Head"))
        drv = head.data.shape_keys.animation_data.drivers[0].driver
        drv.variables[0].targets[0].id = None

    bpy.ops.wm.save_as_mainfile(filepath=out)
"""


def _run(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc


def _blender_cmd(blender: str, helper: Path, subcmd: str, params: dict[str, Any]) -> None:
    _run([blender, "-b", "--factory-startup", "--python", str(helper), "--", subcmd, json.dumps(params)])


def _place(blender: str, scene: Path, reg: Path, asset_id: str, *, override: bool = False, loc=None, inst_name=None, verify_reload: bool = True) -> None:
    cmd = [
        blender, "-b", "--factory-startup", str(scene),
        "--python", str(SCRIPTS_STAGE / "place_asset.py"), "--",
        "--registry", str(reg), "--asset", asset_id,
    ]
    if override:
        cmd.append("--override")
    if loc is not None:
        cmd.extend(["--location", *[str(x) for x in loc]])
    if inst_name is not None:
        cmd.extend(["--instance-name", inst_name])
    if verify_reload:
        cmd.append("--verify-reload")
    _run(cmd)


def _draft(blender: str, scene: Path, out_dir: Path, reg: Path, *, frame: int = 1, locked: bool = False, expect_ok: bool = True) -> subprocess.CompletedProcess:
    cmd = [
        blender, "-b", "--factory-startup", str(scene),
        "--python", str(SCRIPTS_CLIP / "draft.py"), "--",
        str(out_dir), "--percent", "100", "--frames", str(frame),
        "--registry", str(reg),
    ]
    if locked:
        cmd.append("--locked")
    return _run(cmd, check=expect_ok)


def _own(blender: str, scene: Path, reg: Path, *, role: str = "stage", asset_id: str | None = None, expect_ok: bool = True) -> tuple[int, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="own_rep_") as td:
        rep = Path(td) / "own.json"
        cmd = [
            blender, "-b", "--factory-startup", str(scene),
            "--python", str(TOOLS_DIR / "ownership.py"), "--",
            "--registry", str(reg), "--scene-role", role, "--report", str(rep), "--require-pass",
        ]
        if asset_id:
            cmd.extend(["--asset-id", asset_id])
        proc = _run(cmd, check=expect_ok)
        data = json.loads(rep.read_text(encoding="utf-8")) if rep.is_file() else {}
        return proc.returncode, data


def _measure(blender: str, helper: Path, scene: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="meas_") as td:
        oj = Path(td) / "m.json"
        _blender_cmd(blender, helper, "measure_scene", {"scene": str(scene), "out_json": str(oj)})
        return json.loads(oj.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default=os.environ.get("BLENDER") or shutil.which("blender"), required=False)
    parser.add_argument("--out-dir", default=str(Path(tempfile.gettempdir()) / "blender-ownership-proof"))
    args = parser.parse_args()
    if not args.blender:
        raise FileNotFoundError("Pass --blender <path-to-blender>")
    blender = str(Path(args.blender).resolve())
    out_root = Path(args.out_dir).resolve()
    if out_root.exists():
        out_root = out_root / ("run-" + str(os.getpid()))
        if out_root.exists():
            raise FileExistsError(f"Refusing to reuse existing proof output directory: {out_root}")
    proj = out_root / "project"
    src_dir = out_root / "sources"
    proj.mkdir(parents=True)
    src_dir.mkdir(parents=True)
    helper = out_root / "helper.py"
    helper.write_text(_BLENDER_HELPER, encoding="utf-8")

    # Initialize production-registry.json from template
    reg = proj / "production-registry.json"
    shutil.copy2(REPO_ROOT / "templates" / "project" / "production-registry.json", reg)
    reg_data = json.loads(reg.read_text(encoding="utf-8"))
    reg_data["project_name"] = "Synthetic Ownership Proof"
    reg.write_text(json.dumps(reg_data, indent=2) + "\n", encoding="utf-8")

    proof: dict[str, Any] = {"blender": blender, "demos": {}}

    # =========================================================================
    # DEMO 1: BASELINE
    # =========================================================================
    mat_v1 = src_dir / "synth_material_v1.blend"
    _blender_cmd(blender, helper, "create_material", {"out": str(mat_v1), "color": [0.15, 0.35, 0.85, 1.0]})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_material", "--category", "materials",
          "--collection", "SynthMaterial", "--source", str(mat_v1), "--blender", blender])
    mat_active = proj / "assets/materials/synth_material/synth_material_approved.blend"

    prop_v1 = src_dir / "synth_prop_v1.blend"
    _blender_cmd(blender, helper, "create_prop", {"out": str(prop_v1), "height": 0.30})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_prop", "--category", "props",
          "--collection", "SynthProp", "--source", str(prop_v1), "--blender", blender])

    veh_v1 = src_dir / "synth_vehicle_v1.blend"
    _blender_cmd(blender, helper, "create_vehicle", {"out": str(veh_v1), "length": 2.40})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_vehicle", "--category", "vehicles",
          "--collection", "SynthVehicle", "--source", str(veh_v1), "--blender", blender])

    studio_v1 = src_dir / "synth_studio_set_v1.blend"
    _blender_cmd(blender, helper, "create_studio_set", {"out": str(studio_v1)})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_studio_set", "--category", "sets",
          "--collection", "SynthStudioSet", "--source", str(studio_v1), "--blender", blender])

    # Author full set & actor inside their staging folders so relative '//' links to synth_material are valid
    set_work = proj / "assets/sets/synth_set/work_v1.blend"
    set_work.parent.mkdir(parents=True, exist_ok=True)
    _blender_cmd(blender, helper, "create_full_set", {"out": str(set_work), "marker_z": 0.0, "mat_lib": str(mat_active)})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_set", "--category", "sets",
          "--collection", "SynthSet", "--source", str(set_work), "--blender", blender])
    set_work.unlink()

    actor_work = proj / "assets/characters/synth_actor/work_v1.blend"
    actor_work.parent.mkdir(parents=True, exist_ok=True)
    _blender_cmd(blender, helper, "create_actor", {"out": str(actor_work), "nose_y": -0.30, "mat_lib": str(mat_active)})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "register",
          "--registry", str(reg), "--asset-id", "synth_actor", "--category", "characters",
          "--collection", "SynthActor", "--source", str(actor_work), "--blender", blender])
    actor_work.unlink()

    scenes_dir = proj / "scenes"
    scenes_dir.mkdir(parents=True)
    take1 = scenes_dir / "take_01.blend"
    take2 = scenes_dir / "take_02.blend"
    take3 = scenes_dir / "take_03_studio.blend"

    _blender_cmd(blender, helper, "init_stage", {
        "out": str(take1),
        "cameras": [
            {"name": "Cam_Close", "location": [0.35, -1.65, 1.55], "target": [0.0, -0.20, 1.58], "lens": 65.0},
            {"name": "Cam_Wide", "location": [2.2, -4.5, 2.0], "target": [0.0, 0.0, 1.1], "lens": 35.0},
        ],
    })
    _place(blender, take1, reg, "synth_set")
    _place(blender, take1, reg, "synth_actor", override=True, loc=[0.0, 0.0, 0.0])
    _place(blender, take1, reg, "synth_prop", loc=[0.9, -0.4, 0.0], inst_name="Prop_Inst_1")
    _place(blender, take1, reg, "synth_vehicle", loc=[-2.0, 1.8, 0.0], inst_name="Veh_Inst_1")
    _blender_cmd(blender, helper, "animate_take", {"scene": str(take1), "smile": 0.80, "head_rot_z_deg": 10.0})

    _blender_cmd(blender, helper, "init_stage", {
        "out": str(take2),
        "cameras": [
            {"name": "Cam_A", "location": [1.8, -2.5, 1.6], "target": [1.5, 0.0, 1.4], "lens": 50.0},
            {"name": "Cam_B", "location": [0.2, -2.8, 1.7], "target": [1.5, 0.0, 1.4], "lens": 50.0},
        ],
    })
    _place(blender, take2, reg, "synth_set")
    _place(blender, take2, reg, "synth_actor", override=True, loc=[1.5, 0.0, 0.0])
    _blender_cmd(blender, helper, "animate_take", {"scene": str(take2), "smile": 0.25, "head_rot_z_deg": -15.0})

    _blender_cmd(blender, helper, "init_stage", {
        "out": str(take3),
        "cameras": [
            {"name": "Cam_Studio", "location": [0.4, -2.2, 1.55], "target": [0.0, -0.15, 1.45], "lens": 60.0},
        ],
    })
    _place(blender, take3, reg, "synth_studio_set")
    _place(blender, take3, reg, "synth_actor", override=True, loc=[0.0, 0.0, 0.0])
    _blender_cmd(blender, helper, "animate_take", {"scene": str(take3), "smile": 0.50, "head_rot_z_deg": 0.0})

    # Render baseline stills (take1 locked to test Demo 5 locked-footage protection!)
    r_base = proj / "renders" / "baseline"
    _draft(blender, take1, r_base / "take_01", reg, frame=1, locked=True)
    _draft(blender, take2, r_base / "take_02", reg, frame=1)
    _draft(blender, take3, r_base / "take_03_studio", reg, frame=1)
    locked_png = r_base / "take_01" / "f_0001.png"
    locked_sha_before = ownership.file_sha256(locked_png)

    m1_base = _measure(blender, helper, take1)
    m2_base = _measure(blender, helper, take2)
    m3_base = _measure(blender, helper, take3)
    proof["demos"]["demo1_baseline"] = {
        "pass": True,
        "take_01": m1_base,
        "take_02": m2_base,
        "take_03_studio": m3_base,
        "locked_render_sha256": locked_sha_before,
    }

    # =========================================================================
    # DEMO 2: INDEPENDENCE
    # =========================================================================
    _blender_cmd(blender, helper, "animate_take", {"scene": str(take1), "smile": 0.95, "head_rot_z_deg": 22.0})
    _blender_cmd(blender, helper, "animate_take", {"scene": str(take2), "smile": 0.25, "head_rot_z_deg": -15.0, "switch_camera": "Cam_B"})
    m1_ind = _measure(blender, helper, take1)
    m2_ind = _measure(blender, helper, take2)
    m3_ind = _measure(blender, helper, take3)
    actor_master_m = _measure(blender, helper, proj / "assets/characters/synth_actor/synth_actor_approved.blend")

    ind_ok = (
        abs(m1_ind["smile"] - 0.95) < 1e-4
        and abs(m2_ind["smile"] - 0.25) < 1e-4
        and abs(m3_ind["smile"] - 0.50) < 1e-4
        and abs(actor_master_m["smile"] - 0.0) < 1e-4
        and m2_ind["camera"] == "Cam_B"
        and m2_ind["rig_loc"] == m2_base["rig_loc"]
        and abs(m1_ind["neutral_mouth_z_m"] - 1.50) < 1e-4
    )
    proof["demos"]["demo2_independence"] = {
        "pass": ind_ok,
        "take_01_smile_after": m1_ind["smile"],
        "take_02_smile_delta": round(abs(m2_ind["smile"] - m2_base["smile"]), 6),
        "take_03_smile_delta": round(abs(m3_ind["smile"] - m3_base["smile"]), 6),
        "master_smile": actor_master_m["smile"],
        "take_02_camera_switched": m2_ind["camera"],
        "take_02_rig_loc_delta_m": [round(abs(a - b), 6) for a, b in zip(m2_ind["rig_loc"], m2_base["rig_loc"])],
        "neutral_reset_mouth_z_m": m1_ind["neutral_mouth_z_m"],
    }
    if not ind_ok:
        raise RuntimeError("Demo 2 Independence failed: " + json.dumps(proof["demos"]["demo2_independence"]))

    # =========================================================================
    # DEMO 3: PROPAGATION (actor nose +80 mm, prop, vehicle, material, set)
    # =========================================================================
    actor_v2 = proj / "assets/characters/synth_actor/work_v2.blend"
    _blender_cmd(blender, helper, "create_actor", {"out": str(actor_v2), "nose_y": -0.38, "mat_lib": str(mat_active)})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
          "--registry", str(reg), "--asset-id", "synth_actor", "--revision", "v002",
          "--source", str(actor_v2), "--blender", blender, "--verify-dependents"])
    actor_v2.unlink()

    prop_v2 = src_dir / "synth_prop_v2.blend"
    _blender_cmd(blender, helper, "create_prop", {"out": str(prop_v2), "height": 0.40})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
          "--registry", str(reg), "--asset-id", "synth_prop", "--revision", "v002",
          "--source", str(prop_v2), "--blender", blender, "--verify-dependents"])

    veh_v2 = src_dir / "synth_vehicle_v2.blend"
    _blender_cmd(blender, helper, "create_vehicle", {"out": str(veh_v2), "length": 2.80})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
          "--registry", str(reg), "--asset-id", "synth_vehicle", "--revision", "v002",
          "--source", str(veh_v2), "--blender", blender, "--verify-dependents"])

    mat_v2 = src_dir / "synth_material_v2.blend"
    _blender_cmd(blender, helper, "create_material", {"out": str(mat_v2), "color": [0.15, 0.78, 0.25, 1.0]})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
          "--registry", str(reg), "--asset-id", "synth_material", "--revision", "v002",
          "--source", str(mat_v2), "--blender", blender, "--verify-dependents"])

    set_v2 = proj / "assets/sets/synth_set/work_v2.blend"
    _blender_cmd(blender, helper, "create_full_set", {"out": str(set_v2), "marker_z": 0.05, "mat_lib": str(mat_active)})
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
          "--registry", str(reg), "--asset-id", "synth_set", "--revision", "v002",
          "--source", str(set_v2), "--blender", blender, "--verify-dependents"])
    set_v2.unlink()

    # Render matched after-propagation stills
    r_after = proj / "renders" / "after_v002"
    _draft(blender, take1, r_after / "take_01", reg, frame=1)
    _draft(blender, take2, r_after / "take_02", reg, frame=1)
    _draft(blender, take3, r_after / "take_03_studio", reg, frame=1)

    m1_prop = _measure(blender, helper, take1)
    m2_prop = _measure(blender, helper, take2)
    m3_prop = _measure(blender, helper, take3)
    d1_mm = round(abs(m1_prop["nose_y_m"] - m1_base["nose_y_m"]) * 1000.0, 2)
    d2_mm = round(abs(m2_prop["nose_y_m"] - m2_base["nose_y_m"]) * 1000.0, 2)
    d3_mm = round(abs(m3_prop["nose_y_m"] - m3_base["nose_y_m"]) * 1000.0, 2)
    prop_ok = (
        abs(d1_mm - 80.0) < 0.1 and abs(d2_mm - 80.0) < 0.1 and abs(d3_mm - 80.0) < 0.1
        and abs(m1_prop["smile"] - 0.95) < 1e-4
        and abs(m2_prop["smile"] - 0.25) < 1e-4
        and abs(m3_prop["smile"] - 0.50) < 1e-4
        and abs(m1_prop["prop_height_m"] - 0.40) < 1e-4
        and abs(m1_prop["vehicle_length_m"] - 2.80) < 1e-4
        and abs(m1_prop["floor_top_z_m"] - 0.05) < 1e-4
        and m1_prop["material_rgb"][1] > 0.70
    )
    proof["demos"]["demo3_propagation"] = {
        "pass": prop_ok,
        "nose_delta_mm": {"take_01": d1_mm, "take_02": d2_mm, "take_03_studio": d3_mm},
        "preserved_smiles": {"take_01": m1_prop["smile"], "take_02": m2_prop["smile"], "take_03_studio": m3_prop["smile"]},
        "prop_height_m": m1_prop["prop_height_m"],
        "vehicle_length_m": m1_prop["vehicle_length_m"],
        "floor_top_z_m": m1_prop["floor_top_z_m"],
        "material_rgb": m1_prop["material_rgb"],
    }
    if not prop_ok:
        raise RuntimeError("Demo 3 Propagation failed: " + json.dumps(proof["demos"]["demo3_propagation"]))

    # =========================================================================
    # DEMO 4: REJECTION (8 negative fixtures + 2 positive pass cases)
    # =========================================================================
    fix_dir = proj / "scenes" / "fixtures"
    fix_dir.mkdir(parents=True)
    actor_active = proj / "assets/characters/synth_actor/synth_actor_approved.blend"
    actor_v001 = proj / "assets/characters/synth_actor/releases/synth_actor-v001.blend"
    demo4_results: list[dict[str, Any]] = []

    neg_scene_cases = [
        "neg_01_appended_actor",
        "neg_02_localized_head",
        "neg_03_nested_take",
        "neg_04_local_duplicate",
        "neg_05_missing_library",
        "neg_06_stale_revision",
        "neg_07_broken_driver",
    ]
    for kind in neg_scene_cases:
        f_blend = fix_dir / f"{kind}.blend"
        _blender_cmd(blender, helper, "make_neg_fixture", {
            "kind": kind,
            "base_scene": str(take1),
            "out": str(f_blend),
            "actor_active": str(actor_active),
            "actor_v001": str(actor_v001),
            "nested_source": str(fix_dir / "nested_intermediary.blend"),
        })
        own_rc, own_rep = _own(blender, f_blend, reg, expect_ok=False)
        render_out = proj / "renders" / "blocked" / kind
        draft_proc = _draft(blender, f_blend, render_out, reg, frame=1, expect_ok=False)
        wrote_png = render_out.exists() and any(render_out.glob("*.png"))
        ok_case = (own_rc != 0) and (draft_proc.returncode != 0) and (not wrote_png) and len(own_rep.get("failures", [])) > 0
        demo4_results.append({
            "case": kind,
            "expected": "REJECT",
            "pass": ok_case,
            "ownership_exit": own_rc,
            "draft_exit": draft_proc.returncode,
            "wrote_output_png": wrote_png,
            "first_failure": (own_rep.get("failures") or [{}])[0],
        })

    # Embedded duplicate check on asset master (part of neg_04)
    emb_blend = proj / "assets/characters/synth_actor/work_embedded_bad.blend"
    _blender_cmd(blender, helper, "create_actor", {"out": str(emb_blend), "nose_y": -0.38, "embed_prop_duplicate": True})
    emb_proc = _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
                     "--registry", str(reg), "--asset-id", "synth_actor", "--revision", "v003",
                     "--source", str(emb_blend), "--blender", blender], check=False)
    emb_blend.unlink()
    demo4_results.append({
        "case": "neg_04b_embedded_duplicate_in_master",
        "expected": "REJECT",
        "pass": emb_proc.returncode == 2,
        "promote_exit": emb_proc.returncode,
    })

    # neg_08_incompatible_rig: renamed Head bone + dropped Smile slider -> blocks promote.py (exit 3)
    incompat_blend = proj / "assets/characters/synth_actor/work_incompat.blend"
    _blender_cmd(blender, helper, "create_actor", {
        "out": str(incompat_blend), "nose_y": -0.38,
        "head_bone_name": "Head_Renamed", "drop_smile_prop": True,
    })
    inc_proc = _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "promote",
                     "--registry", str(reg), "--asset-id", "synth_actor", "--revision", "v003",
                     "--source", str(incompat_blend), "--blender", blender], check=False)
    incompat_blend.unlink()
    inc_json = json.loads(inc_proc.stdout) if inc_proc.stdout.strip().startswith("{") else {}
    demo4_results.append({
        "case": "neg_08_incompatible_rig",
        "expected": "REJECT",
        "pass": inc_proc.returncode == 3 and inc_json.get("blocked") is True,
        "promote_exit": inc_proc.returncode,
        "migration_issues": inc_json.get("migration_report", {}).get("issues", []),
    })

    # pos_01_second_linked_instance: legitimate 2nd overridden instance of SynthActor
    pos1_blend = scenes_dir / "pos_01_second_linked_instance.blend"
    shutil.copy2(take3, pos1_blend)
    _place(blender, pos1_blend, reg, "synth_actor", override=True, loc=[1.2, 0.2, 0.0], verify_reload=True)
    p1_rc, p1_rep = _own(blender, pos1_blend, reg, expect_ok=False)
    p1_draft = _draft(blender, pos1_blend, proj / "renders" / "positive" / "pos_01", reg, frame=1, expect_ok=False)
    demo4_results.append({
        "case": "pos_01_second_linked_instance",
        "expected": "PASS",
        "pass": p1_rc == 0 and p1_draft.returncode == 0,
        "ownership_exit": p1_rc,
        "draft_exit": p1_draft.returncode,
    })

    # pos_02_permitted_override: take_01 with local animation + Smile slider override
    p2_rc, _ = _own(blender, take1, reg, expect_ok=False)
    p2_draft = _draft(blender, take1, proj / "renders" / "positive" / "pos_02", reg, frame=1, expect_ok=False)
    demo4_results.append({
        "case": "pos_02_permitted_override",
        "expected": "PASS",
        "pass": p2_rc == 0 and p2_draft.returncode == 0,
        "ownership_exit": p2_rc,
        "draft_exit": p2_draft.returncode,
    })

    # Remove temporary fixtures before Demo 5 relocation test
    shutil.rmtree(fix_dir)
    if pos1_blend.exists():
        pos1_blend.unlink()
    # The temporary scene is removed, so remove its dependency record as well.
    with ownership.registry_lock(reg):
        reg_file, reg_data = ownership.load_registry(reg)
        if reg_data.get("scenes", {}).pop(ownership._rel_posix(pos1_blend, proj), None) is not None:
            ownership.save_registry(reg_file, reg_data)
    demo4_all_ok = all(r["pass"] for r in demo4_results)
    proof["demos"]["demo4_rejection"] = {"pass": demo4_all_ok, "cases": demo4_results}
    if not demo4_all_ok:
        raise RuntimeError("Demo 4 Rejection had failures: " + json.dumps(demo4_results, indent=2))

    # =========================================================================
    # DEMO 5: RECOVERY, RELOCATION & STALE FOOTAGE
    # =========================================================================
    reg_after_v2 = json.loads(reg.read_text(encoding="utf-8"))
    stale_after_v2 = [r["output_path"] for r in reg_after_v2["renders"] if r.get("stale")]
    locked_sha_after_v2 = ownership.file_sha256(locked_png)

    # Roll back synth_actor v002 -> v001
    _run([sys.executable, "-B", str(SCRIPTS_ASSET / "promote.py"), "rollback",
          "--registry", str(reg), "--asset-id", "synth_actor", "--revision", "v001",
          "--blender", blender, "--verify-dependents"])
    m1_rb = _measure(blender, helper, take1)
    rb_delta_mm = round(abs(m1_rb["nose_y_m"] - m1_base["nose_y_m"]) * 1000.0, 2)

    # Relocate ENTIRE project to a new directory and verify all '//' links pass
    reloc_proj = out_root / "relocated_project"
    shutil.copytree(proj, reloc_proj)
    reloc_reg = reloc_proj / "production-registry.json"
    reloc_results = {}
    for sname in ("take_01.blend", "take_02.blend", "take_03_studio.blend"):
        rc, _ = _own(blender, reloc_proj / "scenes" / sname, reloc_reg, expect_ok=False)
        reloc_results[sname] = (rc == 0)

    # Verify trial_copy sibling fix preserves relative '//' links and passes ownership!
    tc_work = trial_copy.prepare(reloc_proj / "scenes" / "take_01.blend")
    tc_cmd = [
        blender, "-b", "--factory-startup", str(tc_work), "--python-expr",
        f"import sys; sys.path.insert(0, r'{SCRIPTS_MOTION}'); import trial_copy; trial_copy.check(r'{tc_work}'); print('TRIAL_COPY_OK')",
    ]
    tc_proc = _run(tc_cmd, check=False)
    trial_ok = tc_proc.returncode == 0 and "TRIAL_COPY_OK" in tc_proc.stdout

    demo5_ok = (
        len(stale_after_v2) >= 3
        and locked_sha_before == locked_sha_after_v2
        and rb_delta_mm == 0.0
        and all(reloc_results.values())
        and trial_ok
    )
    proof["demos"]["demo5_recovery_relocation_stale"] = {
        "pass": demo5_ok,
        "stale_renders_flagged_after_v002": stale_after_v2,
        "locked_render_untouched": locked_sha_before == locked_sha_after_v2,
        "rollback_nose_delta_from_baseline_mm": rb_delta_mm,
        "relocation_ownership_pass": reloc_results,
        "trial_copy_relative_links_pass": trial_ok,
    }
    if not demo5_ok:
        raise RuntimeError("Demo 5 failed: " + json.dumps(proof["demos"]["demo5_recovery_relocation_stale"], indent=2))

    proof["all_demos_pass"] = True
    report_path = out_root / "proof_report.json"
    report_path.write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print("ALL_5_DEMOS_PASSED")
    print(json.dumps(proof, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
