"""Pose an arm or leg with an exact two-bone solve, then key the result.

Load inside Blender with runpy or import. Every position and direction is in world space.
The solve keeps the foot or hand exactly where you put it, so a boot cannot sink through the floor.
"""
import bpy
from mathutils import Matrix, Vector

ARM = ("upper_arm.{side}", "forearm.{side}", "hand.{side}")
LEG = ("thigh.{side}", "shin.{side}", "foot.{side}")


def _axes(first, second):
    """Right-handed axes. The first direction is kept, the second is squared up to it."""
    a = Vector(first).normalized()
    b = Vector(second)
    b = b - a * b.dot(a)
    if a.length < 1e-6 or b.length < 1e-6:
        raise ValueError("The two directions must be different and longer than zero")
    b.normalize()
    return Matrix((a, b, a.cross(b))).transposed()


class Limb:
    """One arm or leg.

    names  the three bones from the body outward. Measure the real rig. Names can mislead.
    front  the way the end bone faces at rest in the rig's own space: the curled fingers of the
           fist, or the toe of the boot.
    bend   the way the elbow or knee points at rest. Needed only when the limb is straight at rest.
    """

    def __init__(self, rig, names, *, front, bend=None):
        missing = [n for n in names if n not in rig.data.bones]
        if missing:
            raise ValueError("Missing bones " + ", ".join(missing))
        scale = rig.matrix_world.to_scale()
        if max(scale) - min(scale) > 1e-5 or min(scale) <= 0:
            raise ValueError("Apply the rig's uneven or mirrored scale on a copy first")
        self.rig, self.names, self.scale = rig, tuple(names), scale.x
        upper, lower, end = (rig.data.bones[n] for n in names)
        root, joint, tip = upper.head_local, lower.head_local, end.head_local
        self.upper, self.lower = ((joint - root).length * self.scale, (tip - joint).length * self.scale)
        along = (tip - root).normalized()
        out = joint - root
        out = out - along * out.dot(along)
        if bend is not None:
            out = Vector(bend) - along * Vector(bend).dot(along)
        if out.length < 1e-4:
            raise ValueError("This limb is straight at rest. Give the bend direction")
        side = along.cross(out).normalized()
        self._side = [b.matrix_local.to_3x3().inverted() @ side for b in (upper, lower)]
        self._front = end.matrix_local.to_3x3().inverted() @ Vector(front)
        self._rest = end.matrix_local.to_3x3()

    def _place(self, name, turn):
        bone = self.rig.pose.bones[name]
        bpy.context.view_layer.update()
        spin = self.rig.matrix_world.to_quaternion().to_matrix().inverted() @ turn
        matrix = spin.to_4x4()
        matrix.translation = bone.head
        bone.matrix = matrix
        bone.location = (0, 0, 0)
        bpy.context.view_layer.update()

    def head(self, index):
        bpy.context.view_layer.update()
        return self.rig.matrix_world @ self.rig.pose.bones[self.names[index]].head

    def solve(self, target, hint, *, aim=None, face=None, turn=None):
        """Put the wrist or ankle on target with the elbow or knee toward hint.

        Give aim and face for a hand: the way the hand points and the way the curled fingers face.
        Give turn for a foot: a world rotation applied to the resting boot. Identity keeps it flat.
        Returns the miss in Blender units. Anything above zero means the limb is too short to reach.
        """
        if (turn is None) == (aim is None or face is None):
            raise ValueError("Give aim and face together, or give turn")
        root, wanted = self.head(0), Vector(target)
        reach = wanted - root
        a, b = self.upper, self.lower
        distance = max(min(reach.length, a + b - 1e-5), abs(a - b) + 1e-5)
        u = reach.normalized()
        v = Vector(hint) - root
        v = v - u * v.dot(u)
        if v.length < 1e-6:
            raise ValueError("The hint is on the line from the body to the target. Move it sideways")
        v.normalize()
        x = (a * a - b * b + distance * distance) / (2 * distance)
        joint = root + u * x + v * max(a * a - x * x, 0) ** .5
        side, y = u.cross(v), Vector((0, 1, 0))
        end = root + u * distance
        self._place(self.names[0], _axes(joint - root, side) @ _axes(y, self._side[0]).transposed())
        self._place(self.names[1], _axes(end - self.head(1), side) @ _axes(y, self._side[1]).transposed())
        if turn is None:
            pose = _axes(aim, face) @ _axes(y, self._front).transposed()
        else:
            spin = turn.to_matrix() if hasattr(turn, "to_matrix") else Matrix(turn)
            pose = spin.to_3x3() @ self.rig.matrix_world.to_quaternion().to_matrix() @ self._rest
        self._place(self.names[2], pose)
        return (self.head(2) - wanted).length

    def key(self, frame):
        for name in self.names:
            bone = self.rig.pose.bones[name]
            channel = {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(
                bone.rotation_mode, "rotation_euler")
            bone.keyframe_insert(channel, frame=frame)


def arm(rig, side, *, front, bend=None, names=ARM):
    return Limb(rig, [n.format(side=side) for n in names], front=front, bend=bend)


def leg(rig, side, *, front, bend=None, names=LEG):
    return Limb(rig, [n.format(side=side) for n in names], front=front, bend=bend or front)


def prop_from_hand(wrist, aim, face, *, along, forward):
    """World matrix for a prop held in the fist. Its handle runs along Y and the curled fingers face X.

    along    distance from the wrist down the fist to the middle of the grip
    forward  distance from the wrist toward the curled fingers
    """
    y, k = _axes(aim, face).col[0], _axes(aim, face).col[1]
    z = k.cross(y)
    matrix = Matrix((y.cross(z), y, z)).transposed().to_4x4()
    matrix.translation = Vector(wrist) + y * along + k * forward
    return matrix


def hand_from_prop(matrix, *, along, forward):
    """Wrist, aim and face for a hand holding this prop. Use it when the prop leads the motion."""
    turn = matrix.to_quaternion().to_matrix()
    y, z = turn.col[1], turn.col[2]
    k = y.cross(z)
    return matrix.translation - y * along - k * forward, y.copy(), k
