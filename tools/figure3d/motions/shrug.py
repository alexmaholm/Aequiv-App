"""Shrugs: straight arms, the shoulders lift towards the ears."""
import equipment
import kit
from kit import FORWARD, Vector, direction, mix

UP = 27  # degrees the shoulder blades lift: about 7 cm at the shoulder


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        return {gear[side]: P.carry(side, direction(14, 1, side), direction(11, 4, side), FORWARD, blade=(UP * s, 0))
                for side in "lr"}

    return kit.make(ctx, pose, kit.reps(0.8, 0.5), ["traps"], ["forearms"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def barbell(ctx):
    bar = equipment.barbell(plate=0.2)
    half = 0.27

    def pose(P, s):
        kit.stand(P)
        rest = P.head("upperarm_l").z
        P.blade("l", UP * s)
        lifted = P.head("upperarm_l").z - rest
        P.blade("l", -UP * s)
        at = Vector((0, -0.205, 0.955 + lifted))
        return {bar: kit.on_bar(P, at, half, (0.7, 0.7, -0.2), blade=(UP * s, 0))}

    return kit.make(ctx, pose, kit.reps(0.8, 0.5), ["traps"], ["forearms"], held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "shrug.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "shrug.base.barbell":
        return barbell(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
