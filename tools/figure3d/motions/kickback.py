"""Triceps kickbacks: bent over, the upper arms still along the body, the forearms straighten back."""
import equipment
import kit
from kit import LEFT, SX, Vector, mix

CAMERA = Vector((-3.4, -2.2, 0.9))


def build(entry, ctx):
    if entry["key"] != "kickback.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        def place(back):
            kit.knee_bend(P, back, 60, 26, 0.112, 3, gaze=26)
            out = {}
            for side in "lr":
                x = SX[side]
                # along the ribs: back and a little up from the shoulder
                upper = Vector((x * 0.36, 0.83, -0.40)).normalized()
                a = kit.rad(mix(-62, 24, s))  # the forearm: hanging a little forward, then in line with the upper arm
                fore = Vector((x * 0.04, kit.math.sin(a + kit.rad(38)), -kit.math.cos(a + kit.rad(38))))
                thumb = fore.cross(LEFT).normalized()
                out[gear[side]] = P.carry(side, upper, fore, thumb if thumb.y < 0 or s > 0.3 else thumb, blade=(0, -8))
            return out, [(6, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.0, 0.4), ["triceps"], ["delt_rear"], held=kit.each_held(gear), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])
