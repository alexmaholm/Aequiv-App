"""Jumping jacks: the feet spring out as the arms swing up, and in again on the way back."""
import math

import hands
import keys
import kit
from kit import SX, Vector, direction, mix


def jack(ctx, seal=False):
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")

    def pose(P, s):
        air = math.sin(math.pi * s) ** 2  # off the floor halfway, in both directions
        soft = 0.035 * (1 - air)
        width = mix(0.085, 0.40, s)
        drop = kit.HIP - 0.0796 - math.sqrt((kit.HIP - 0.0796) ** 2 - (width - 0.10) ** 2)
        P.hips((0, -0.01, kit.HIP - drop - soft + 0.07 * air), pitch=3)
        P.gaze(3)
        for side in "lr":
            keys.step(P, side, width, 0.0, 0.055 * air, 6 + 22 * air, toes=mix(6, 20, s), knee=(0.25, -1, 0))
            x = SX[side]
            if seal:  # straight arms at the height of the chest: together in front, wide apart
                wide = mix(84, 6, 1 - s)
                f = Vector((x * math.sin(kit.rad(wide)), -math.cos(kit.rad(wide)), -0.06)).normalized()
                P.stretch(side, f, Vector((x * 0.6, 0.4, -1)), reach=0.975)
                fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
                P.hand(side, fore, Vector((-x * math.cos(kit.rad(wide)), -math.sin(kit.rad(wide)), 0)))
            else:
                lift = mix(12, 158, s)
                f = direction(lift, 5 + 6 * math.sin(math.pi * s), side)
                P.stretch(side, f, Vector((0, 1, -0.2)), reach=0.965)
                fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
                P.hand(side, fore, kit.mixv(Vector((-x, 0, 0)), Vector((0, -1, 0)), kit.ease(s)) if s < 1 else Vector((0, -1, 0)))
        return {}

    work = ["calves", "shoulders", "glute_side"] if not seal else ["calves", "chest", "delt_rear"]
    return kit.make(ctx, pose, kit.reps(0.46, 0.07, 0.07), work, ["quads", "adductors"], P=P, planted=(), allow=[("upperarm", "torso"), ("arm", "torso"), ("leg", "torso"), ("hand", "hand")],
                    jerk=keys.FLING, flies=True)


def build(entry, ctx):
    return jack(ctx, seal="seal" in entry["key"])
