"""Front raises: the arms rise straight forward to shoulder height."""
import equipment
import kit
from kit import LEFT, SX, UP, Vector, direction, mix


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        a = mix(22, 90, s)
        return {gear[side]: P.carry(side, direction(mix(9, 3, s), a, side), direction(mix(9, 1, s), a + 9, side),
                                    -SX[side] * LEFT, blade=(kit.follow_blade(a), mix(0, 6, s))) for side in "lr"}

    return kit.make(ctx, pose, kit.reps(), ["delt_front", "delt_side"], ["chest"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def barbell(ctx):
    bar = equipment.barbell(plate=0.13, half=0.42)
    half = 0.215

    def pose(P, s):
        kit.stand(P)
        a = kit.rad(mix(19, 88, s))
        shoulder = P.head("upperarm_l")
        r = mix(0.590, 0.620, s) - 0.012 * kit.math.sin(kit.math.pi * s)  # the elbows never lock on the way
        at = Vector((0, shoulder.y - r * kit.math.sin(a) - 0.02, shoulder.z - r * kit.math.cos(a) + mix(0, 0.03, s)))
        return {bar: kit.on_bar(P, at, half, (0.5, 0.6, -0.6))}

    return kit.make(ctx, pose, kit.reps(), ["delt_front", "delt_side"], ["chest"], held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "front.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "front.base.barbell":
        return barbell(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
