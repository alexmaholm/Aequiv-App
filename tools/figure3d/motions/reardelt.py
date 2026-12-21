"""Reverse flyes: bent over with a flat back, the softly bent arms open out to the sides."""
import equipment
import kit
from kit import FORWARD, LEFT, SX, Vector, mix

CAMERA = Vector((-2.6, -3.2, 1.3))


def bent(ctx, lean=66):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        def place(back):
            kit.knee_bend(P, back, lean, 26, 0.14, 10, gaze=0.55 * lean)
            out = {}
            a = mix(4, 84, s)
            for side in "lr":
                x = SX[side]
                upper = Vector((x * kit.math.sin(kit.rad(a)), -0.10, -kit.math.cos(kit.rad(a))))
                b = a - 14
                fore = Vector((x * kit.math.sin(kit.rad(b)), -0.16, -kit.math.cos(kit.rad(b))))
                out[gear[side]] = P.carry(side, upper, fore, FORWARD, blade=(0, mix(14, -12, s)))
            return out, [(8, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.1), ["delt_rear", "upper_back"], ["traps"], held=kit.each_held(gear), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] == "reardelt.bentrevfly.dumbbell":
        return bent(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
