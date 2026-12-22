"""On hands and feet: the knees driven to the chest from a plank, and the crawl."""
import hands
import keys
import kit
from kit import SX, Vector, mix
from motions.burpee import soles
from motions.pushup import CAMERA, Plank


def mountain(ctx):
    """One knee shoots in under the chest as the other leg goes back: they change places in the air."""
    plank = Plank(ctx, wide=0.215)
    P = plank.P
    # over the round of one leg: how far in it is, 0 stretched back on its toes, 1 at the chest
    go = keys.track({0.0: 0.0, 0.12: 0.0, 0.44: 1.0, 0.56: 1.0, 0.88: 0.0})
    # by how far in it is: the ball of the foot behind the hips and over the floor, and how far the heel is tipped up
    foot = keys.tracks({"y": {0: 0.80, 0.5: 0.17}, "z": {0: plank.ball, 0.06: 0.08, 0.17: 0.175, 0.33: 0.185, 0.5: 0.15}, "tip": {0: 62, 0.08: 84, 0.2: 98, 0.36: 94, 0.5: 82}})

    P.reset()
    P.hips((0, 0, 0.60), pitch=100.5)
    a, reach = P.head("upperarm_l"), 0.988 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
    hip = Vector((0, plank.y + 0.02 - a.y, 0.60 + plank.wrist + reach - a.z))  # the shoulders over the hands, the hips a little higher

    def pose(P, t):
        P.reset()
        P.hips(hip, pitch=100.5)
        P.gaze(62)
        plank.hands_down((0.6, 0.8, 0.2))
        for side in "lr":
            u = go(t if side == "l" else (t + 0.5) % 1.0)
            f = foot(u / 2)
            ball = (SX[side] * 0.115, hip.y + f["y"], f["z"])
            P.leg(side, P.ankle_on_toes(side, ball, f["tip"]), Vector((0, -0.6, -1)))
            P.foot(side, 0, f["tip"], ball=f["tip"] * (1 - kit.ease(u / 0.45)))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.0), ["abs", "obliques", "quads"], ["delt_front", "chest"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.012, allow=[("upperarm", "torso"), ("leg", "torso")], jerk=keys.FLING)


TRAVEL, STANCE = 0.27, 0.60  # how far a hand or foot goes back while it carries, and for how much of the round


def crawl(front, back, high):
    """A hand or foot: along the floor from `front` to `back`, then lifted `high` and forward again."""
    d = STANCE
    y = {round(d * k / 4, 4): front + (back - front) * k / 4 for k in range(5)}
    slope = (back - front) / d
    return keys.tracks({"y": {**y, d + 0.05: back + 0.012, d + 0.21: mix(back, front, 0.55), 0.93: front - 0.07 * slope * 0.55, 0.97: front - 0.03 * slope}, "up": {0.0: 0.0, d: 0.0, d + 0.10: 0.8 * high, d + 0.23: high, 0.95: 0.12 * high}})


def bear(ctx):
    """On hands and toes with the knees just off the floor: the opposite hand and foot step together."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    for side in "lr":
        kit.palm(P, side, Vector((SX[side] * 0.3, -0.35, 1.2)), Vector((SX[side], 0.5, 0)))
    wrist, sole = skin.under("hand_l", *kit.HAND) - 0.001, soles(ctx, P)
    hand, foot = crawl(-0.640, -0.640 + TRAVEL, 0.055), crawl(0.245, 0.245 + TRAVEL, 0.050)
    sway = keys.tracks({"x": {0.30: 0.020, 0.80: -0.020}, "z": {0.05: 0.632, 0.30: 0.642, 0.55: 0.632, 0.80: 0.642}, "roll": {0.30: 1.6, 0.80: -1.6}, "yaw": {0.02: 3.5, 0.52: -3.5}}, smooth=("x", "z", "roll", "yaw"))

    def pose(P, t):
        v = sway(t)
        P.reset()
        keys.body(P, (v["x"], 0.0, v["z"]), pitch=94, yaw=v["yaw"], twist=1.7 * v["yaw"], gaze=62)
        for side in "lr":
            x = SX[side]
            h, f = hand((t + (0.0 if side == "r" else 0.5)) % 1.0), foot((t + (0.5 if side == "r" else 0.0)) % 1.0)
            tip = mix(46, 60, (f["y"] - 0.245) / TRAVEL)
            ball = Vector((x * 0.125, f["y"], kit.BALL + keys.ROLLED + sole(tip) + max(0.0, f["up"])))
            P.leg(side, P.ankle_on_toes(side, ball, tip, 2), Vector((x * 0.05, -1, -0.6)))
            P.foot(side, 2, tip, ball=tip)
            kit.palm(P, side, Vector((x * 0.205, h["y"], wrist + max(0.0, h["up"]))), Vector((x * 0.6, 1, 0)), 6)
        return {}

    return kit.make(ctx, pose, kit.cycle(1.35), ["abs", "shoulders"], ["quads", "chest", "triceps"], P=P, planted=(), camera=Vector((-3.1, -2.3, 1.0)), allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg"), ("leg", "arm")], jerk=keys.FLING, flies=True)


def build(entry, ctx):
    if entry["key"] == "climber.bear.none":
        return bear(ctx)
    if entry["key"] == "climber.base.none":
        return mountain(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
