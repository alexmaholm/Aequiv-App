"""Lying on the right side: the upper leg works, the head rests on the lower arm."""
import math

import hands
import kit
from kit import Quaternion, SX, Vector, mix, rad

CAMERA = Vector((-1.3, -3.2, 2.3))  # the figure faces the camera, head to the left


class OnSide:
    """The approved stance tipped on to its right side: head towards -X, the front towards the camera."""

    def __init__(self, ctx):
        self.P = P = kit.Poser(ctx.rig)
        hands.use(P, "flat")
        self.z, self.skin = 0.20, kit.Skin(ctx, P)

    def trunk(self):
        P = self.P
        P.reset()
        P.turn("pelvis", Quaternion((0, 1, 0), rad(-90)), P.hip_middle())
        P.shift("pelvis", Vector((0, 0, self.z)) - P.hip_middle())

    def leg(self, side, hip_flex, knee, open_=0.0, sole=0.0):
        """`hip_flex` brings the thigh forward (to -Y), `knee` bends, `open_` lifts the thigh towards the ceiling."""
        P = self.P
        up = Vector((0, 0, 1))
        a = P.head(f"thigh_{side}")
        f, o = rad(hip_flex), rad(open_)
        d = Vector((math.cos(f) * math.cos(o), -math.sin(f) * math.cos(o), math.sin(o)))
        g = rad(hip_flex - knee)
        # the shin bends in the plane of the thigh; opening the knee tips that plane
        e = Vector((math.cos(g), -math.sin(g), 0))
        e.z = math.sin(o) * (1.0 if knee < 20 else 0.0)
        e.normalize()
        knee_at = a + P.length[f"thigh_{side}"] * d
        ankle = knee_at + P.length[f"calf_{side}"] * e
        off = (knee_at - a) - (knee_at - a).project(ankle - a)
        P.leg(side, ankle, off if off.length > 0.004 else Vector((0, -1, 0)))
        flat = P.base[f"calf_{side}"].to_3x3()
        # the foot square to the shin
        P.orient(f"foot_{side}", (P.M[f"calf_{side}"].to_3x3() @ flat.inverted()) @ P.flat_foot(side))
        P.turn(f"foot_{side}", Quaternion(up, rad(-sole)))

    def arms(self):
        """The lower arm under the head, the upper hand on the floor in front of the chest."""
        P = self.P
        r = P.head("upperarm_r")
        P.arm("r", r + Vector((-0.515, 0.03, 0)) * 0.98 + Vector((0, 0, self.low - r.z)), Vector((0, 1, 0.1)), blade=(26, 0))
        fore = (P.head("hand_r") - P.head("lowerarm_r")).normalized()
        P.hand("r", fore, kit.DOWN)
        l = P.head("upperarm_l")
        kit.palm(P, "l", Vector((l.x + 0.06, -0.225, self.wrist)), Vector((0.8, -0.4, 0.8)), 0, blade=(0, 14), forward=Vector((-1, -0.25, 0)).normalized())

    low, wrist = 0.05, 0.03


def settle(lying, pose):
    skin, P = lying.skin, lying.P
    for _ in range(4):
        pose(P, 0)
        lying.z += -skin.low("pelvis", "spine", "thigh") - 0.001
        pose(P, 0)
        lying.low += -skin.low("lowerarm", "upperarm") - 0.001
        pose(P, 0)
        lying.wrist += -min(p.z for p in skin.points(*kit.HAND) if p.y < -0.10) - 0.001


def build(entry, ctx):
    key = entry["key"]
    lying = OnSide(ctx)
    if key == "sidelie.base.none":
        def pose(P, s):
            lying.trunk()
            P.spine(0, side=-3, neck=0)
            lying.leg("r", 24, 42)
            lying.leg("l", -2, 3, open_=mix(1, 38, s))
            lying.arms()
            return {}
    elif key == "sidelie.clamshell.none":
        def pose(P, s):
            lying.trunk()
            P.spine(0, side=-3, neck=0)
            lying.leg("r", 48, 88)
            lying.leg("l", 48, 88, open_=4)
            hip, ankle = P.head("thigh_l"), P.head("foot_l")
            along = (ankle - hip).normalized()
            pole = Quaternion(along, rad(-mix(0, 46, s))) @ (P.head("calf_l") - hip)
            foot = P.M["foot_l"].to_3x3()
            P.leg("l", ankle, pole - pole.project(along))
            P.orient("foot_l", foot)
            lying.arms()
            return {}
    else:
        raise NotImplementedError(f"{key}: not made yet")
    settle(lying, pose)
    return kit.make(ctx, pose, kit.reps(0.95, 0.35), ["glutes", "glute_side"], ["obliques"], P=lying.P, camera=CAMERA, planted=("hand_l",), slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso")])
