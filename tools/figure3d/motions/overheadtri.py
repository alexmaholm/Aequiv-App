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


def band(ctx):
    """The back foot stands on the band: it comes up behind the back to both hands."""
    from bands import Band, piece
    P = kit.Poser(ctx.rig)
    foot = (0.05, 0.44, 0.03)
    rubber = Band(foot)

    def pose(P, s):
        P.reset()
        P.hips((0, 0.09, 0.985), pitch=2)
        P.gaze(4)
        P.leg("l", Vector((0.12, -0.16, kit.ANKLE)), Vector((0.05, -1, 0)))
        P.foot("l", 6)
        P.on_toes("r", (-0.11, 0.26, kit.BALL + 0.005), 34, 6, Vector((-0.05, -1, 0)))
        up = kit.follow_blade(150)
        out = {}
        for side in "lr":
            x = SX[side]
            lean, fold = rad(mix(10, 4, s)), rad(mix(104, 9, s))
            upper = Vector((x * mix(0.10, 0.03, s), -math.sin(lean), math.cos(lean)))
            fore = Vector((x * mix(-0.10, -0.02, s), math.sin(fold - lean), math.cos(fold - lean)))
            m = P.carry(side, upper, fore, Vector((0, math.cos(fold - lean), -math.sin(fold - lean))), blade=(up, 0), pole=FORWARD)
            root = rubber.lines[side].frame(m.translation, m.to_3x3().col[0])
            out |= {rubber.grips[side]: root, **rubber.lines[side].lay(root, 0.11)}
        return out

    under = piece("Under", (0.05, 0.44, 0.03), (-0.11, 0.27, 0.012), (-0.05, 0.44, 0.03))
    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["triceps"], ["forearms"], P=P, held=rubber.held(), static=[under], soft={"Under": 0.014},
                    camera=Vector((-3.0, -2.6, 0.55)), planted=("foot_l", "ball_l", "ball_r"), allow=[("upperarm", "torso"), ("arm", "torso")])


def katana(ctx, side="r"):
    """The side to a low pulley: the far hand draws the handle from the other hip, the elbow comes up, and the arm straightens over the head."""
    import hands
    import keys
    from cables import Line
    from motions.lunge import arms_down
    P = kit.Poser(ctx.rig)
    x, other = SX[side], "l" if side == "r" else "r"
    hands.use(P, "loose", sides=other)
    line = Line((-x * 1.0, -0.62), 0.16)
    grip = equipment.handle()
    way = keys.tracks({"upper": {0.0: (-0.22, -0.60, -0.77), 0.16: (0.55, -0.70, -0.12), 0.32: (0.70, -0.52, 0.48), 0.60: (0.30, -0.16, 0.94)},
                       "fore": {0.0: (-0.86, -0.28, -0.42), 0.16: (-0.93, -0.36, 0.05), 0.32: (-0.72, -0.40, 0.56), 0.60: (0.26, -0.14, 0.955)}}, smooth=("upper", "fore"))

    def pose(P, s):
        kit.stand(P)
        arms_down(P, sides=other)
        v = way(0.60 * s)
        upper, fore = (Vector((x * d[0], d[1], d[2])).normalized() for d in (v["upper"], v["fore"]))
        lift = math.degrees(math.acos(max(-1.0, min(1.0, -upper.z))))
        near = P.head(f"upperarm_{side}") + 0.27 * upper + 0.33 * fore
        pull = (line.exit - near).normalized()
        thumb = -x * fore.cross(pull)  # square to the forearm and to the cable
        thumb = (thumb - thumb.dot(pull) * pull).normalized()
        m = P.carry(side, upper, fore, thumb, blade=(kit.follow_blade(lift), 0), square=False)
        g = line.frame(m.translation, thumb)
        return {grip: g, **line.lay(g, 0.11)}

    return kit.make(ctx, pose, kit.reps(1.3, 0.3), [f"triceps@{side}"], [f"delt_rear@{side}", f"delt_side@{side}"], P=P, held=[kit.Held(side, equipment.parts(grip)[0], grip)],
                    static=line.static(), allow=[("upperarm", "torso"), ("upperarm", "head")], jerk=9)


def build(entry, ctx):
    key = entry["key"]
    if key == "overheadtri.katana.cable":
        return katana(ctx)
    if key == "overheadtri.base.dumbbell":
        return dumbbells(ctx)
    if key == "overheadtri.base.band":
        return band(ctx)
    if key == "overheadtri.base.cable":
        return rope(ctx)
    raise NotImplementedError(f"{key}: not made yet")
