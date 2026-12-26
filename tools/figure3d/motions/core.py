"""Crunches and their kin, on the back."""
import math

import numpy as np

import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, ease, mix


def temples(P, up=0.0):
    """Fingertips at the sides of the head, elbows out."""
    left, top, front = P.body_axes()
    r = P.M["head"].to_3x3() @ P.base["head"].to_3x3().inverted()
    for side in "lr":
        x = SX[side]
        at = kit.on_body(P, "head", (x * 0.158, 0.035, 1.755))
        shoulder = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        P.arm(side, at, shoulder @ Vector((x, 0.15, 0.1)), blade=(16, 4))
        P.hand(side, r @ Vector((-x * 0.28, 0.12, 0.95)), r @ Vector((-x, 0, -0.25)))


def crunch(ctx):
    lying = Supine(ctx, finger="loose")
    P = lying.P

    def pose(P, s):
        lying.trunk(curl=mix(0, 50, s), neck=mix(0, 8, s))
        lying.feet_flat(-0.46)
        temples(P)
        return {}

    return kit.make(ctx, pose, kit.reps(0.95, 0.35), ["abs"], ["obliques"], P=P, camera=CAMERA, planted=kit.FEET, slack=0.006,
                    allow=[("arm", "torso"), ("hand", "torso"), ("leg", "torso")])


def situp(ctx):
    lying = Supine(ctx, finger="loose")
    P = lying.P

    def pose(P, s):
        roll = ease(min(1, s / 0.65))  # the back rolls up first, then the whole trunk
        rise = ease(max(0, (s - 0.1) / 0.9))
        lying.trunk(curl=mix(0, 42, roll) - 8 * rise, neck=mix(0, 4, s), pitch=mix(0, 62, rise))
        lying.feet_flat(-0.50)
        temples(P)
        return {}

    return kit.make(ctx, pose, kit.reps(1.3, 0.25), ["abs"], ["obliques", "quads"], P=P, camera=CAMERA, planted=kit.FEET, slack=0.006,
                    allow=[("arm", "torso"), ("hand", "torso"), ("leg", "torso")])


def toe_touch(ctx):
    lying = Supine(ctx)
    P = lying.P

    def pose(P, s):
        lying.trunk(curl=mix(6, 50, s), neck=mix(4, 8, s))
        for side in "lr":
            lying.leg_to(side, 5, 88, out=4, toes=10)
            x = SX[side]
            shoulder = P.head(f"upperarm_{side}")
            toes = Vector((x * 0.14, P.hip_middle().y + 0.17, 0.90))
            up = Vector((x * 0.02, -0.05, 1)).normalized().lerp((toes - shoulder).normalized(), s).normalized()
            P.arm(side, shoulder + 0.515 * up, Vector((x, 0.6, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, -0.3, 0)))
        return {}

    return kit.make(ctx, pose, kit.reps(0.85, 0.2), ["abs"], ["obliques"], P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def bicycle(ctx):
    """Elbow to the other knee, the legs pedalling."""
    lying = Supine(ctx, finger="loose")
    P = lying.P

    def pose(P, t):
        w = math.sin(2 * math.pi * t)
        w = w * (1.25 - 0.25 * w * w)  # a little longer at each side
        lying.trunk()
        P.spine(37, twist=31 * w, neck=6)
        for side in "lr":
            u = 0.5 + 0.5 * SX[side] * w
            lying.leg_to(side, mix(9, 104, u), mix(23, 97, u), out=mix(4, 7, u), toes=32)
        temples(P)
        return {}

    return kit.make(ctx, pose, kit.cycle(2.1), ["abs", "obliques"], ["quads"], P=P, camera=CAMERA, planted=(),
                    allow=[("arm", "torso"), ("hand", "torso"), ("leg", "torso"), ("upperarm", "torso")])


def wiper(ctx):
    """The arms out on the floor, the straight legs go from side to side like a windscreen wiper."""
    lying = Supine(ctx)
    P = lying.P

    def lay(w, lift):
        lying.trunk(lift=lift)
        P.turn("pelvis", kit.Quaternion((0, 1, 0), kit.rad(34 * w)), P.hip_middle())
        P.spine(twist=-31 * w, neck=0)  # the shoulders stay down
        for side in "lr":
            x = SX[side]
            a = P.head(f"thigh_{side}")
            f = kit.rad(58 * w)
            d = Vector((math.sin(f), -0.10, math.cos(f))).normalized()
            P.leg(side, a + 0.990 * (P.length["thigh_l"] + P.length["calf_l"]) * d, Vector((0, 1, 0)).cross(d).cross(d) * -1 + Vector((0, 1, 0.2)))
            turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
            P.orient(f"foot_{side}", turn @ kit.Matrix.Rotation(kit.rad(24), 3, "X") @ P.flat_foot(side))

    steps, lifts = [i / 5 for i in range(6)], []
    for w in steps:  # how much the hips rise as they roll on to one side
        lift = 0.0
        for _ in range(2):
            lay(w, lift)
            lift -= lying.skin.low("pelvis", "spine") + 0.001
        lifts.append(lift)
    lay(0, lifts[0])
    hand_y = P.head("upperarm_l").y - 0.10

    def pose(P, t):
        w = math.sin(2 * math.pi * t)
        lay(w, float(np.interp(abs(w), steps, lifts)))
        for side in "lr":
            x = SX[side]
            kit.palm(P, side, Vector((x * 0.68, hand_y, lying.wrist)), Vector((x * 0.1, -0.6, 0.35)), -85, blade=(0, 0))
        return {}

    return kit.make(ctx, pose, kit.cycle(3.8), ["obliques", "abs"], ["quads"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"), slack=0.012,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])


def build(entry, ctx):
    key = entry["key"]
    if key == "core.bicycle.none":
        return bicycle(ctx)
    if key == "core.wiper.none":
        return wiper(ctx)
    if key == "core.toetouch.none":
        return toe_touch(ctx)
    if key == "core.base.none":
        return crunch(ctx)
    if key == "core.situp.none":
        return situp(ctx)
    raise NotImplementedError(f"{key}: not made yet")
