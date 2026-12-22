"""Leg raises on the back."""
import math

import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, ease, mix


def raise_legs(ctx):
    lying = Supine(ctx)

    def pose(P, s):
        lying.trunk()
        for side in "lr":
            lying.leg_to(side, 4, mix(9, 86, s), out=5.5, toes=mix(35, 25, s))
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.3, 0.2, 0.2), ["abs"], ["obliques", "quads"], P=lying.P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def flutter(ctx):
    lying = Supine(ctx)

    def pose(P, t):
        lying.trunk(curl=14, neck=8)
        w = math.sin(2 * math.pi * t)
        for side in "lr":
            lying.leg_to(side, 5, 21 + SX[side] * 11 * w, out=5.5, toes=38)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.cycle(0.9), ["abs"], ["quads", "obliques"], P=lying.P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def reverse_crunch(ctx):
    lying = Supine(ctx)
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l")

    def pose(P, s):
        # the hips curl off the floor: the pelvis turns up and the spine rounds, the shoulders stay
        turn = mix(0, 44, s)
        lying.trunk(pitch=-turn)
        P.spine(turn * 1.05, neck=-turn * 0.05)
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z)))
        for side in "lr":
            lying.leg_to(side, 88, mix(92, 128, s), out=6, toes=20)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.0, 0.25), ["abs"], ["obliques"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"), slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def v_up(ctx):
    lying = Supine(ctx)
    P = lying.P

    def pose(P, s):
        roll = ease(min(1, s / 0.5))
        rise = ease(max(0, (s - 0.12) / 0.88))
        lying.trunk(curl=mix(8, 40, roll) - 6 * rise, neck=mix(4, 0, s), pitch=mix(0, 40, rise))
        for side in "lr":
            lying.leg_to(side, 4, mix(9, 66, s), out=4, toes=30)
            x = SX[side]
            shoulder = P.head(f"upperarm_{side}")
            a = kit.rad(mix(74, -48, s))  # over the head at first, then forward towards the feet
            d = Vector((x * 0.08, math.sin(a), math.cos(a))).normalized()
            P.arm(side, shoulder + 0.515 * d, Vector((x, -0.4 + s, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, 0, 0)))
        return {}

    return kit.make(ctx, pose, kit.reps(1.1, 0.15, 0.25), ["abs"], ["quads", "obliques"], P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "legraise.vup.none":
        return v_up(ctx)
    if key == "legraise.base.none":
        return raise_legs(ctx)
    if key == "legraise.flutter.none":
        return flutter(ctx)
    if key == "legraise.revcrunch.none":
        return reverse_crunch(ctx)
    raise NotImplementedError(f"{key}: not made yet")
