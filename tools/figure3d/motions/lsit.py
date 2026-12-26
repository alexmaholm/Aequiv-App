"""The L-sit: straight arms on two low bars, the legs held out level."""
import math

import equipment
import kit
from kit import FORWARD, SX, Vector, mix

HEIGHT, WIDE = 0.30, 0.265


def build(entry, ctx):
    if entry["key"] != "lsit.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P, tube = kit.Poser(ctx.rig), equipment.tube
    bars, roots, meshes = {}, {}, []
    for side in "lr":
        x = SX[side] * WIDE
        bars[side] = tube("Shaft", (x, -0.19, HEIGHT), (x, 0.19, HEIGHT), equipment.BAR_RADIUS, "iron")
        roots[side] = equipment.group(f"Grip_{side}", [], at=(x, 0, HEIGHT))
        roots[side].rotation_euler = (0, 0, kit.rad(90))
        meshes += [bars[side], *[tube("Leg", (x, y, HEIGHT), (x, y, 0.02), 0.014, "iron") for y in (-0.185, 0.185)], *[tube("Foot", (x - 0.13, y, 0.016), (x + 0.13, y, 0.016), 0.016, "iron") for y in (-0.185, 0.185)]]
    frame = equipment.group("Bars", meshes)

    def pose(P, s):
        P.hips((0, 0, 1.0), pitch=mix(7, 8, s))
        P.spine(14, neck=-6)
        a = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, 0.045 - a.y, HEIGHT + 0.592 - a.z + mix(-0.002, 0.003, s))))
        for side in "lr":
            x = SX[side]
            P.hold(side, Vector((x * WIDE, 0, HEIGHT)), FORWARD, Vector((x * 0.3, 1, 0)), blade=(-6, 4))
            hip = P.head(f"thigh_{side}")
            line = Vector((-x * 0.035, -1, mix(0.035, 0.055, s))).normalized()
            P.leg(side, hip + 0.993 * (P.length["thigh_l"] + P.length["calf_l"]) * line, Vector((0, 0.05, 1)))
            P.foot(side, 0, -90 + 28 + math.degrees(math.asin(-line.z)) * -1)
        return {}

    held = [kit.Held(s, bars[s], roots[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.hold(3.0), ["abs"], ["quads", "triceps", "obliques"], P=P, held=held, static=[frame], planted=(), camera=Vector((-2.7, -3.0, 0.7)),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg"), ("arm", "torso"), ("arm", "leg")])
