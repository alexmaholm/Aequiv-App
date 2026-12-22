"""Triceps pushdowns: the elbows stay at the sides, the forearms go down until the arms are straight."""
import equipment
import kit
from cables import FACING, Line, front, two_hands
from kit import Vector, mix


def build(entry, ctx):
    if entry["key"] != "triceps.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.80), 2.02)
    bar = equipment.straight_bar(half=0.25)

    def pose(P, s):
        kit.stand(P, width=0.13, pitch=9, back=0.03)
        a = P.head("upperarm_l")
        elbow = Vector((0, a.y, a.z)) + front(19, 0.262)
        at = elbow + front(mix(112, 23, s), 0.257 + 0.080)
        return two_hands(P, line, bar, at, 0.19, (0.75, 0.8, mix(-0.5, 0.1, s)), blade=(0, 0))

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["triceps"], ["forearms"], P=P, held=kit.bar_held(bar, 0.19), static=line.static(),
                    camera=FACING, allow=[("upperarm", "torso")])
