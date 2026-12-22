"""Inverted rows: the body straight under a bar, heels on the floor or on a bench, the chest pulled up to it."""
import math

import numpy as np

import equipment
import kit
from floorwork import CAMERA
from kit import SX, Vector, mix, rad
from machines import leg_by

LONG = (4, 10)  # the shoulder blades, up and forward, while the body hangs from straight arms


def build(entry, ctx):
    raised = entry["key"] == "invrow.invrowfeetup.none"
    if not raised and entry["key"] != "invrow.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    skin, shape = kit.Skin(ctx, P), kit.Shape(ctx, P)
    height, rest = (1.02, 0.42) if raised else (0.92, 0.0)  # the bar, and what the heels lie on
    half, reach = 0.30, 0.985 * (P.length["upperarm_l"] + P.length["lowerarm_l"]) + 0.075
    touch = (0, shape.front(1.375, 0.10) - equipment.BAR_RADIUS - 0.006, 1.375)
    heel, heels = [0.0], []  # the ankles' y; how far the skin reaches under them, for a few tilts

    def lie(tilt):
        """Straight from heels to head, the head end `tilt` degrees higher; the heels stay where they are."""
        P.reset()
        P.hips((0, 0, 1.0), pitch=-90 + tilt)
        d = Vector((0, -math.cos(rad(tilt)), -math.sin(rad(tilt))))
        for side in "lr":
            leg_by(P, side, d + Vector((SX[side] * 0.03, 0, 0)), d + Vector((SX[side] * 0.03, 0, 0)), point=8)
        ankle = P.head("foot_l")
        under = ankle.z - skin.low("foot", "calf") if not heels else float(np.interp(tilt, *heels))
        P.shift("pelvis", Vector((0, heel[0] - ankle.y, rest + 0.001 + under - ankle.z)))
        P.gaze(-90 + tilt + mix(8, 2, 0.5))

    def find(want):
        lo, hi = -12.0, 50.0
        for _ in range(26):
            mid = (lo + hi) / 2
            lie(mid)
            lo, hi = (mid, hi) if want() < height else (lo, mid)
        lie(lo)
        return lo

    high = find(lambda: kit.on_body(P, "spine_03", touch).z)
    bar_y = kit.on_body(P, "spine_03", touch).y
    heel[0] = -bar_y  # the bar over the middle of the picture

    def hang():
        for side in "lr":
            P.blade(side, *LONG)
        a = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
        return a.z + math.sqrt(reach ** 2 - a.y ** 2 - (half - 0.215) ** 2)

    low = find(hang)
    tilts = [low + (high - low) * i / 6 for i in range(7)]
    depth = []
    for tilt in tilts:
        lie(tilt)
        depth.append(P.head("foot_l").z - rest - 0.001)
    heels.extend((tilts, depth))
    bar = equipment.rack_bar(height, half=0.62)
    still = [bar]
    if raised:
        lie(high)
        y = P.head("foot_l").y
        still.append(equipment.group("Bench", [equipment.block("Seat", (0.62, 0.30, 0.08), (0, y - 0.03, rest - 0.04 + 0.006)), *[m for x in (0.22, -0.22) for m in (equipment.tube("Leg", (x, y - 0.03, rest - 0.08), (x, y - 0.03, 0.03), 0.026), equipment.tube("Foot", (x, y - 0.19, 0.026), (x, y + 0.13, 0.026), 0.026))]]))
    at, root = Vector((0, 0, height)), equipment.group("Grip", [], at=(0, 0, height))

    def pose(P, s):
        lie(mix(low, high, s))
        r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        for side in "lr":
            x = SX[side]
            pole = mix(0.55, 0.80, s) * x * (r @ kit.LEFT) - mix(0.7, 0.45, s) * (r @ kit.UP) - 0.8 * (r @ kit.FORWARD)
            P.hold(side, at + x * half * kit.LEFT, -x * kit.LEFT, pole, blade=(mix(LONG[0], 0, s), mix(LONG[1], -10, s)))
        return {}

    shaft = equipment.parts(bar)[0]
    return kit.make(ctx, pose, kit.reps(1.15, 0.25), ["back"], ["biceps", "delt_rear"], P=P, held=[kit.Held("l", shaft, root, half), kit.Held("r", shaft, root, -half)], static=still, planted=(), camera=CAMERA,
                    soft={"Seat": 0.02}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])
