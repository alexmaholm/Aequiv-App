"""Wall sit: the back flat against a wall, the thighs level, the shins upright."""
import equipment
import hands
import kit
from kit import SX, Vector, mix
from motions.lunge import arms_down


def build(entry, ctx):
    if entry["key"] != "wallsit.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    skin = kit.Skin(ctx, P)
    level = kit.ANKLE + P.length["calf_l"] + 0.004

    def pose(P, s):
        P.reset()
        P.hips((0, 0, level - 0.003 * s), pitch=-1.5)
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * 0.13, -P.length["thigh_l"] + 0.004, kit.ANKLE)), Vector((x * 0.05, -1, 0.4)))
            P.foot(side, 6)
        P.gaze(4)
        arms_down(P, out=13)
        return {}

    pose(P, 0)
    back = max(p.y for p in skin.points("pelvis", "spine", "clavicle"))
    wall = equipment.group("Wall", [equipment.block("Board", (0.95, 0.05, 1.55), (0, back + 0.024, 0.775), "wall", 0.012)])
    return kit.make(ctx, pose, kit.hold(2.6), ["quads"], ["glutes", "hams"], P=P, static=[wall], camera=Vector((-3.0, -2.7, 0.7)),
                    soft={"Board": 0.008}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "leg")])
