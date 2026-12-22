"""Overhead triceps extensions: the upper arms point up beside the head, the forearms fold back and straighten."""
import math

import equipment
import kit
from kit import FORWARD, SX, Vector, mix, rad


def dumbbells(ctx):
    P = kit.Poser(ctx.rig)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out = {}
        for side in "lr":
            x = SX[side]
            lean = rad(mix(12, 4, s))  # the upper arm, a little in front of straight up
            fold = rad(mix(112, 9, s))  # never quite straight: the elbow keeps pointing forward
            upper = Vector((x * mix(0.10, 0.02, s), -math.sin(lean), math.cos(lean)))
            fore = Vector((x * mix(-0.02, 0.02, s), math.sin(fold - lean), math.cos(fold - lean)))
            thumb = Vector((0, math.cos(fold - lean), -math.sin(fold - lean)))
            out[gear[side]] = P.carry(side, upper, fore, thumb, blade=(kit.BLADE_MAX, 0), pole=FORWARD)
        return out

    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["triceps"], ["forearms"], P=P, held=kit.each_held(gear),
                    camera=Vector((-2.6, -3.2, 0.45)), allow=[("upperarm", "torso"), ("arm", "torso")])


def rope(ctx):
    """The back to a high-low pulley: the rope passes over the head."""
    from cables import Line, Rope
    P = kit.Poser(ctx.rig)
    line = Line((0, 1.05), 1.66)
    ends = Rope(line, thumb_in=True)

    def pose(P, s):
        kit.lower(P, 1.03, 0.05, 14, 0.15, 12, gaze=10)
        up = kit.follow_blade(150)
        P.blade("l", up)
        a = P.head("upperarm_l")  # where the shoulder is with the arm up
        P.blade("l", -up)
        lean, fold = rad(mix(30, 26, s)), rad(mix(108, 12, s))
        elbow = a + 0.265 * Vector((mix(0.06, -0.06, s), -math.sin(lean), math.cos(lean)))
        fore = Vector((0, math.sin(fold - lean), math.cos(fold - lean)))
        at = elbow + mix(0.335, 0.318, s) * fore
        thumb = Vector((0, math.cos(fold - lean), -math.sin(fold - lean)))  # thumbs to the cable, knobs at the little fingers
        return ends.lay(P, (mix(0.13, 0.17, s), at.y, at.z), thumb, (0.5, -1, 0.4), blade=(up, 0))

    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["triceps"], ["forearms"], P=P, held=ends.held(), static=line.static(),
                    camera=Vector((-3.1, -2.4, 0.55)), allow=[("upperarm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "overheadtri.base.dumbbell":
        return dumbbells(ctx)
    if key == "overheadtri.base.cable":
        return rope(ctx)
    raise NotImplementedError(f"{key}: not made yet")
