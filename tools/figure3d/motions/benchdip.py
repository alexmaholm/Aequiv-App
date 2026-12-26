"""Bench dips: the heels of the hands on the bench behind the body, the hips go down in front of it."""
import math

import equipment
import hands
import kit
from kit import FORWARD, SX, Vector, mix

CAMERA = Vector((-3.0, -2.7, 0.9))
TOP, EDGE = 0.44, 0.16


def build(entry, ctx):
    if entry["key"] not in ("benchdip.base.none", "benchdip.straight.none"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    straight = "straight" in entry["key"]  # the legs long, on the heels
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    bench = equipment.group("Bench", [equipment.block("Seat", (1.0, 0.32, 0.09), (0, EDGE + 0.16, TOP - 0.045)),
                                      *[equipment.tube("Leg", (x, EDGE + 0.16, TOP - 0.09), (x, EDGE + 0.16, 0.03), 0.028) for x in (-0.36, 0.36)],
                                      *[equipment.tube("Foot", (x, EDGE - 0.02, 0.026), (x, EDGE + 0.34, 0.026), 0.026) for x in (-0.36, 0.36)]])
    hand = Vector((0.235, EDGE + 0.075, TOP + wrist))
    trunk = P.head("upperarm_l").z - P.hip_middle().z
    P.foot("l", 9, -52)
    heel = Vector((0.10, -0.890, P.head("foot_l").z - skin.low("foot_l", "ball_l")))  # the ankles, with the heels on the floor
    leg = 0.985 * (P.length["thigh_l"] + P.length["calf_l"])

    def pose(P, s):
        lean = mix(-4, 6, s)
        y = mix(-0.030, 0.030, s) if straight else mix(0.050, 0.020, s)
        for _ in range(3 if straight else 1):  # long legs turn about the heels, so how high the hips are gives how far back they are
            P.reset()
            P.hips((0, y, hand.z + 0.48 - trunk), pitch=lean)
            a = P.head("upperarm_l")
            high = math.sqrt((0.996 * (P.length["upperarm_l"] + P.length["lowerarm_l"])) ** 2 - (hand.y - a.y) ** 2 - (hand.x - a.x) ** 2)
            P.shift("pelvis", Vector((0, 0, hand.z + mix(high, 0.30, s) - a.z)))
            hip = P.head("thigh_l")
            y += heel.y + math.sqrt(leg ** 2 - (hip.z - heel.z) ** 2 - (hip.x - heel.x) ** 2) - hip.y
        for side in "lr":
            x = SX[side]
            if straight:
                P.leg(side, Vector((x * heel.x, heel.y, heel.z)), Vector((x * 0.10, -0.2, 1)))
                P.foot(side, 9, -52)
            else:
                P.leg(side, Vector((x * 0.13, -0.70, kit.ANKLE)), Vector((x * 0.15, -0.6, 1)))
                P.foot(side, 8)
            kit.palm(P, side, Vector((x * hand.x, hand.y, hand.z)), Vector((x * 0.10, 1, 0.1)), 12, blade=(mix(0, 27, s), mix(0, 12, s)))
        P.gaze(4)
        return {}

    return kit.make(ctx, pose, kit.reps(1.1, 0.2), ["triceps"], ["chest", "delt_front"], P=P, static=[bench], camera=CAMERA,
                    planted=("foot_l", "foot_r", "hand_l", "hand_r"), slack=0.006, on={"hand_l": TOP, "hand_r": TOP}, soft={"Seat": 0.004},
                    allow=[("upperarm", "torso"), ("leg", "torso")])
