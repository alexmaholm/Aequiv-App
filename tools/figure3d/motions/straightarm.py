"""Straight-arm pulldowns: nearly straight arms sweep the bar from over the head down to the thighs."""
import equipment
import kit
from cables import FACING, Line, front, two_hands
from kit import Vector, mix


def build(entry, ctx):
    if entry["key"] not in ("straightarm.base.cable", "straightarm.base.band"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    if entry["gear"] == "band":
        import bands
        rubber, bar = bands.Band((0.045, -1.05, 2.02)), None
        held, still = rubber.held(), [bands.frame(0, -1.05, 2.05)]
    else:
        line = Line((0, -1.05), 2.02)
        bar = equipment.straight_bar(half=0.27)
        held, still = kit.bar_held(bar, 0.215), line.static()

    def pose(P, s):
        kit.lower(P, 1.02, mix(0.13, 0.08, s), mix(24, 15, s), 0.14, 12, gaze=mix(8, 12, s))
        a = P.head("upperarm_l")
        at = Vector((0, a.y, a.z)) + front(mix(122, 16, s), mix(0.652, 0.597, s) - 0.012 * kit.math.sin(kit.math.pi * s))
        pole = (0.7, 0.5, mix(-0.8, 0.1, s))
        return two_hands(P, line, bar, at, 0.215, pole) if bar else rubber.lay(P, at + 0.215 * kit.LEFT, -kit.LEFT, pole)

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["back"], ["triceps"], P=P, held=held, static=still,
                    camera=FACING, allow=[("upperarm", "torso")])
