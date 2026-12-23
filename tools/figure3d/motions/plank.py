"""Planks: the push-up's straight line, held on the forearms or the hands."""
import math

import hands
import kit
from kit import FORWARD, SX, Vector, mix
from motions.pushup import CAMERA, Plank, rolling

WORK = ["core"]
HELP = ["delt_front", "glutes"]
FOLD, SIDE_BEND = math.radians(15), 14  # the side plank dip at its lowest: how far the hip has sunk below the line, how much the waist gives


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
            P.shift("pelvis", Vector((0, 0, fit["elbow"] + 0.262 + (0 if dip else mix(-0.004, 0.004, s)) - P.head("upperarm_r").z)))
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
        if dip:
            sink(s, ends["r"])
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
        if dip:  # the free hand rests on the hip and goes down with it
            thigh = (P.head("calf_l") - P.head("thigh_l")).normalized()
            out = Vector((-thigh.z, 0, thigh.x))
            P.limb("arm", "l", P.head("thigh_l") + 0.05 * thigh + 0.150 * out, Vector((0, 1, 0.6)))
            P.hand("l", thigh, -out)
            return {}
        a = P.head("upperarm_l")
        fore = (down + Vector((0, -0.06, 0.02))).normalized()
        P.limb("arm", "l", a + 0.262 * (down + Vector((0, 0.03, 0.17))).normalized() + 0.255 * fore, Vector((0, 1, 0.6)))
        P.hand("l", fore, Vector((-0.2, -0.1, -1)))
        return {}

    def sink(s, ankle):
        """The hips go down: the elbow and the foot stay, the body folds at the lower hip and the shoulder rolls on the upper arm."""
        flat = lambda v: Vector((v.x, 0, v.z))
        below = lambda v: math.atan2(-v.z, v.x)  # how steeply it falls towards the feet
        a, h, e = flat(P.head("upperarm_r")), flat(P.head("thigh_r")), flat(ankle)
        post = Vector((stand[0] if stand else a.x, 0, fit["elbow"]))
        fold = mix(below(e - h) - below(h - a), -FOLD, s)
        P.spine(0, side=-SIDE_BEND * s)
        a, h = flat(P.head("upperarm_r")), flat(P.head("thigh_r"))
        trunk, leg, upper = (h - a).length, length, 0.262
        reach = math.sqrt(trunk ** 2 + leg ** 2 + 2 * trunk * leg * math.cos(fold))
        base = e - post
        lift = math.acos((upper ** 2 + base.length ** 2 - reach ** 2) / (2 * upper * base.length))
        now = post + upper * Vector((math.cos(below(base) - lift), 0, -math.sin(below(base) - lift)))
        want = below(e - now) - math.atan2(leg * math.sin(fold), trunk + leg * math.cos(fold))
        P.turn("pelvis", kit.Quaternion((0, 1, 0), want - below(h - a)), P.head("upperarm_r"))
        P.shift("pelvis", now - flat(P.head("upperarm_r")))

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
    plank = Plank(ctx, wide=0.215, toe_x=0.097)
    P, top = plank.P, plank.arm_height() - 0.008  # soft elbows: the hop lifts the shoulders that much
    way = keys.tracks({"out": {0: 0, 0.10: 0, 0.40: 1, 0.60: 1, 0.90: 0}, "up": {0: 0, 0.09: 0, 0.25: 1, 0.41: 0, 0.59: 0, 0.75: 1, 0.91: 0}})

    def pose(P, t):
        v = way(t)
        plank.pose(top, sag=0.008 * v["up"], toes=())
        for side in "lr":
            P.on_toes(side, (SX[side] * mix(0.097, 0.335, v["out"]), mix(0.98, 0.95, v["out"]), plank.ball + 0.050 * v["up"]), 68, mix(0, 6, v["out"]), Vector((0, -0.3, -1)))
        plank.hands_down((0.6, 0.8, 0.2))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.25), WORK, HELP + ["glute_side"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"), slack=0.006, jerk=9, allow=[("upperarm", "torso"), ("thigh", "thigh")])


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
    ball = rolling(ctx, plank, elbow + long)

    def pose(P, t):
        heel, high = 64 + 19 * math.sin(2 * math.pi * t), elbow + long
        plank.ball = ball(heel)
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
    """On straight arms, the feet wide: one hand leaves the floor and is laid on the other shoulder, in front of the arm that
    carries; the hips stay still."""
    import keys
    plank = Plank(ctx, wide=0.200, toe_x=0.21)
    P, top = plank.P, plank.arm_height()
    plank.pose(top)
    there = Vector((-0.080, P.head("upperarm_l").y - 0.135, top - 0.075)) - Vector((plank.wide, plank.y, plank.wrist))  # the wrist, the palm on the shoulder
    way = keys.tracks({"at": {0: (0, 0, 0), 0.07: (0, 0, 0.055), 0.165: (-0.010, -0.010, 0.115), 0.39: (-0.12, -0.060, 0.310), 0.625: tuple(there)},
                       "along": {0: (-0.139, -0.99, 0), 0.07: (-0.17, -0.95, -0.27), 0.165: (-0.42, -0.80, -0.43), 0.39: (-0.76, -0.50, 0.0), 0.625: (-0.90, -0.12, 0.40)},
                       "palm": {0: (0, 0, -1), 0.07: (-0.03, 0.27, -0.96), 0.165: (-0.10, 0.62, -0.76), 0.39: (-0.25, 0.86, -0.36), 0.625: (0, 0.97, 0.25)},
                       "pole": {0: (0.6, 0.8, 0.2), 0.165: (0.7, 0.6, -0.3), 0.39: (0.6, 0.1, -0.8), 0.625: (0.25, -0.35, -1)}})
    when = keys.track({0: 0, 0.03: 0, 0.45: 1, 0.57: 1, 0.99: 0})

    def pose(P, t):
        side = "l" if t < 0.5 else "r"
        u = when((2 * t) % 1.0)
        plank.pose(top, toes=())
        P.shift("pelvis", Vector((-SX[side] * 0.012 * u, 0, 0)))
        for foot in "lr":
            P.on_toes(foot, (SX[foot] * plank.toe_x, 0.970, plank.ball), 68, 0, Vector((0, -0.3, -1)))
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
