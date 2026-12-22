"""Planks: the push-up's straight line, held on the forearms or the hands."""
import math

import hands
import kit
from kit import FORWARD, SX, Vector, mix
from motions.pushup import CAMERA, Plank

WORK = ["core"]
HELP = ["delt_front", "glutes"]


def forearms(ctx):
    plank = Plank(ctx, wide=0.21)
    P = plank.P
    skin = kit.Skin(ctx, P)
    kit.stand(P)
    P.limb("arm", "l", P.head("upperarm_l") + Vector((0, -0.257, -0.265)), Vector((0, 0.5, -1)))
    elbow = P.head("lowerarm_l").z - skin.low("lowerarm") - 0.001
    shoulder = elbow + 0.263
    plank.pose(shoulder)
    y = P.head("upperarm_l").y + 0.02

    def pose(P, s):
        plank.pose(shoulder, sag=mix(-0.004, 0.012, s))
        for side in "lr":
            x = SX[side]
            a = P.head(f"upperarm_{side}")
            e = Vector((x * 0.215, y, elbow))
            P.blade(side, 0, 4)
            a = P.head(f"upperarm_{side}")
            fall = (plank.wrist - elbow) / 0.257
            wrist = e + P.length[f"lowerarm_{side}"] * Vector((-x * 0.10, -0.99, fall)).normalized()
            P.limb("arm", side, wrist, (e - a) - (e - a).project(wrist - a))
            P.hand(side, Vector((-x * 0.10, -0.99, 0)), kit.DOWN)
        return {}

    return kit.make(ctx, pose, kit.hold(3.0), WORK, HELP, P=P, camera=CAMERA, planted=("ball_l", "ball_r"), slack=0.012,
                    allow=[("upperarm", "torso")])


def tap(ctx):
    """On straight arms: one hand at a time touches the other shoulder."""
    plank = Plank(ctx, wide=0.215, toe_x=0.17)
    top = plank.arm_height()

    def pose(P, t):
        side = "l" if t < 0.5 else "r"
        u = math.sin(math.pi * (t % 0.5) * 2) ** 1.0
        u = kit.ease(kit.ease(min(1, 1.35 * u)))
        plank.pose(top)
        x = SX[side]
        plank.hands_down((0.6, 0.8, 0.2))
        if u > 0:
            home = P.head(f"hand_{side}")
            other = "r" if side == "l" else "l"
            goal = P.head(f"upperarm_{other}") + Vector((x * 0.105, -0.135, -0.085))
            at = home.lerp(goal, u) + Vector((0, -0.05, 0)) * math.sin(math.pi * u)
            P.M.update({n: P.M[f"clavicle_{side}"] @ (P.base[f"clavicle_{side}"].inverted() @ P.base[n]) for n in P.below[f"upperarm_{side}"]})
            P.limb("arm", side, at, kit.mixv((x * 0.6, 0.8, 0.2), (x * 0.55, 0.15, -1), u))
            along = kit.mixv(FORWARD, Vector((-x, 0.12, 0.2)), u).normalized()
            down = kit.mixv(kit.DOWN, Vector((x * 0.25, 1, 0.55)), u).normalized()
            P.hand(side, along, down)
        return {}

    return kit.make(ctx, pose, kit.cycle(3.6), WORK, HELP, P=plank.P, camera=CAMERA, planted=("ball_l", "ball_r"), slack=0.006,
                    allow=[("upperarm", "torso")])


def leg_lift(ctx):
    plank = Plank(ctx, wide=0.215)
    top = plank.arm_height()

    def pose(P, t):
        side = "l" if t < 0.5 else "r"
        u = kit.ease(math.sin(math.pi * (t % 0.5) * 2))
        plank.pose(top)
        plank.hands_down((0.6, 0.8, 0.2))
        P.turn(f"thigh_{side}", kit.Quaternion((1, 0, 0), kit.rad(20 * u)))
        return {}

    return kit.make(ctx, pose, kit.cycle(3.2), ["core", "glutes"], ["delt_front", "hams"], P=plank.P, camera=CAMERA,
                    planted=("hand_l", "hand_r"), slack=0.006, allow=[("upperarm", "torso")])


def on_side(ctx):
    """Side plank: one forearm and the edge of one foot on the floor, the body one straight line."""
    from motions.sidelie import OnSide
    lying = OnSide(ctx)
    P, skin = lying.P, lying.skin
    hands.use(P, "flat")
    fit = {"elbow": 0.045, "foot": 0.05, "wrist": 0.05}
    length = 0.9965 * (P.length["thigh_l"] + P.length["calf_l"])

    def pose(P, s):
        tilt = 14.0
        for _ in range(12):  # the shoulder over the elbow at one end, the foot's edge on the floor at the other
            P.reset()
            P.turn("pelvis", kit.Quaternion((0, 1, 0), kit.rad(-90 + tilt)), P.hip_middle())
            P.shift("pelvis", Vector((0, 0, fit["elbow"] + 0.262 + mix(-0.004, 0.004, s) - P.head("upperarm_r").z)))
            down = -(P.head("spine_03") - P.head("spine_01")).normalized()
            down.y = 0
            down.normalize()
            ankle = P.head("thigh_r") + length * down
            tilt += math.degrees((ankle.z - fit["foot"]) / 1.45)
        for side, fwd in (("r", 0.0), ("l", 0.0)):
            hip = P.head(f"thigh_{side}")
            end = hip + length * down
            if side == "l":
                end.z = max(end.z - 0.09, P.head("foot_r").z + 0.128)
            P.leg(side, end, Vector((0, -1, 0)))
            turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
            P.orient(f"foot_{side}", turn @ P.flat_foot(side))
        a = P.head("upperarm_r")
        elbow = Vector((a.x, a.y - 0.005, fit["elbow"]))
        wrist = elbow + Vector((0, -P.length["lowerarm_r"] * 0.999, fit["wrist"] - fit["elbow"]))
        P.limb("arm", "r", wrist, (elbow - a) - (elbow - a).project(wrist - a))
        P.hand("r", FORWARD, kit.DOWN)
        a = P.head("upperarm_l")
        fore = (down + Vector((0, -0.06, 0.02))).normalized()
        P.limb("arm", "l", a + 0.262 * (down + Vector((0, 0.03, 0.17))).normalized() + 0.255 * fore, Vector((0, 1, 0.6)))
        P.hand("l", fore, Vector((-0.2, -0.1, -1)))
        return {}

    for _ in range(4):
        pose(P, 0)
        fit["elbow"] -= skin.low("lowerarm_r", "upperarm_r") + 0.0
        fit["wrist"] -= skin.low("hand_r", "thumb_r", "index_r", "middle_r", "ring_r", "pinky_r") - 0.001
        fit["foot"] -= skin.low("foot_r", "ball_r") - 0.001
    return kit.make(ctx, pose, kit.hold(3.0), ["obliques"], ["glute_side", "delt_side@r"], P=P, camera=Vector((-1.3, -3.2, 1.0)),
                    planted=("foot_r",), slack=0.012, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("leg", "leg")])


def build(entry, ctx):
    key = entry["key"]
    if key == "plank.sideplank.none":
        return on_side(ctx)
    if key == "plank.base.none":
        return forearms(ctx)
    if key == "plank.shouldertap.none":
        return tap(ctx)
    if key == "plank.plankleg.none":
        return leg_lift(ctx)
    raise NotImplementedError(f"{key}: not made yet")
