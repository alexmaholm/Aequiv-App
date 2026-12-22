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


def on_side(ctx, dip=False, bench=False):
    """Side plank: one forearm and the edge of one foot on the floor, the body one straight line. `dip`: the hips go down and up.
    `bench`: the upper foot rests on a bench and the lower leg hangs free under it."""
    top = 0.42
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
            ankle = P.head("thigh_l" if bench else "thigh_r") + length * down
            tilt += math.degrees((ankle.z - fit["foot"]) / 1.45)
        ends = {"r": P.head("thigh_r") + length * down, "l": P.head("thigh_l") + length * down}
        if bench:
            ends["r"].z = min(ends["r"].z, top - 0.155)
        else:
            ends["l"].z = max(ends["l"].z - 0.09, ends["r"].z + 0.128)
        if dip and s > 0:  # the shoulder rides on the upper arm a little towards the feet, and the hips sink below the line
            flat = lambda v: Vector((v.x, 0, v.z))
            h, a = flat(P.head("thigh_r")), flat(P.head("upperarm_r"))
            lean = kit.rad(8.5) * s
            now = Vector((a.x + 0.262 * math.sin(lean), 0, fit["elbow"] + 0.262 * math.cos(lean)))
            line, trunk = flat(ends["r"]) - now, (h - a).length
            bend = math.acos(max(-1.0, min(1.0, (trunk ** 2 + line.length ** 2 - length ** 2) / (2 * trunk * line.length))))
            was, want = math.atan2(-(h - a).z, (h - a).x), math.atan2(-line.z, line.x) + bend
            P.turn("pelvis", kit.Quaternion((0, 1, 0), want - was), P.head("upperarm_r"))
            P.shift("pelvis", now - flat(P.head("upperarm_r")))
        for side in "rl":
            end = ends[side]
            P.leg(side, end, Vector((0, -1, 0)))
            turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
            P.orient(f"foot_{side}", turn @ P.flat_foot(side))
        a = P.head("upperarm_r")
        elbow = Vector((stand[0] if stand else a.x, a.y - 0.005, fit["elbow"]))
        wrist = elbow + Vector((0, -P.length["lowerarm_r"] * 0.999, fit["wrist"] - fit["elbow"]))
        P.limb("arm", "r", wrist, (elbow - a) - (elbow - a).project(wrist - a))
        P.hand("r", FORWARD, kit.DOWN)
        a = P.head("upperarm_l")
        fore = (down + Vector((0, -0.06, 0.02))).normalized()
        P.limb("arm", "l", a + 0.262 * (down + Vector((0, 0.03, 0.17))).normalized() + 0.255 * fore, Vector((0, 1, 0.6)))
        P.hand("l", fore, Vector((-0.2, -0.1, -1)))
        return {}

    stand = []  # where the elbow stands
    for _ in range(4):
        pose(P, 0)
        fit["elbow"] -= skin.low("lowerarm_r", "upperarm_r") + 0.0
        fit["wrist"] -= skin.low("hand_r", "thumb_r", "index_r", "middle_r", "ring_r", "pinky_r") - 0.001
        fit["foot"] -= skin.low("foot_l", "ball_l") - top + 0.003 if bench else skin.low("foot_r", "ball_r") - 0.001
    pose(P, 0)
    stand.append(P.head("upperarm_r").x)
    still = []
    if bench:
        import equipment
        x = P.head("foot_l").x - 0.02
        still = [equipment.group("Bench", [equipment.block("Seat", (0.28, 0.96, 0.08), (x, 0, top - 0.04)), *[equipment.tube("Leg", (x, y, top - 0.08), (x, y, 0.03), 0.028) for y in (-0.42, 0.42)],
                                           *[equipment.tube("Foot", (x - 0.18, y, 0.026), (x + 0.18, y, 0.026), 0.026) for y in (-0.42, 0.42)]])]
    muscles, helping = (["obliques", "adductors"], ["glute_side", "delt_side@r"]) if bench else (["obliques"], ["glute_side", "delt_side@r"])
    return kit.make(ctx, pose, kit.reps(1.1, 0.15, 0.25) if dip else kit.hold(3.0), muscles, helping, P=P, camera=Vector((-1.3, -3.2, 1.0)), static=still, soft={"Seat": 0.008},
                    planted=("foot_l",) if bench else ("foot_r",), on={"foot_l": top} if bench else 0.0, slack=0.012, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("leg", "leg")])


def straight_arms(ctx):
    plank = Plank(ctx, wide=0.215)
    top = plank.arm_height()

    def pose(P, s):
        plank.pose(top, sag=mix(-0.004, 0.010, s))
        plank.hands_down((0.6, 0.8, 0.2))
        return {}

    return kit.make(ctx, pose, kit.hold(3.0), WORK, HELP, P=plank.P, camera=CAMERA, planted=("hand_l", "hand_r", "ball_l", "ball_r"), slack=0.012, allow=[("upperarm", "torso")])


def jack(ctx):
    """On straight arms, the feet hop apart and together."""
    import keys
    plank = Plank(ctx, wide=0.215, toe_x=0.075)
    P, top = plank.P, plank.arm_height()
    way = keys.tracks({"out": {0: 0, 0.10: 0, 0.40: 1, 0.60: 1, 0.90: 0}, "up": {0: 0, 0.09: 0, 0.25: 1, 0.41: 0, 0.59: 0, 0.75: 1, 0.91: 0}})

    def pose(P, t):
        v = way(t)
        plank.pose(top, sag=0.018 * v["up"], toes=())
        for side in "lr":
            P.on_toes(side, (SX[side] * mix(0.075, 0.335, v["out"]), 0.98, plank.ball + 0.050 * v["up"]), 68, mix(0, 6, v["out"]), Vector((0, -0.3, -1)))
        plank.hands_down((0.6, 0.8, 0.2))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.25), WORK, HELP + ["glute_side"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"), slack=0.006, jerk=9, allow=[("upperarm", "torso")])


def saw(ctx):
    """The forearm plank, the whole body sliding ahead and back over the elbows as the feet roll on the toes."""
    plank = Plank(ctx, wide=0.21)
    P, skin = plank.P, kit.Skin(ctx, plank.P)
    kit.stand(P)
    P.limb("arm", "l", P.head("upperarm_l") + Vector((0, -0.257, -0.265)), Vector((0, 0.5, -1)))
    elbow = P.head("lowerarm_l").z - skin.low("lowerarm") - 0.001
    long = 0.263
    plank.pose(elbow + long, heel=66)
    y = P.head("upperarm_l").y

    def pose(P, t):
        heel, high = 66 + 21 * math.sin(2 * math.pi * t), elbow + long
        for _ in range(4):  # the shoulders ride on the upper arms, which tip over the elbows
            plank.pose(high, heel=heel)
            off = P.head("upperarm_l").y - y
            high = elbow + math.sqrt(long ** 2 - off ** 2)
        for side in "lr":
            x = SX[side]
            e = Vector((x * 0.215, y, elbow))
            P.blade(side, 0, 4)
            a = P.head(f"upperarm_{side}")
            wrist = e + P.length[f"lowerarm_{side}"] * Vector((-x * 0.10, -0.99, (plank.wrist - elbow) / 0.257)).normalized()
            P.limb("arm", side, wrist, (e - a) - (e - a).project(wrist - a))
            P.hand(side, Vector((-x * 0.10, -0.99, 0)), kit.DOWN)
        return {}

    return kit.make(ctx, pose, kit.cycle(2.6), WORK, HELP, P=P, camera=CAMERA, planted=("ball_l", "ball_r"), slack=0.012, allow=[("upperarm", "torso")])


def shoulder_tap(ctx):
    """On straight arms, the feet wide: one hand leaves the floor, turns over and pats the front of the other shoulder; the hips stay still."""
    import keys
    plank = Plank(ctx, wide=0.200, toe_x=0.21)
    P, top = plank.P, plank.arm_height()
    way = keys.tracks({"at": {0: (0, 0, 0), 0.1875: (0.005, 0.015, 0.10), 0.3875: (-0.09, 0.0, 0.265), 0.625: (-0.262, -0.015, 0.405)},
                       "along": {0: (0.14, -0.99, 0), 0.1875: (0.0, -0.78, -0.55), 0.3875: (-0.42, -0.38, -0.72), 0.625: (-0.93, -0.12, 0.30)},
                       "palm": {0: (0, 0, -1), 0.1875: (0, 0.55, -0.80), 0.3875: (-0.20, 0.96, -0.15), 0.625: (0.22, 0.42, 0.88)},
                       "pole": {0: (0.6, 0.8, 0.2), 0.1875: (0.7, 0.6, -0.1), 0.3875: (0.7, 0.1, -0.6), 0.625: (0.45, -0.25, -1)}})
    when = keys.track({0: 0, 0.06: 0, 0.42: 1, 0.56: 1, 0.94: 0})

    def pose(P, t):
        side = "l" if t < 0.5 else "r"
        u = when((2 * t) % 1.0)
        plank.pose(top)
        P.shift("pelvis", Vector((-SX[side] * 0.012 * u, 0, 0)))
        for foot in "lr":
            P.on_toes(foot, (SX[foot] * plank.toe_x, 0.98, plank.ball), 68, 0, Vector((0, -0.3, -1)))
        plank.hands_down((0.6, 0.8, 0.2), sides="r" if side == "l" else "l")
        x, v = SX[side], way(0.625 * u)
        m = lambda d: Vector((x * d[0], d[1], d[2]))
        P.arm(side, Vector((x * plank.wide, plank.y, plank.wrist)) + m(v["at"]), m(v["pole"]))
        P.hand(side, m(v["along"]).normalized(), m(v["palm"]).normalized())
        return {}

    return kit.make(ctx, pose, kit.cycle(3.8), WORK, HELP, P=P, camera=CAMERA, planted=("ball_l", "ball_r"), slack=0.012, allow=[("upperarm", "torso"), ("hand", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "plank.straight.none":
        return straight_arms(ctx)
    if key == "plank.plankjack.none":
        return jack(ctx)
    if key == "plank.sawplank.none":
        return saw(ctx)
    if key == "plank.sidedip.none":
        return on_side(ctx, dip=True)
    if key == "plank.copenhagen.none":
        return on_side(ctx, bench=True)
    if key == "plank.sideplank.none":
        return on_side(ctx)
    if key == "plank.base.none":
        return forearms(ctx)
    if key == "plank.shouldertap.none":
        return shoulder_tap(ctx)
    if key == "plank.plankleg.none":
        return leg_lift(ctx)
    raise NotImplementedError(f"{key}: not made yet")
