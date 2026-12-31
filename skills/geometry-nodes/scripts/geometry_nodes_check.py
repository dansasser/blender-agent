"""Compact Geometry Nodes audit for BlenderBot asset, set, and stage scenes.

Reports exposed controls, source datablocks, live instance counts, realized geometry
documentation, and warnings on suspected repeated manual linking.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import bpy


def _find_tools_dir(start: Path) -> Path:
    here = start.resolve()
    for parent in (here, *here.parents):
        if (parent / "tools" / "ownership.py").is_file():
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
                    continue
    env = os.environ.get("BLENDER_AGENT_ROOT")
    if env and (Path(env) / "tools" / "ownership.py").is_file():
        return Path(env) / "tools"
    raise ModuleNotFoundError("Could not locate tools/ownership.py")


TOOLS_DIR = _find_tools_dir(Path(__file__).resolve().parent)
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import ownership  # noqa: E402


def _serialize_input_value(val: Any) -> Any:
    if val is None or isinstance(val, (bool, int, float, str)):
        return val
    if hasattr(val, "name"):
        lib = getattr(val, "library", None)
        return {
            "datablock": val.name,
            "type": type(val).__name__,
            "library": lib.filepath if lib else None,
        }
    if hasattr(val, "__len__"):
        try:
            return [round(float(x), 4) for x in val]
        except (TypeError, ValueError):
            return str(val)
    return str(val)


def _read_mod_input(mod: bpy.types.Modifier, sock: Any) -> Any:
    if hasattr(mod, "properties") and hasattr(mod.properties, "inputs"):
        grp = mod.properties.inputs.get(sock.identifier)
        if grp is not None and "value" in grp:
            return grp["value"]
    return mod.get(sock.identifier)


def audit_geometry_nodes(
    *,
    registry_path: str | Path | None = None,
    scene_role: str = "set",
) -> dict[str, Any]:
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    inst_counts: Counter[str] = Counter()
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent is not None:
            inst_counts[inst.parent.original.name] += 1

    modifiers_summary: list[dict[str, Any]] = []
    warnings: list[str] = []
    failures: list[dict[str, Any]] = []

    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
        for mod in obj.modifiers:
            if mod.type != "NODES" or mod.node_group is None:
                continue
            ng = mod.node_group
            exposed = []
            for item in ng.interface.items_tree:
                if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT" and item.socket_type != "NodeSocketGeometry":
                    exposed.append({
                        "name": item.name,
                        "identifier": item.identifier,
                        "socket_type": item.socket_type,
                        "value": _serialize_input_value(_read_mod_input(mod, item)),
                    })

            inspect = ownership.inspect_geometry_nodes_modifier(obj, mod)
            modifiers_summary.append({
                "object": obj.name,
                "modifier": mod.name,
                "node_group": ng.name,
                "instance_count": inst_counts.get(obj.name, 0),
                "sources": inspect["sources"],
                "helpers": inspect["helpers"],
                "realize_instances": inspect["realize_instances"],
                "realize_reason": inspect["realize_reason"],
                "exposed_inputs": exposed,
            })

    manual_counts: Counter[tuple[str, str]] = Counter()
    for obj in bpy.data.objects:
        if obj.type == "EMPTY" and obj.instance_type == "COLLECTION" and obj.instance_collection is not None:
            col = obj.instance_collection
            lib = col.library.filepath if col.library else "<local>"
            manual_counts[(col.name, lib)] += 1

    suspected_manual_duplicates = []
    for (col_name, lib_path), cnt in sorted(manual_counts.items()):
        if cnt >= 2:
            suspected_manual_duplicates.append({
                "collection": col_name,
                "library": lib_path,
                "count": cnt,
            })
            warnings.append(
                f"Suspected manual duplicate placement: {cnt} collection instances of '{col_name}' ({lib_path}). "
                "Consider a Geometry Nodes modifier unless each copy is an individually animated hero."
            )

    own = ownership.validate_open_scene(registry_path=registry_path, scene_role=scene_role)
    gn_rules = {"LOCAL_GEOMETRY_NODES_SOURCE", "UNDOCUMENTED_REALIZE_INSTANCES", "LOCAL_GEOMETRY_NODES_MATERIAL"}
    for f in own["failures"]:
        if f.get("rule_violated") in gn_rules:
            failures.append(f)
    for w in own.get("warnings", []):
        if "Geometry Nodes" in w or "Realize Instances" in w or "manual duplicate" in w:
            if w not in warnings:
                warnings.append(w)

    return {
        "ok": len(failures) == 0,
        "file": bpy.data.filepath or "<unsaved>",
        "scene_role": scene_role,
        "modifier_count": len(modifiers_summary),
        "total_instances": sum(inst_counts.get(name, 0) for name in {m["object"] for m in modifiers_summary}),
        "modifiers": modifiers_summary,
        "suspected_manual_duplicates": suspected_manual_duplicates,
        "failure_count": len(failures),
        "failures": failures,
        "warnings": warnings,
    }


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--registry", help="Optional path to production-registry.json")
    p.add_argument("--scene-role", choices=("asset", "set", "stage"), default="set")
    return p.parse_args(argv)


def main() -> int:
    args = parse_args()
    report = audit_geometry_nodes(registry_path=args.registry, scene_role=args.scene_role)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"geometry_nodes_check error: {exc}")
