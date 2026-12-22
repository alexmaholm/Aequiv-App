"""Straight-arm pulldowns: nearly straight arms sweep the bar from over the head down to the thighs."""
import equipment
import kit
from cables import FACING, Line, front, two_hands
from kit import Vector, mix


def build(entry, ctx):
    if entry["key"] != "straightarm.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    line = Line((0, -1.05), 2.02)
    bar = equipment.straight_bar(half=0.27)

    def pose(P, s):
        kit.lower(P, 1.02, mix(0.13, 0.08, s), mix(24, 15, s), 0.14, 12, gaze=mix(8, 12, s))
        a = P.head("upperarm_l")
        at = Vector((0, a.y, a.z)) + front(mix(122, 16, s), mix(0.652, 0.597, s) - 0.012 * kit.math.sin(kit.math.pi * s))
        return two_hands(P, line, bar, at, 0.215, (0.7, 0.5, mix(-0.8, 0.1, s)))

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["back"], ["triceps"], P=P, held=kit.bar_held(bar, 0.215), static=line.static(),
                    camera=FACING, allow=[("upperarm", "torso")])
