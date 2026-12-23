"""The handstand against a wall: the hands on the floor, the heels resting on the wall, one straight line."""
import math

import equipment
import hands
import kit
from kit import SX, Vector, mix


def build(entry, ctx):
    if entry["key"] != "handstand.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    arm = 0.994 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
    wide, lean = 0.235, 6.5  # degrees from upright, the feet towards the wall

    def pose(P, s):
        P.reset()
        P.hips((0, 0, 1.2), pitch=180 + lean, yaw=180)  # upside down with the back to the wall, so the left hand is to the right
        P.spine(0, neck=mix(-16, -18, s))
        for side in "lr":
            P.blade(side, 28, 0)
        a = P.head("upperarm_l")
        for side in "lr":
            P.blade(side, -28, 0)
        high = math.sqrt(arm ** 2 - (wide - abs(a.x)) ** 2) + mix(-0.003, 0.003, s)
        P.shift("pelvis", Vector((0, -a.y, wrist + high - a.z)))
        for side in "lr":
            x, hip = -SX[side], P.head(f"thigh_{side}")
            line = Vector((-x * 0.035, math.sin(kit.rad(lean)), math.cos(kit.rad(lean)))).normalized()
            P.leg(side, hip + 0.994 * (P.length["thigh_l"] + P.length["calf_l"]) * line, Vector((0, -1, 0.05)))
            turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
            P.orient(f"foot_{side}", turn @ kit.Matrix.Rotation(kit.rad(28), 3, "X") @ P.flat_foot(side))
            kit.palm(P, side, Vector((x * wide, 0.0, wrist)), Vector((x, -0.35, 0)), 8, blade=(28, 0), forward=kit.BACK)
        return {}

    pose(P, 0.5)
    y = max(p.y for p in skin.points("foot", "calf")) + 0.001
    wall = equipment.group("Wall", [equipment.block("Wall", (1.5, 0.06, 2.35), (0, y + 0.03, 1.175), "wall", 0.004)])
    return kit.make(ctx, pose, kit.hold(3.0), ["shoulders"], ["triceps", "core", "traps"], P=P, static=[wall], planted=("hand_l", "hand_r"), slack=0.006,
                    allow=[("upperarm", "torso"), ("upperarm", "head"), ("leg", "leg")])
