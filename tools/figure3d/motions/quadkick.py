"""On all fours: hands under the shoulders, knees under the hips, one leg works."""
import math

import hands
import kit
from kit import FORWARD, SX, Vector, mix

CAMERA = Vector((-3.0, -2.5, 1.1))


class Fours:
    """The all-fours stance, with the knees, shins and palms laid on the floor."""

    def __init__(self, ctx):
        self.P = P = kit.Poser(ctx.rig)
        hands.use(P, "flat")
        self.skin = skin = kit.Skin(ctx, P)
        kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
        self.wrist = skin.under("hand_l", *kit.HAND) - 0.001
        self.knee, self.ankle, self.hand_y = 0.07, 0.05, -0.47
        for _ in range(3):  # drop the knee and the foot until each just touches
            self.pose()
            self.knee += -skin.low("thigh", "calf") - 0.001
            self.ankle += -skin.low("foot", "ball") - 0.001
        self.pose()
        self.hand_y = P.head("upperarm_l").y - 0.01
        self.pose()

    def pose(self, lean=0.0):
        """`lean` slides the body over the standing knee (metres to its left)."""
        P = self.P
        P.reset()
        thigh = P.length["thigh_l"]
        hip = self.knee + thigh * 0.998
        arm = self.wrist + 0.994 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
        trunk = P.head("upperarm_l").z - P.hip_middle().z
        pitch = 90 + math.degrees(math.asin((hip - arm) / trunk)) - 3.3
        P.hips((lean, 0, hip), pitch=pitch)
        P.gaze(74)
        for side in "lr":
            x = SX[side]
            knee = Vector((x * 0.125, 0.0, self.knee))
            shin = P.length[f"calf_{side}"]
            rise = self.ankle - self.knee
            ankle = knee + Vector((0, math.sqrt(shin ** 2 - rise ** 2), rise))
            P.leg(side, ankle, Vector((0, -1, -0.3)))
            P.foot(side, 0, 148)
            kit.palm(P, side, Vector((x * 0.225, self.hand_y, self.wrist)), Vector((x * 0.5, 1, 0)), 6)


def kick(ctx, side="r"):
    """Donkey kick: the bent leg pushes the sole towards the ceiling."""
    fours = Fours(ctx)
    P = fours.P

    def pose(P, s):
        fours.pose()
        a = P.head(f"thigh_{side}")
        lift = kit.rad(mix(0, 96, s))  # the thigh, from hanging down to a little over level
        d = Vector((SX[side] * 0.03, math.sin(lift), -math.cos(lift)))
        knee = a + P.length[f"thigh_{side}"] * d
        rest = P.head(f"foot_{side}") - P.head(f"calf_{side}")
        shin = mix(math.atan2(rest.y, -rest.z), kit.rad(178), s)
        ankle = knee + P.length[f"calf_{side}"] * Vector((0, math.sin(shin), -math.cos(shin)))
        P.leg(side, ankle, (knee - a) - (knee - a).project(ankle - a))
        P.foot(side, 0, mix(148, 178, s))
        return {}

    other = "l" if side == "r" else "r"
    return kit.make(ctx, pose, kit.reps(1.0, 0.35), ["glutes"], ["hams"], P=P, camera=CAMERA,
                    planted=("hand_l", "hand_r", f"foot_{other}"), slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def hydrant(ctx, side="r"):
    """Fire hydrant: the bent leg opens out to the side."""
    fours = Fours(ctx)
    P = fours.P

    def pose(P, s):
        fours.pose(lean=0.02 * s)
        x = SX[side]
        P.turn(f"thigh_{side}", kit.Quaternion((0, 1, 0), kit.rad(-x * mix(0, 68, s))))
        return {}

    other = "l" if side == "r" else "r"
    return kit.make(ctx, pose, kit.reps(1.0, 0.35), ["glutes", "glute_side"], ["obliques"], P=P, camera=Vector((-2.4, -3.0, 1.2)),
                    planted=("hand_l", "hand_r", f"foot_{other}"), slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "quadkick.base.none":
        return kick(ctx)
    if key == "quadkick.hydrant.none":
        return hydrant(ctx)
    raise NotImplementedError(f"{key}: not made yet")
