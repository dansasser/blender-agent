"""Editable Motion Paths 2.0.8 helpers for a new background trial."""
from contextlib import contextmanager
import importlib
from pathlib import Path
import runpy

import bpy

_gate = runpy.run_path(str(Path(__file__).with_name("trial_copy.py")))


@contextmanager
def edit(work, rig, bone, *, registry=None, scene_role=None, asset_id=None):
    mod = _gate["extension"](
        work,
        "editable_motion_paths",
        "2.0.8",
        registry=registry,
        scene_role=scene_role,
        asset_id=asset_id,
    )
    api = importlib.import_module(mod.__name__ + ".api")
    context = bpy.context
    scene = context.scene
    mark = scene.frame_current, scene.frame_subframe
    overlays = [a.spaces.active.overlay for a in context.screen.areas if a.type == "VIEW_3D"]
    if not overlays:
        raise RuntimeError("Need a 3D viewport in the test file")
    flags = [o.show_overlays for o in overlays]
    if context.object and context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="POSE")
    rig.data.bones.active = rig.data.bones[bone]
    rig.pose.bones[bone].select = True
    try:
        for overlay in overlays:
            overlay.show_overlays = True
        yield Motion(api, rig, bone)
    finally:
        for overlay, flag in zip(overlays, flags):
            overlay.show_overlays = flag
        scene.frame_set(mark[0], subframe=mark[1])


class Motion:
    def __init__(self, api, rig, bone):
        self.api, self.rig, self.bone = api, rig, bone

    def path(self):
        return self.api.get_path(self.rig.name, self.bone, mode="LOCATION")

    def sample(self, frame):
        bpy.context.scene.frame_set(frame)
        ev = self.rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return (ev.matrix_world @ ev.pose.bones[self.bone].matrix).translation.copy()

    def position(self, frame, target):
        self.api.move_key(self.rig.name, self.bone, frame=frame, target=tuple(target), mode="LOCATION")
        from mathutils import Vector
        error = (self.sample(frame) - Vector(target)).length * bpy.context.scene.unit_settings.scale_length
        if error > 0.00001:
            raise RuntimeError(f"Target miss {error} m. Inspect locks, constraints and reach")
        return error

    def rotation(self, frame, values):
        return self.api.set_key(self.rig.name, self.bone, frame=frame,
                                values=tuple(values), mode="ROTATION")

    def isolated_position(self, frame, target):
        """Protect the adjacent integer poses. Recheck the entire affected interval."""
        neighbors = {t: self.sample(t) for t in (frame - 1, frame + 1)}
        for t in neighbors:
            if t not in self.path()["key_frames"]:
                self.api.insert_key(self.rig.name, self.bone, frame=t, mode="LOCATION")
        self.position(frame, target)
        for t, expected in neighbors.items():
            if (self.sample(t)-expected).length * bpy.context.scene.unit_settings.scale_length > .00001:
                raise RuntimeError("Adjacent pose changed. Reject trial")

    def curves(self):
        ad = self.rig.animation_data
        if not ad or not ad.action:
            raise ValueError("No active Action")
        channel = self.rig.pose.bones[self.bone].path_from_id("location")
        found = [f for layer in ad.action.layers for strip in layer.strips
                 for bag in strip.channelbags if bag.slot_handle == ad.action_slot_handle
                 for f in bag.fcurves if f.data_path == channel]
        if sorted(f.array_index for f in found) != [0, 1, 2]:
            raise ValueError("Require one active location curve per axis")
        return found

    def keys(self):
        axes = [tuple(k.co.x for k in f.keyframe_points) for f in self.curves()]
        if len(set(axes)) != 1:
            raise RuntimeError("The axes have different key times")
        return axes[0]

    def step(self):
        for curve in self.curves():
            for key in curve.keyframe_points:
                key.interpolation = "CONSTANT"
            curve.update()
        self.rig.update_tag()
        self.api.update()

    def operate(self, op, pivot, expected, **options):
        if op not in {"add_frames", "scale_time", "moving_hold", "smooth"}:
            raise ValueError(op)
        if pivot not in self.keys():
            raise ValueError("Unknown pivot")
        bpy.context.scene.frame_set(int(pivot))
        if op in {"add_frames", "moving_hold"}:
            options["frame"] = pivot
        status = getattr(self.api, op)(self.rig.name, self.bone, mode="LOCATION", **options)
        if "FINISHED" not in status or tuple(expected) != self.keys():
            raise RuntimeError(f"Discard trial. {op} returned {status}, keys {self.keys()}")
        return self.keys()
