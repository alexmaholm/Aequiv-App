"""The cable crunch: on the knees, the rope held at the head, the back rolls the elbows down towards the thighs."""
import kit
from cables import FACING, Line, Rope
from floorwork import Kneeling
from kit import Vector, mix


def build(entry, ctx):
    if entry["key"] != "kneelcrunch.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    body = Kneeling(ctx, width=0.13)
    P = body.P
    line = Line((0, -1.02), 2.0)
    rope = Rope(line, thumb_in=True, slack=0.14)

    def pose(P, s):
        body.pose(back=mix(2, 13, s), pitch=mix(14, 30, s))
        P.spine(mix(6, 50, s), neck=mix(4, -20, s))  # the head stays behind the rope: rolled further in, the cable would run through it
        head = P.M["head"].to_3x3() @ P.base["head"].to_3x3().inverted()
        at = kit.on_body(P, "head", (0.110, -0.160, 1.850))  # the left hand, in front of the forehead
        return rope.lay(P, at, head @ Vector((-0.50, -0.75, 0.45)), head @ Vector((0.35, -1, -0.6)), blade=(6, 12))

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["abs"], ["obliques"], P=P, held=rope.held(), static=line.static(), camera=FACING, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("arm", "head"), ("hand", "head"), ("arm", "leg"), ("upperarm", "leg")])
