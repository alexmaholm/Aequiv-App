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
    rope = Rope(line, thumb_in=True, slack=0.12)

    def pose(P, s):
        body.pose(back=mix(2, 13, s), pitch=mix(14, 38, s))
        P.spine(mix(6, 62, s), neck=mix(6, 14, s))
        head = P.M["head"].to_3x3() @ P.base["head"].to_3x3().inverted()
        at = kit.on_body(P, "head", (0.150, -0.105, 1.640))  # the left hand, beside the forehead
        return rope.lay(P, at, head @ Vector((-0.10, -0.42, 1)), head @ Vector((0.55, -0.6, -1)), blade=(6, 12))

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["abs"], ["obliques"], P=P, held=rope.held(), static=line.static(), camera=FACING, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("arm", "head"), ("hand", "head"), ("arm", "leg"), ("upperarm", "leg")])
