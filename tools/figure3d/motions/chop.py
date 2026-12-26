"""The side to a cable or a band, both hands on one handle: turning with it, or holding against it."""
import math

import bands
import equipment
import kit
from cables import Line
from kit import SX, UP, Vector, mix, rad

SIDE, AHEAD = 1.25, -0.85  # the tower: to its left, and so far ahead that the cable runs in front of the arms
LONGER = 0.05  # straps that reach past the wrists
HANDLE = 0.11 + LONGER
HALF, WIDTH = 0.046, 0.24  # the hands, one over the other, on a handle with room for both


def two_on_one(P, line, grip, at, thumb, pole, blade=None):
    """The left hand on the thumb end of the handle, the right hand under it."""
    thumb = thumb.normalized()
    for side in "lr":
        P.hold(side, at + SX[side] * HALF * thumb, thumb, Vector((SX[side] * pole[0], pole[1], pole[2])), blade=blade)
    m = line.frame(at, thumb)
    return {grip: m, **line.lay(m, HANDLE)}


def gear(band, y, height):
    if band:
        post = bands.frame(0, y, height + 0.06)
        post.location.x += SIDE
        return Line(exit_=(SIDE, y, height), cable=equipment.cable("Band", bands.THICK, "band")), [post]
    line = Line((SIDE, y), height)
    return line, line.static()


def held(grip):
    return [kit.Held(s, equipment.parts(grip)[0], grip, SX[s] * HALF) for s in "lr"]


def hold_out(ctx, band=False):
    """The pull comes from the side: the hands go out from the chest and nothing else may turn."""
    P = kit.Poser(ctx.rig)
    line, still = gear(band, -0.40, 1.34)
    grip = equipment.handle(width=WIDTH, longer=LONGER)

    def pose(P, s):
        kit.lower(P, 1.01, 0.05, 6, 0.19, 12, gaze=6)
        at = Vector((0, mix(-0.297, -0.555, s), mix(1.29, 1.345, s)))
        return two_on_one(P, line, grip, at, UP, (0.8, 0.4, -0.85))

    return kit.make(ctx, pose, kit.reps(1.0, 0.6 if band else 2.0), ["obliques", "abs"], ["delt_front", "chest"], P=P, held=held(grip), static=still,
                    allow=[("upperarm", "torso"), ("hand", "hand"), ("arm", "arm")])


def chop(ctx, up):
    """Long arms sweep from one side to the other as the trunk turns: down across the body, or `up`. The foot by the
    tower turns with the hips on its ball."""
    P = kit.Poser(ctx.rig)
    kit.feet(P, 0.22, 14)
    ball = P.head("ball_l")
    line, still = gear(False, AHEAD, 0.16 if up else 2.0)
    grip = equipment.handle(width=WIDTH, longer=LONGER)
    first, last = ((-41, 34) if up else (30, -42))

    def pose(P, s):
        low = 1 - s if up else s
        turn = mix(1, -1, s)
        P.hips((0, 0.05, mix(1.02, 0.95, low)), pitch=mix(6, 17, low), yaw=12 * turn - 8 * s * s)
        P.gaze(mix(-4, 22, low))
        kit.feet(P, 0.22, 14)
        toes = mix(14, -30, s * s)
        P.on_toes("l", (ball.x, ball.y, ball.z), 26 * s * s, toes, Vector((math.sin(rad(toes)), -math.cos(rad(toes)), 0)))
        P.turn("spine_01", kit.Quaternion(UP, rad(28 * turn)))
        mid = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
        az, el = rad(42 * turn - 8 * s * s), rad(mix(first, last, s))
        d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
        at = mid + 0.600 * d
        c = (line.exit - at).normalized()
        thumb = c.cross(d).normalized()
        return two_on_one(P, line, grip, at, thumb if thumb.z > 0 else -thumb, (0.9, 0.5, -0.8))

    return kit.make(ctx, pose, kit.reps(1.1, 0.25), ["obliques"], ["abs", "shoulders"], P=P, held=held(grip), static=still,
                    planted=("foot_r", "ball_r", "ball_l"), allow=[("arm", "torso"), ("hand", "hand"), ("arm", "arm"), ("hand", "arm")])


def build(entry, ctx):
    key = entry["key"]
    if key in ("chop.base.band", "pallof.base.cable"):
        return hold_out(ctx, key.endswith("band"))
    if key in ("chop.base.cable", "chop.choplow.cable"):
        return chop(ctx, up="low" in key)
    raise NotImplementedError(f"{key}: not made yet")
