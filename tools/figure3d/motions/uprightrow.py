"""Upright rows: the hands travel up close to the body, the elbows lead out and up."""
import equipment
import kit
from kit import LEFT, SX, Vector, mix, mixv


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out = {}
        for side in "lr":
            x = SX[side]
            at = Vector((x * 0.20, mix(-0.236, -0.262, min(1, 1.6 * s)), mix(0.985, 1.40, s)))
            P.hold(side, at, -x * LEFT, mixv((x, 0.3, 0.1), (x, 0.05, 0.75), s))
            out[gear[side]] = kit.bar_matrix(at, -x * LEFT)
        return out

    return kit.make(ctx, pose, kit.reps(), ["delt_side", "delt_front", "traps"], ["biceps"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def cable(ctx):
    """A straight bar from a low pulley in front, up along the body with the elbows leading."""
    from cables import FACING, Line, two_hands
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.92), 0.16)
    bar = equipment.straight_bar(half=0.25)

    def pose(P, s):
        kit.stand(P)
        at = Vector((0, mix(-0.250, -0.262, min(1, 1.6 * s)), mix(0.990, 1.385, s)))
        return two_hands(P, line, bar, at, 0.175, mixv((1, 0.3, 0.1), (1, 0.05, 0.75), s))

    return kit.make(ctx, pose, kit.reps(), ["delt_side", "delt_front", "traps"], ["biceps"], P=P, held=kit.bar_held(bar, 0.175), static=line.static(),
                    camera=FACING, allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "uprightrow.base.cable":
        return cable(ctx)
    if entry["key"] == "uprightrow.base.dumbbell":
        return dumbbells(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
