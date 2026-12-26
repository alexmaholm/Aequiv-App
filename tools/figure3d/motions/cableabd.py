"""Standing cable abduction: a strap round the right ankle, the straight leg goes out to the side."""
import math

import equipment
import kit
import machines
from cables import Cuff, Line
from kit import Vector, mix, rad


def build(entry, ctx):
    if entry["key"] != "cableabd.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    import hands
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="r")
    line, skin = Line((0.62, -0.135), pulley=0.13, height=1.50), kit.Skin(ctx, P)

    def stand(s):
        P.reset()
        P.hips((0.035, 0.0, kit.HIP - 0.006), roll=mix(0, 7, s))
        P.gaze(2)
        P.leg("l", Vector((0.085, 0.03, kit.ANKLE)), Vector((0.1, -1, 0)))
        P.foot("l", 8)
        a, ahead = rad(mix(3, 35, s)), rad(mix(8.5, 5, s))
        d = Vector((-math.sin(a) * math.cos(ahead), -math.sin(ahead), -math.cos(a) * math.cos(ahead)))
        machines.leg_by(P, "r", d, d + Vector((0.012, 0.045, 0)), point=2)

    stand(0)
    cuff = Cuff(P, skin, "r", Vector((1, 0, 0)))
    at = Vector((0.515, -0.135, 1.16))
    shaft = equipment.tube("Shaft", at - Vector((0, 0, 0.078)), at + Vector((0, 0, 0.078)), equipment.BAR_RADIUS, "iron")
    grip = equipment.group("Grip_l", [])
    grips = equipment.group("Handles", [shaft, *[equipment.tube("Stub", at + Vector((0, 0, z)), (0.62, -0.135, at.z + z), 0.010, "steel") for z in (0.074, -0.074)]])

    def pose(P, s):
        stand(s)
        P.hold("l", at, kit.UP, Vector((0.35, 0.7, -0.8)), blade=(0, 2))
        kit.hang(P, "r", kit.direction(mix(16, 42, s), 4, "r"), kit.FORWARD, out=12)  # out of the way of the leg
        return {grip: kit.bar_matrix(at, kit.UP), **cuff.lay(line)}

    return kit.make(ctx, pose, kit.reps(1.05, 0.3), ["glute_side@r"], ["glutes@r"], P=P, held=[kit.Held("l", shaft, grip)], static=[*line.static(), grips], planted=("foot_l", "ball_l"),
                    soft={"Cuff": 0.012, "Ring": 0.01}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg"), ("arm", "torso")])
