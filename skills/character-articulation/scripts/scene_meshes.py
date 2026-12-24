"""World-space meshes for named collections or objects, including linked and instanced ones."""
import bpy


def members(names):
    found = set()
    for name in names:
        group, item = bpy.data.collections.get(name), bpy.data.objects.get(name)
        if not group and not item:
            raise ValueError("No collection or object named " + name)
        if group:
            found.update(o.name_full for o in group.all_objects)
            # A linked set or vehicle is usually placed by an empty that instances the collection.
            found.update(o.name_full for o in bpy.data.objects if o.instance_collection == group)
        if item:
            found.add(item.name_full)
            found.update(o.name_full for o in item.children_recursive)
    return found


def meshes(owners, *, include_hidden=False):
    """Yield (name, world points, faces) at the current frame."""
    graph = bpy.context.evaluated_depsgraph_get()
    for item in graph.object_instances:
        owner = (item.parent if item.is_instance else item.object).original
        shape = item.object
        if owner.name_full not in owners or shape.type != "MESH" or not shape.data.polygons:
            continue
        if not include_hidden and (owner.hide_render or shape.original.hide_render):
            continue
        world = item.matrix_world.copy()
        yield (shape.name, [world @ v.co for v in shape.data.vertices],
               [tuple(p.vertices) for p in shape.data.polygons])
