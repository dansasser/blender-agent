"""Frame-zero revision checks. Import beside stage_tools in Blender."""
from contextlib import contextmanager
import bpy
import stage_tools
from stage_tools import snapshot, differences

def capture():
    """Include source identity, actor controls and framing with the original snapshot."""
    scene = bpy.context.scene
    state = snapshot()
    for ob in scene.objects:
        row = state["objects"][ob.name]
        data = ob.instance_collection if ob.instance_collection else ob.data
        row["source"] = [x.library.filepath if x and x.library else None for x in (ob,data)]
        row["instance"] = ob.instance_collection.name if ob.instance_collection else None
        if ob.type=="CAMERA":
            row["review"] = ob.get("Review format")
            focus = ob.data.dof.focus_object
            row["focus"] = focus.name if focus else None
        if ob.type=="ARMATURE":
            row["sliders"] = {k:v for k,v in ob.items() if type(v) in (int,float,bool)}
    r=scene.render
    state["pixel_aspect"]=[r.pixel_aspect_x,r.pixel_aspect_y]
    state["output"]=r.filepath
    own=stage_tools.ownership_provenance()
    state["ownership_pass"]=own["pass"]
    state["asset_revisions"]=own["asset_revisions"]
    return state

def protected_changes(before, after, *, old_objects=(), new_objects=(),
                      old_libraries=(), new_libraries=()):
    """Compare everything outside exact named replacement objects, roots and libraries."""
    def retain(data,objects,libraries):
        names=set(objects)
        missing=names-set(data["objects"])
        if missing or set(libraries)-set(data["libraries"]):
            raise ValueError("Unknown exception in revision scope")
        return {**data,
                "objects":{k:v for k,v in data["objects"].items() if k not in names},
                "instances":[i for i in data["instances"] if i[0] not in names],
                "libraries":[v for v in data["libraries"] if v not in libraries]}
    return differences(retain(before,old_objects,old_libraries),retain(after,new_objects,new_libraries))

@contextmanager
def inspection_view(camera, *, default=None, long_edge=1280):
    """Select a still view, restoring the camera, pixel aspect, dimensions and output."""
    s=bpy.context.scene
    r=s.render
    if camera.type!="CAMERA" or s.objects.get(camera.name)!=camera:
        raise ValueError("Expected a camera on this stage")
    aspect=camera.get("Review format",default)
    if aspect not in ("16:9","9:16") or type(long_edge)!=int or long_edge<16 or long_edge%16:
        raise ValueError("Supply an explicit format and a long edge divisible by 16")
    attrs=("resolution_x","resolution_y","resolution_percentage","pixel_aspect_x","pixel_aspect_y","filepath")
    saved={key:getattr(r,key) for key in attrs}
    original=s.camera
    try:
        s.camera=camera
        size=(long_edge,long_edge*9//16)
        r.resolution_x,r.resolution_y=size if aspect=="16:9" else size[::-1]
        r.resolution_percentage=100
        r.pixel_aspect_x=r.pixel_aspect_y=1.
        yield r
    finally:
        s.camera=original
        for key,value in saved.items():
            setattr(r,key,value)
