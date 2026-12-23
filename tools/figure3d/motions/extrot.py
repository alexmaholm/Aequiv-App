"""Turning the forearm out against a pull across the body, the elbow still at the side."""
import math

import bands
import equipment
import hands
import kit
from cables import Line
from kit import UP, Vector, direction, mix, rad
from motions.lunge import arms_down

HANDLE = 0.11


def build(entry, ctx):
    if entry["key"] not in ("extrot.base.band", "extrot.base.cable"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="l")
    at = (1.20, -0.30)
    if entry["gear"] == "band":
        post = bands.frame(0, at[1], 1.24)
        post.location.x += at[0]
        line, still = Line(exit_=(*at, 1.18), cable=equipment.cable("Band", bands.THICK, "band")), [post]
    else:
        line = Line(at, 1.18)
        still = line.static()
    grip = equipment.handle()

    def pose(P, s):
        kit.stand(P)
        arms_down(P, sides="l")
        turn = rad(mix(-44, 58, s))  # the forearm, from across the belly to out at the side
        fore = Vector((-math.sin(turn), -math.cos(turn), 0.02))
        m = P.carry("r", direction(8, mix(14, 3, s), "r"), fore, UP, blade=(0, mix(3, -7, s)))
        root = line.frame(m.translation, UP)
        return {grip: root, **line.lay(root, HANDLE)}

    return kit.make(ctx, pose, kit.reps(1.0, 0.4), ["delt_rear@r", "delt_side@r"], ["upper_back@r"], P=P, held=[kit.Held("r", equipment.parts(grip)[0], grip)],
                    static=still, allow=[("upperarm", "torso"), ("arm", "torso")])
