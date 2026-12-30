"""Reusable Blender stage inspection. Run in background or import from Blender.

The snapshot command reads the current scene and creates a new JSON file.
No scene writes. Camera and contact rules belong to the production.
"""
from pathlib import Path
import json
import sys
import bpy
from mathutils.bvhtree import BVHTree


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


def refresh():
    """Call after editing marks or switching scenes. Never cache the old layer."""
    bpy.context.view_layer.update()
    return bpy.context.evaluated_depsgraph_get()


def parent_on_mark(child, parent):
    """Keep a free object's world transform while attaching it to an assembly."""
    if child.library or child.parent or child.constraints or child.animation_data:
        raise ValueError("Use a local, unconstrained, unparented static object")
    refresh()
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_basis = world
    refresh()
    if max(abs(x-y) for a,b in zip(world,child.matrix_world) for x,y in zip(a,b)) > 0.00005:
        raise ValueError("Parenting displaced the mark. Discard this trial.")


def mesh_surface(evaluated, world):
    """Build immediately, while an evaluated instance and its matrix are valid."""
    if evaluated.type != 'MESH' or not evaluated.data.polygons:
        raise ValueError(f"Expected a mesh with faces, got {evaluated.name}")
    mesh = evaluated.data
    points = [world @ v.co for v in mesh.vertices]
    return BVHTree.FromPolygons(points, [p.vertices[:] for p in mesh.polygons])


def numbers(values):
    return [round(float(x), 7) for x in values]


def matrix(value):
    return numbers(x for row in value for x in row)


def describe(obj, world):
    """Read evaluated dimensions, lens, practical lights, text and materials."""
    rec = dict(name=obj.name, kind=obj.type, world=matrix(world),
               render=not obj.hide_render, viewport=not obj.hide_viewport,
               parent=obj.parent.name if obj.parent else None, bone=obj.parent_bone)
    if obj.type == 'CAMERA':
        d = obj.data
        rec['optics'] = [d.type, d.lens, d.sensor_width, d.sensor_height,
                         d.sensor_fit, d.shift_x, d.shift_y, d.clip_start, d.clip_end,
                         d.dof.use_dof, d.dof.focus_distance, d.dof.aperture_fstop]
    elif obj.type == 'LIGHT':
        d = obj.data
        rec['light'] = [d.type, d.energy, numbers(d.color), d.use_shadow,
                        getattr(d, 'shape', None), getattr(d, 'size', None),
                        getattr(d, 'size_y', None), getattr(d, 'angle', None)]
    elif obj.type == 'FONT':
        rec['text'] = [obj.data.body, obj.data.size, obj.data.align_x]
    elif obj.type == 'ARMATURE':
        rec['pose'] = {b.name: matrix(b.matrix) for b in obj.pose.bones}
    elif obj.type == 'MESH':
        rec['counts'] = [len(obj.data.vertices), len(obj.data.polygons)]
        rec['bounds'] = [numbers(x) for x in obj.bound_box]
    rec['materials'] = [[slot.material.name, numbers(slot.material.diffuse_color)]
                        if slot.material else None for slot in obj.material_slots]
    return rec


def snapshot():
    """Capture the loaded frame without changing time or camera selection."""
    scene = bpy.context.scene
    graph = refresh()
    objects = {}
    for ob in scene.objects:
        ev = ob.evaluated_get(graph)
        row = describe(ev, ev.matrix_world)
        row['groups'] = sorted(c.name for c in ob.users_collection)
        objects[ob.name] = row
    copies = []
    for instance in graph.object_instances:
        if instance.is_instance:
            copies.append([instance.parent.name, describe(instance.object, instance.matrix_world)])
    copies.sort(key=lambda p: (p[0], p[1]['name'], p[1]['world']))
    world = scene.world
    background = []
    if world and world.node_tree:
        for node in world.node_tree.nodes:
            if node.type == 'BACKGROUND':
                background.append([numbers(node.inputs['Color'].default_value),
                                   node.inputs['Strength'].default_value])
    r = scene.render
    return dict(scene=scene.name, frame=scene.frame_current,
                range=[scene.frame_start, scene.frame_end], actions=len(bpy.data.actions),
                active=scene.camera.name if scene.camera else None,
                format=[r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage,
                        r.fps, r.fps_base, scene.view_settings.view_transform, scene.view_settings.look],
                world=background, objects=objects, instances=copies,
                libraries=sorted(lib.filepath.replace(chr(92), '/') for lib in bpy.data.libraries))


def differences(left, right, path='', tolerance=0.00005):
    """Return paths of changed fields. Only floats use a numerical tolerance."""
    if left == right and type(left) is type(right):
        return []
    if type(left) is not type(right):
        return [path]
    if isinstance(left, dict):
        missing = [f'{path}/{k}' for k in sorted(left.keys() ^ right.keys())]
        return missing + [p for k in sorted(left.keys() & right.keys())
                          for p in differences(left[k], right[k], f'{path}/{k}', tolerance)]
    if isinstance(left, list) and len(left) == len(right):
        return [p for i, pair in enumerate(zip(left, right))
                for p in differences(*pair, f'{path}/{i}', tolerance)]
    if isinstance(left, float) and abs(left - right) <= tolerance:
        return []
    return [path]


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Use a background process for snapshot export')
    target = Path(sys.argv[sys.argv.index('--')+1])
    state = snapshot()
    with target.open('x', encoding='utf-8') as output:
        json.dump(state, output, ensure_ascii=False, allow_nan=False)


def ownership_provenance(registry_path=None, *, scene_role='stage'):
    """Validate open stage ownership and return provenance metadata."""
    return ownership.validate_open_scene(registry_path=registry_path, scene_role=scene_role)
