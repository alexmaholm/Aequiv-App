"""Crunches and their kin, on the back."""
import math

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
        roll = ease(min(1, s / 0.45))  # the back rolls up first, then the whole trunk
        rise = ease(max(0, (s - 0.2) / 0.8))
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


def build(entry, ctx):
    key = entry["key"]
    if key == "core.toetouch.none":
        return toe_touch(ctx)
    if key == "core.base.none":
        return crunch(ctx)
    if key == "core.situp.none":
        return situp(ctx)
    raise NotImplementedError(f"{key}: not made yet")
