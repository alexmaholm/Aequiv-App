"""Small helpers on the figure's rig: world positions, empties, IK and the shoulder blade."""
import math

import bpy
from mathutils import Matrix, Vector


def update():
    bpy.context.view_layer.update()


def world(rig, bone, tail=False):
    pb = rig.pose.bones[bone]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def empty(name, loc, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.05
    bpy.context.collection.objects.link(ob)
    ob.matrix_world = Matrix.Translation(loc)
    if parent is not None:
        mw = ob.matrix_world.copy()
        ob.parent = parent
        ob.matrix_world = mw
    return ob


def ik(rig, bone, target, pole, chain=2):
    c = rig.pose.bones[bone].constraints.new("IK")
    c.target = target
    c.pole_target = pole
    c.chain_count = chain
    return c


def calibrate_pole(rig, c, joint_bone, want):
    """Pick the pole angle that puts the joint (knee, elbow) furthest along `want`."""
    best = None
    for deg in range(-180, 180, 15):
        c.pole_angle = math.radians(deg)
        update()
        score = world(rig, joint_bone).dot(want)
        if best is None or score > best[0]:
            best = (score, deg)
    c.pole_angle = math.radians(best[1])
    update()


def rotate_about_head(pb, angle, axis="X"):
    """Turn a pose bone about its own head around an armature axis (X positive = forward)."""
    update()
    head = pb.matrix.translation.copy()
    r = Matrix.Translation(head) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-head)
    pb.matrix = r @ pb.matrix
    update()


def shrug(rig, side, back_deg, up_deg):
    """Turn the clavicle so the shoulder moves back and up. A real shoulder blade takes part of the
    arm's reach; without it the whole twist lands on the upper arm and the deltoid caves in."""
    pb = rig.pose.bones[f"clavicle_{side}"]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (0, 0, 0)
    update()
    base = world(rig, f"upperarm_{side}")
    pick = {}
    for want in ("back", "up"):
        best = None
        for axis in range(3):
            for sign in (1, -1):
                e = [0.0, 0.0, 0.0]
                e[axis] = sign * math.radians(10)
                pb.rotation_euler = e
                update()
                move = world(rig, f"upperarm_{side}") - base
                gain = move.y if want == "back" else move.z
                if best is None or gain > best[0]:
                    best = (gain, axis, sign)
        pick[want] = best[1:]
    e = [0.0, 0.0, 0.0]
    for want, deg in (("back", back_deg), ("up", up_deg)):
        axis, sign = pick[want]
        e[axis] += sign * math.radians(deg)
    pb.rotation_euler = e
    update()
