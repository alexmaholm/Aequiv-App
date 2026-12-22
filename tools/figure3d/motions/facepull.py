"""Face pulls: the rope comes to the forehead, the elbows high and wide, the hands beside the ears."""
import kit
from cables import FACING, Line, Rope
from kit import Vector, mix, mixv


def build(entry, ctx):
    if entry["key"] != "facepull.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    line = Line((0, -1.35), 1.80)
    rope = Rope(line)

    def pose(P, s):
        kit.stand(P, pitch=-2 * s)
        a = P.head("upperarm_l")
        far, near = Vector((0.075, a.y - 0.565, a.z + 0.13)), Vector((0.245, a.y - 0.20, a.z + 0.15))
        at = far.lerp(near, s)
        return rope.lay(P, at, mixv((0.1, 0.35, 1), (0.35, 0.9, 0.55), s), mixv((1, 0.1, -0.5), (1, 0.55, -0.15), s))

    return kit.make(ctx, pose, kit.reps(1.05, 0.4), ["delt_rear", "upper_back"], ["traps", "biceps"], P=P, held=rope.held(), static=line.static(),
                    camera=FACING, allow=[("upperarm", "torso")])
