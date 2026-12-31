"""Reusable Blender 5.2+ Geometry Nodes builders for BlenderBot asset and set masters.

Supports three instanced, non-destructive distribution modes:
  - surface-scatter:  Poisson-disk point scatter on a host mesh surface
  - grid-array:       Parametric X/Y grid of instances
  - curve-distribute: Instances distributed along a host curve by count or spacing length

All builders keep outputs as unrealized instances (never inserting Realize Instances),
expose clean modifier controls via Blender 5.2's modifier.properties.inputs API,
and support deterministic seeds, hero/camera exclusion zones, and optional camera culling.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

import bpy


def _set_mod_input(mod: bpy.types.Modifier, sock: Any, value: Any) -> None:
    """Set a Geometry Nodes modifier input using Blender 5.2's modifier.properties.inputs API."""
    if value is None:
        return
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        grp = mod.properties.inputs.get(sock.identifier)
        if grp is not None:
            grp["value"] = value
            return
    mod[sock.identifier] = value


def _new_socket(
    ng: bpy.types.NodeTree,
    name: str,
    socket_type: str,
    *,
    in_out: str = "INPUT",
    default: Any = None,
    min_value: Any = None,
    max_value: Any = None,
) -> Any:
    sock = ng.interface.new_socket(name, in_out=in_out, socket_type=socket_type)
    if default is not None and hasattr(sock, "default_value"):
        sock.default_value = default
    if min_value is not None and hasattr(sock, "min_value"):
        sock.min_value = min_value
    if max_value is not None and hasattr(sock, "max_value"):
        sock.max_value = max_value
    return sock


def _resolve_source(
    source_collection: str | None,
    source_object: str | None,
) -> tuple[bpy.types.Collection | None, bpy.types.Object | None]:
    if bool(source_collection) == bool(source_object):
        raise ValueError("Specify exactly one of --source-collection or --source-object.")
    if source_collection:
        matches = [c for c in bpy.data.collections if c.name == source_collection]
        linked = [c for c in matches if c.library is not None]
        col = linked[0] if linked else (matches[0] if matches else None)
        if col is None:
            raise ValueError(f"Source collection '{source_collection}' not found in bpy.data.collections.")
        return col, None
    matches = [o for o in bpy.data.objects if o.name == source_object]
    linked = [o for o in matches if o.library is not None]
    obj = linked[0] if linked else (matches[0] if matches else None)
    if obj is None:
        raise ValueError(f"Source object '{source_object}' not found in bpy.data.objects.")
    return None, obj


def _build_source_node(
    ng: bpy.types.NodeTree,
    group_in: bpy.types.Node,
    col_sock: Any | None,
    obj_sock: Any | None,
    *,
    pick_children: bool = False,
) -> tuple[Any, bool]:
    if col_sock is not None:
        node = ng.nodes.new("GeometryNodeCollectionInfo")
        node.location = (-200, -260)
        node.transform_space = "ORIGINAL"
        node.inputs["Separate Children"].default_value = bool(pick_children)
        node.inputs["Reset Children"].default_value = bool(pick_children)
        ng.links.new(group_in.outputs[col_sock.name], node.inputs["Collection"])
        return node.outputs["Instances"], bool(pick_children)
    node = ng.nodes.new("GeometryNodeObjectInfo")
    node.location = (-200, -260)
    node.transform_space = "ORIGINAL"
    node.inputs["As Instance"].default_value = True
    ng.links.new(group_in.outputs[obj_sock.name], node.inputs["Object"])
    return node.outputs["Geometry"], False


def _wire_exclusion_and_cull(
    ng: bpy.types.NodeTree,
    points_out: Any,
    group_in: bpy.types.Node,
    excluder_sock: Any,
    exclude_radius_sock: Any,
    cam_cull_sock: Any,
    cam_obj_sock: Any,
    cull_dist_sock: Any,
) -> Any:
    current = points_out
    pos = ng.nodes.new("GeometryNodeInputPosition")
    pos.location = (-500, -60)

    ex_info = ng.nodes.new("GeometryNodeObjectInfo")
    ex_info.location = (-500, -220)
    ex_info.transform_space = "RELATIVE"
    ng.links.new(group_in.outputs[excluder_sock.name], ex_info.inputs["Object"])

    ex_dist = ng.nodes.new("ShaderNodeVectorMath")
    ex_dist.location = (-320, -140)
    ex_dist.operation = "DISTANCE"
    ng.links.new(pos.outputs["Position"], ex_dist.inputs[0])
    ng.links.new(ex_info.outputs["Location"], ex_dist.inputs[1])

    ex_cmp = ng.nodes.new("FunctionNodeCompare")
    ex_cmp.location = (-160, -120)
    ex_cmp.data_type = "FLOAT"
    ex_cmp.operation = "LESS_THAN"
    ng.links.new(ex_dist.outputs["Value"], ex_cmp.inputs["A"])
    ng.links.new(group_in.outputs[exclude_radius_sock.name], ex_cmp.inputs["B"])

    ex_pos_radius = ng.nodes.new("FunctionNodeCompare")
    ex_pos_radius.location = (-160, -280)
    ex_pos_radius.data_type = "FLOAT"
    ex_pos_radius.operation = "GREATER_THAN"
    ng.links.new(group_in.outputs[exclude_radius_sock.name], ex_pos_radius.inputs["A"])
    ex_pos_radius.inputs["B"].default_value = 0.0

    ex_and = ng.nodes.new("FunctionNodeBooleanMath")
    ex_and.location = (0, -160)
    ex_and.operation = "AND"
    ng.links.new(ex_cmp.outputs["Result"], ex_and.inputs[0])
    ng.links.new(ex_pos_radius.outputs["Result"], ex_and.inputs[1])

    del_ex = ng.nodes.new("GeometryNodeDeleteGeometry")
    del_ex.location = (160, 100)
    del_ex.domain = "POINT"
    ng.links.new(current, del_ex.inputs["Geometry"])
    ng.links.new(ex_and.outputs["Boolean"], del_ex.inputs["Selection"])
    current = del_ex.outputs["Geometry"]

    cam_info = ng.nodes.new("GeometryNodeObjectInfo")
    cam_info.location = (-500, -460)
    cam_info.transform_space = "RELATIVE"
    ng.links.new(group_in.outputs[cam_obj_sock.name], cam_info.inputs["Object"])

    cam_dist = ng.nodes.new("ShaderNodeVectorMath")
    cam_dist.location = (-320, -460)
    cam_dist.operation = "DISTANCE"
    ng.links.new(pos.outputs["Position"], cam_dist.inputs[0])
    ng.links.new(cam_info.outputs["Location"], cam_dist.inputs[1])

    cam_far = ng.nodes.new("FunctionNodeCompare")
    cam_far.location = (-160, -460)
    cam_far.data_type = "FLOAT"
    cam_far.operation = "GREATER_THAN"
    ng.links.new(cam_dist.outputs["Value"], cam_far.inputs["A"])
    ng.links.new(group_in.outputs[cull_dist_sock.name], cam_far.inputs["B"])

    cam_pos_dist = ng.nodes.new("FunctionNodeCompare")
    cam_pos_dist.location = (-160, -620)
    cam_pos_dist.data_type = "FLOAT"
    cam_pos_dist.operation = "GREATER_THAN"
    ng.links.new(group_in.outputs[cull_dist_sock.name], cam_pos_dist.inputs["A"])
    cam_pos_dist.inputs["B"].default_value = 0.0

    cam_and1 = ng.nodes.new("FunctionNodeBooleanMath")
    cam_and1.location = (0, -460)
    cam_and1.operation = "AND"
    ng.links.new(group_in.outputs[cam_cull_sock.name], cam_and1.inputs[0])
    ng.links.new(cam_far.outputs["Result"], cam_and1.inputs[1])

    cam_and2 = ng.nodes.new("FunctionNodeBooleanMath")
    cam_and2.location = (160, -460)
    cam_and2.operation = "AND"
    ng.links.new(cam_and1.outputs["Boolean"], cam_and2.inputs[0])
    ng.links.new(cam_pos_dist.outputs["Result"], cam_and2.inputs[1])

    del_cam = ng.nodes.new("GeometryNodeDeleteGeometry")
    del_cam.location = (340, 100)
    del_cam.domain = "POINT"
    ng.links.new(current, del_cam.inputs["Geometry"])
    ng.links.new(cam_and2.outputs["Boolean"], del_cam.inputs["Selection"])
    return del_cam.outputs["Geometry"]


def _wire_instancing(
    ng: bpy.types.NodeTree,
    points_out: Any,
    source_geo_out: Any,
    pick_instance: bool,
    group_in: bpy.types.Node,
    seed_sock: Any,
    scale_min_sock: Any,
    scale_max_sock: Any,
    rot_z_sock: Any,
    base_rotation_out: Any | None = None,
) -> Any:
    inst = ng.nodes.new("GeometryNodeInstanceOnPoints")
    inst.location = (620, 120)
    ng.links.new(points_out, inst.inputs["Points"])
    ng.links.new(source_geo_out, inst.inputs["Instance"])
    inst.inputs["Pick Instance"].default_value = pick_instance

    rand_scale = ng.nodes.new("FunctionNodeRandomValue")
    rand_scale.location = (340, -160)
    rand_scale.data_type = "FLOAT"
    ng.links.new(group_in.outputs[scale_min_sock.name], rand_scale.inputs["Min"])
    ng.links.new(group_in.outputs[scale_max_sock.name], rand_scale.inputs["Max"])
    ng.links.new(group_in.outputs[seed_sock.name], rand_scale.inputs["Seed"])

    comb_scale = ng.nodes.new("ShaderNodeCombineXYZ")
    comb_scale.location = (490, -160)
    for axis in ("X", "Y", "Z"):
        ng.links.new(rand_scale.outputs["Value"], comb_scale.inputs[axis])
    ng.links.new(comb_scale.outputs["Vector"], inst.inputs["Scale"])

    deg_to_rad = ng.nodes.new("ShaderNodeMath")
    deg_to_rad.location = (180, -340)
    deg_to_rad.operation = "RADIANS"
    ng.links.new(group_in.outputs[rot_z_sock.name], deg_to_rad.inputs[0])

    neg_rad = ng.nodes.new("ShaderNodeMath")
    neg_rad.location = (300, -380)
    neg_rad.operation = "MULTIPLY"
    ng.links.new(deg_to_rad.outputs["Value"], neg_rad.inputs[0])
    neg_rad.inputs[1].default_value = -1.0

    seed_rot = ng.nodes.new("ShaderNodeMath")
    seed_rot.location = (300, -520)
    seed_rot.operation = "ADD"
    ng.links.new(group_in.outputs[seed_sock.name], seed_rot.inputs[0])
    seed_rot.inputs[1].default_value = 17.0

    rand_rot = ng.nodes.new("FunctionNodeRandomValue")
    rand_rot.location = (440, -360)
    rand_rot.data_type = "FLOAT"
    ng.links.new(neg_rad.outputs["Value"], rand_rot.inputs["Min"])
    ng.links.new(deg_to_rad.outputs["Value"], rand_rot.inputs["Max"])
    ng.links.new(seed_rot.outputs["Value"], rand_rot.inputs["Seed"])

    comb_rot = ng.nodes.new("ShaderNodeCombineXYZ")
    comb_rot.location = (560, -360)
    ng.links.new(rand_rot.outputs["Value"], comb_rot.inputs["Z"])

    if base_rotation_out is not None:
        rot_combine = ng.nodes.new("FunctionNodeRotateRotation")
        rot_combine.location = (620, -240)
        rot_combine.rotation_space = "LOCAL"
        ng.links.new(base_rotation_out, rot_combine.inputs["Rotation"])
        ng.links.new(comb_rot.outputs["Vector"], rot_combine.inputs["Rotate By"])
        ng.links.new(rot_combine.outputs["Rotation"], inst.inputs["Rotation"])
    else:
        ng.links.new(comb_rot.outputs["Vector"], inst.inputs["Rotation"])

    return inst.outputs["Instances"]


def build_modifier(
    *,
    mode: str,
    host_object: str,
    source_collection: str | None = None,
    source_object: str | None = None,
    modifier_name: str | None = None,
    node_group_name: str | None = None,
    seed: int = 42,
    density: float = 1.0,
    distance_min: float = 0.25,
    count_x: int = 3,
    count_y: int = 3,
    spacing_x: float = 1.0,
    spacing_y: float = 1.0,
    curve_mode: str = "count",
    count: int = 8,
    length: float = 1.0,
    scale_min: float = 1.0,
    scale_max: float = 1.0,
    rot_z_jitter: float = 0.0,
    exclude_object: str | None = None,
    exclude_radius: float = 0.0,
    camera_cull: bool = False,
    camera_object: str | None = None,
    cull_distance: float = 50.0,
    keep_host_geometry: bool = True,
    pick_children: bool = False,
) -> dict[str, Any]:
    if mode not in ("surface-scatter", "grid-array", "curve-distribute"):
        raise ValueError(f"Unsupported mode: {mode}")

    host = bpy.data.objects.get(host_object)
    if host is None:
        raise ValueError(f"Host object '{host_object}' not found.")
    if mode == "surface-scatter" and host.type != "MESH":
        raise ValueError(f"surface-scatter requires a MESH host object (got {host.type}).")
    if mode == "curve-distribute" and host.type != "CURVE":
        raise ValueError(f"curve-distribute requires a CURVE host object (got {host.type}).")

    src_col, src_obj = _resolve_source(source_collection, source_object)
    ex_obj = bpy.data.objects.get(exclude_object) if exclude_object else None
    if exclude_object and ex_obj is None:
        raise ValueError(f"Exclude object '{exclude_object}' not found.")
    cam_obj = bpy.data.objects.get(camera_object) if camera_object else (
        bpy.context.scene.camera if bpy.context.scene else None
    )
    if camera_object and cam_obj is None:
        raise ValueError(f"Camera object '{camera_object}' not found.")
    if camera_cull and cam_obj is None:
        raise ValueError("--camera-cull requires --camera-object or an active scene camera.")

    mod_name = modifier_name or f"GN_{mode.replace('-', '_')}"
    ng_name = node_group_name or f"BlenderBot_{mode.replace('-', '_')}_{host.name}"

    existing_mod = host.modifiers.get(mod_name)
    if existing_mod is not None:
        host.modifiers.remove(existing_mod)
    existing_ng = bpy.data.node_groups.get(ng_name)
    if existing_ng is not None and existing_ng.users == 0:
        bpy.data.node_groups.remove(existing_ng)

    ng = bpy.data.node_groups.new(ng_name, "GeometryNodeTree")
    mod = host.modifiers.new(mod_name, "NODES")
    mod.node_group = ng

    _new_socket(ng, "Geometry", "NodeSocketGeometry", in_out="INPUT")
    _new_socket(ng, "Geometry", "NodeSocketGeometry", in_out="OUTPUT")

    col_sock = _new_socket(ng, "Source Collection", "NodeSocketCollection") if src_col else None
    obj_sock = _new_socket(ng, "Source Object", "NodeSocketObject") if src_obj else None

    mode_socks: dict[str, Any] = {}
    if mode == "surface-scatter":
        mode_socks["density"] = _new_socket(ng, "Density", "NodeSocketFloat", default=density, min_value=0.0)
        mode_socks["distance_min"] = _new_socket(ng, "Distance Min", "NodeSocketFloat", default=distance_min, min_value=0.0)
        mode_socks["keep_host"] = _new_socket(ng, "Keep Host Geometry", "NodeSocketBool", default=keep_host_geometry)
    elif mode == "grid-array":
        mode_socks["count_x"] = _new_socket(ng, "Count X", "NodeSocketInt", default=max(1, count_x), min_value=1)
        mode_socks["count_y"] = _new_socket(ng, "Count Y", "NodeSocketInt", default=max(1, count_y), min_value=1)
        mode_socks["spacing_x"] = _new_socket(ng, "Spacing X", "NodeSocketFloat", default=spacing_x, min_value=0.0)
        mode_socks["spacing_y"] = _new_socket(ng, "Spacing Y", "NodeSocketFloat", default=spacing_y, min_value=0.0)
    elif mode == "curve-distribute":
        if curve_mode == "length":
            mode_socks["length"] = _new_socket(ng, "Length", "NodeSocketFloat", default=max(0.01, length), min_value=0.001)
        else:
            mode_socks["count"] = _new_socket(ng, "Count", "NodeSocketInt", default=max(1, count), min_value=1)
        mode_socks["keep_host"] = _new_socket(ng, "Keep Host Curve", "NodeSocketBool", default=keep_host_geometry)

    seed_sock = _new_socket(ng, "Seed", "NodeSocketInt", default=seed)
    scale_min_sock = _new_socket(ng, "Scale Min", "NodeSocketFloat", default=scale_min, min_value=0.001)
    scale_max_sock = _new_socket(ng, "Scale Max", "NodeSocketFloat", default=scale_max, min_value=0.001)
    rot_z_sock = _new_socket(ng, "Rotation Z Jitter", "NodeSocketFloat", default=rot_z_jitter, min_value=0.0, max_value=360.0)
    excluder_sock = _new_socket(ng, "Excluder", "NodeSocketObject")
    exclude_radius_sock = _new_socket(ng, "Exclude Radius", "NodeSocketFloat", default=exclude_radius, min_value=0.0)
    cam_cull_sock = _new_socket(ng, "Camera Cull", "NodeSocketBool", default=camera_cull)
    cam_obj_sock = _new_socket(ng, "Camera", "NodeSocketObject")
    cull_dist_sock = _new_socket(ng, "Cull Distance", "NodeSocketFloat", default=cull_distance, min_value=0.0)

    group_in = ng.nodes.new("NodeGroupInput")
    group_in.location = (-860, 0)
    group_out = ng.nodes.new("NodeGroupOutput")
    group_out.location = (1060, 120)

    base_rot_out = None
    if mode == "surface-scatter":
        dist = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
        dist.location = (-500, 160)
        dist.distribute_method = "POISSON"
        ng.links.new(group_in.outputs["Geometry"], dist.inputs["Mesh"])
        ng.links.new(group_in.outputs["Distance Min"], dist.inputs["Distance Min"])
        ng.links.new(group_in.outputs["Density"], dist.inputs["Density Max"])
        ng.links.new(group_in.outputs["Seed"], dist.inputs["Seed"])
        points_out = dist.outputs["Points"]
    elif mode == "grid-array":
        sub_x = ng.nodes.new("ShaderNodeMath")
        sub_x.location = (-660, 260)
        sub_x.operation = "SUBTRACT"
        ng.links.new(group_in.outputs["Count X"], sub_x.inputs[0])
        sub_x.inputs[1].default_value = 1.0
        mul_x = ng.nodes.new("ShaderNodeMath")
        mul_x.location = (-500, 260)
        mul_x.operation = "MULTIPLY"
        ng.links.new(sub_x.outputs["Value"], mul_x.inputs[0])
        ng.links.new(group_in.outputs["Spacing X"], mul_x.inputs[1])

        sub_y = ng.nodes.new("ShaderNodeMath")
        sub_y.location = (-660, 100)
        sub_y.operation = "SUBTRACT"
        ng.links.new(group_in.outputs["Count Y"], sub_y.inputs[0])
        sub_y.inputs[1].default_value = 1.0
        mul_y = ng.nodes.new("ShaderNodeMath")
        mul_y.location = (-500, 100)
        mul_y.operation = "MULTIPLY"
        ng.links.new(sub_y.outputs["Value"], mul_y.inputs[0])
        ng.links.new(group_in.outputs["Spacing Y"], mul_y.inputs[1])

        grid = ng.nodes.new("GeometryNodeMeshGrid")
        grid.location = (-320, 180)
        ng.links.new(mul_x.outputs["Value"], grid.inputs["Size X"])
        ng.links.new(mul_y.outputs["Value"], grid.inputs["Size Y"])
        ng.links.new(group_in.outputs["Count X"], grid.inputs["Vertices X"])
        ng.links.new(group_in.outputs["Count Y"], grid.inputs["Vertices Y"])
        points_out = grid.outputs["Mesh"]
    else:
        c2p = ng.nodes.new("GeometryNodeCurveToPoints")
        c2p.location = (-500, 160)
        c2p.mode = "LENGTH" if curve_mode == "length" else "COUNT"
        ng.links.new(group_in.outputs["Geometry"], c2p.inputs["Curve"])
        if curve_mode == "length":
            ng.links.new(group_in.outputs["Length"], c2p.inputs["Length"])
        else:
            ng.links.new(group_in.outputs["Count"], c2p.inputs["Count"])
        points_out = c2p.outputs["Points"]
        base_rot_out = c2p.outputs["Rotation"]

    filtered_points = _wire_exclusion_and_cull(
        ng,
        points_out,
        group_in,
        excluder_sock,
        exclude_radius_sock,
        cam_cull_sock,
        cam_obj_sock,
        cull_dist_sock,
    )
    source_geo_out, pick_instance = _build_source_node(ng, group_in, col_sock, obj_sock, pick_children=pick_children)
    inst_out = _wire_instancing(
        ng,
        filtered_points,
        source_geo_out,
        pick_instance,
        group_in,
        seed_sock,
        scale_min_sock,
        scale_max_sock,
        rot_z_sock,
        base_rotation_out=base_rot_out,
    )

    if mode in ("surface-scatter", "curve-distribute"):
        keep_name = "Keep Host Geometry" if mode == "surface-scatter" else "Keep Host Curve"
        join = ng.nodes.new("GeometryNodeJoinGeometry")
        join.location = (820, 220)
        ng.links.new(group_in.outputs["Geometry"], join.inputs["Geometry"])
        ng.links.new(inst_out, join.inputs["Geometry"])

        sw = ng.nodes.new("GeometryNodeSwitch")
        sw.location = (940, 120)
        sw.input_type = "GEOMETRY"
        ng.links.new(group_in.outputs[keep_name], sw.inputs["Switch"])
        ng.links.new(inst_out, sw.inputs["False"])
        ng.links.new(join.outputs["Geometry"], sw.inputs["True"])
        ng.links.new(sw.outputs["Output"], group_out.inputs["Geometry"])
    else:
        ng.links.new(inst_out, group_out.inputs["Geometry"])

    if col_sock is not None:
        _set_mod_input(mod, col_sock, src_col)
    if obj_sock is not None:
        _set_mod_input(mod, obj_sock, src_obj)
    if mode == "surface-scatter":
        _set_mod_input(mod, mode_socks["density"], float(density))
        _set_mod_input(mod, mode_socks["distance_min"], float(distance_min))
        _set_mod_input(mod, mode_socks["keep_host"], bool(keep_host_geometry))
    elif mode == "grid-array":
        _set_mod_input(mod, mode_socks["count_x"], max(1, int(count_x)))
        _set_mod_input(mod, mode_socks["count_y"], max(1, int(count_y)))
        _set_mod_input(mod, mode_socks["spacing_x"], float(spacing_x))
        _set_mod_input(mod, mode_socks["spacing_y"], float(spacing_y))
    elif mode == "curve-distribute":
        if curve_mode == "length":
            _set_mod_input(mod, mode_socks["length"], float(length))
        else:
            _set_mod_input(mod, mode_socks["count"], max(1, int(count)))
        _set_mod_input(mod, mode_socks["keep_host"], bool(keep_host_geometry))

    _set_mod_input(mod, seed_sock, int(seed))
    _set_mod_input(mod, scale_min_sock, float(scale_min))
    _set_mod_input(mod, scale_max_sock, float(scale_max))
    _set_mod_input(mod, rot_z_sock, float(rot_z_jitter))
    if ex_obj is not None:
        _set_mod_input(mod, excluder_sock, ex_obj)
    _set_mod_input(mod, exclude_radius_sock, float(exclude_radius))
    _set_mod_input(mod, cam_cull_sock, bool(camera_cull))
    if cam_obj is not None:
        _set_mod_input(mod, cam_obj_sock, cam_obj)
    _set_mod_input(mod, cull_dist_sock, float(cull_distance))

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    inst_count = sum(
        1
        for inst in dg.object_instances
        if inst.is_instance and inst.parent is not None and inst.parent.original == host.original
    )

    return {
        "ok": True,
        "mode": mode,
        "host_object": host.name,
        "modifier_name": mod.name,
        "node_group": ng.name,
        "source": src_col.name if src_col else src_obj.name,
        "source_is_linked": bool((src_col and src_col.library) or (src_obj and src_obj.library)),
        "instance_count": inst_count,
        "realize_instances": False,
        "exposed_inputs": [
            {"name": s.name, "identifier": s.identifier, "socket_type": s.socket_type}
            for s in ng.interface.items_tree
            if getattr(s, "item_type", "") == "SOCKET"
            and s.in_out == "INPUT"
            and s.socket_type != "NodeSocketGeometry"
        ],
    }


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", required=True, choices=("surface-scatter", "grid-array", "curve-distribute"))
    p.add_argument("--host-object", required=True, help="Mesh or curve host object inside the set/asset master")
    p.add_argument("--source-collection", help="Linked approved source collection name")
    p.add_argument("--source-object", help="Linked approved source object name")
    p.add_argument("--modifier-name", help="Modifier name (default: GN_<mode>)")
    p.add_argument("--node-group-name", help="Node group name")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--density", type=float, default=1.0, help="surface-scatter density")
    p.add_argument("--distance-min", type=float, default=0.25, help="surface-scatter Poisson min distance")
    p.add_argument("--count-x", type=int, default=3, help="grid-array X count")
    p.add_argument("--count-y", type=int, default=3, help="grid-array Y count")
    p.add_argument("--spacing-x", type=float, default=1.0, help="grid-array X spacing")
    p.add_argument("--spacing-y", type=float, default=1.0, help="grid-array Y spacing")
    p.add_argument("--curve-mode", choices=("count", "length"), default="count")
    p.add_argument("--count", type=int, default=8, help="curve-distribute point count")
    p.add_argument("--length", type=float, default=1.0, help="curve-distribute spacing length")
    p.add_argument("--scale-min", type=float, default=1.0)
    p.add_argument("--scale-max", type=float, default=1.0)
    p.add_argument("--rot-z-jitter", type=float, default=0.0, help="Random Z rotation +/- degrees")
    p.add_argument("--exclude-object", help="Optional hero/camera exclusion helper object")
    p.add_argument("--exclude-radius", type=float, default=0.0, help="Exclusion radius around --exclude-object")
    p.add_argument("--camera-cull", action="store_true", help="Enable camera distance culling")
    p.add_argument("--camera-object", help="Camera object for distance culling (default: scene active camera)")
    p.add_argument("--cull-distance", type=float, default=50.0, help="Camera culling max distance")
    p.add_argument("--hide-host-geometry", action="store_true", help="Output instances only without keeping host mesh/curve")
    p.add_argument("--pick-children", action="store_true", help="For variation-pack collections, pick one separated child per point instead of instancing the whole assembled collection")
    p.add_argument("--save", action="store_true", help="Save the .blend file after building the modifier")
    return p.parse_args(argv)


def main() -> int:
    args = parse_args()
    result = build_modifier(
        mode=args.mode,
        host_object=args.host_object,
        source_collection=args.source_collection,
        source_object=args.source_object,
        modifier_name=args.modifier_name,
        node_group_name=args.node_group_name,
        seed=args.seed,
        density=args.density,
        distance_min=args.distance_min,
        count_x=args.count_x,
        count_y=args.count_y,
        spacing_x=args.spacing_x,
        spacing_y=args.spacing_y,
        curve_mode=args.curve_mode,
        count=args.count,
        length=args.length,
        scale_min=args.scale_min,
        scale_max=args.scale_max,
        rot_z_jitter=args.rot_z_jitter,
        exclude_object=args.exclude_object,
        exclude_radius=args.exclude_radius,
        camera_cull=args.camera_cull,
        camera_object=args.camera_object,
        cull_distance=args.cull_distance,
        keep_host_geometry=not args.hide_host_geometry,
        pick_children=args.pick_children,
    )
    if args.save:
        if not bpy.data.filepath:
            raise RuntimeError("Cannot --save an unsaved .blend file.")
        res = bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
        if res != {"FINISHED"}:
            raise RuntimeError(f"Failed to save {bpy.data.filepath}")
        result["saved"] = bpy.data.filepath
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"build_geometry_nodes error: {exc}")
