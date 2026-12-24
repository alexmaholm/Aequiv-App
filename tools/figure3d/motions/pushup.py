"""Push-ups: one straight line from heels (or knees) to head, turning about the toes (or knees)."""
import math

import numpy as np

import hands
import kit
from kit import Vector, mix, rad

CAMERA = Vector((-3.0, -2.6, 1.15))
WORK = ["chest", "triceps"]
HELP = ["delt_front", "abs"]
LOW = 0.252  # shoulder joints over the hands' floor at the bottom: the chest a few centimetres off it


def straight(P, pivot, high, shoulder, length):
    """The line from the pivot (ankles or knees) at height `high` to shoulders at height `shoulder`: hips and lean."""
    trunk = P.head("upperarm_l").z - P.hip_middle().z
    tilt = math.asin((shoulder - high) / (length + trunk))
    hip = Vector((0, pivot - length * math.cos(tilt), high + length * math.sin(tilt)))
    P.hips(hip, pitch=90 - math.degrees(tilt))
    return tilt


class Plank:
    """Hands or forearms at one end, the toes at the other, everything between in line."""

    def __init__(self, ctx, hand=True, wide=0.27, toe_x=0.125, up=0.0, toes_up=0.0, knees=False):
        self.P = P = kit.Poser(ctx.rig)
        hands.use(P, "flat")
        self.wide, self.toe_x, self.up, self.toes_up, self.knees = wide, toe_x, up, toes_up, knees
        self.away, self.knees_at = 0.05, []
        self.leg = P.length["thigh_l"] + P.length["calf_l"]
        skin = kit.Skin(ctx, P)
        for side in "lr":
            kit.palm(P, side, Vector((kit.SX[side] * 0.3, -0.35, 1.2)), Vector((kit.SX[side], 0.5, 0)))
        self.wrist = skin.under("hand_l", *kit.HAND) - 0.001  # the wrist's height with the palm on the floor
        P.reset()
        if knees:
            self.knee = 0.072
        self.ball = kit.BALL + toes_up
        self.y = 0.0
        self.pose(0.5 + up)
        if not knees:  # rolled up on the toes, the ball of the foot sits a little higher than standing flat
            self.ball += toes_up - skin.low("foot", "ball") - 0.001
        else:
            self.knees_at = []  # lower down the knee rolls on to the thigh: its height for a few shoulder heights
            for shoulder in (0.28, 0.33, 0.42, 0.52, 0.62):
                for _ in range(3):
                    self.pose(shoulder)
                    self.knee += 0.001 - skin.low("thigh", "calf")
                self.knees_at.append((shoulder, self.knee))
        self.pose(LOW + up)
        low = P.head("upperarm_l").y
        self.pose(self.arm_height())
        high = P.head("upperarm_l").y
        self.y = high + 0.55 * (low - high)  # the shoulders travel forward on the way down: the hands stand between
        self.away = 0.55 * (low - high)

    def arm_height(self, stretch=0.998):
        reach = stretch * (self.P.length["upperarm_l"] + self.P.length["lowerarm_l"])
        x = self.wide - 0.205
        return self.wrist + math.sqrt(reach ** 2 - x * x - self.away ** 2) + self.up - 0.002

    def pose(self, shoulder, sag=0.0, toes=("l", "r"), gaze=66, heel=68, spread=0.0):
        """Shoulder joints at the height `shoulder`, the hips `sag` metres above the line."""
        P = self.P
        P.reset()
        if self.knees:
            knee = float(np.interp(shoulder, *zip(*self.knees_at))) if len(self.knees_at) == 5 else self.knee
            straight(P, 0.0, knee, shoulder, P.length["thigh_l"])
            for side in "lr":
                x = kit.SX[side]
                P.leg(side, Vector((x * 0.13, 0.36, 0.285)), Vector((0, -0.6, -1)))
                P.foot(side, 0, 130)
        else:
            ball = Vector((0, 0.98, self.ball))
            ankle = P.ankle_on_toes("l", (self.toe_x, ball.y, ball.z), heel)
            straight(P, ankle.y, ankle.z, shoulder, 0.9955 * self.leg)
            if sag:
                P.shift("pelvis", Vector((0, 0, sag)))
            for side in toes:
                P.on_toes(side, (kit.SX[side] * (self.toe_x + spread), ball.y, ball.z), heel, 0, Vector((0, -0.3, -1)))
        P.gaze(gaze)

    def hands_down(self, pole, out=8, sides="lr", blade=None):
        for side in sides:
            x = kit.SX[side]
            kit.palm(self.P, side, Vector((x * self.wide, self.y, self.wrist + self.up)),
                     Vector((x * pole[0], pole[1], pole[2])), out, blade)


def rolling(ctx, plank, shoulder, tips=(44, 55, 66, 77, 88)):
    """The height of the ball of the foot by how far the heel is up, as the foot rolls over the toes."""
    skin, balls = kit.Skin(ctx, plank.P), []
    for heel in tips:
        plank.pose(shoulder, heel=heel)
        balls.append(plank.ball - skin.low("foot", "ball") - 0.0025)
    return lambda heel: float(np.interp(heel, tips, balls))


def archer(ctx):
    """The hands wide: the body goes down over one of them, swinging about the toes, while the other arm stays long; over
    the right hand first and then (`s` below 0) over the left."""
    plank = Plank(ctx, wide=0.50, toe_x=0.17)
    P = plank.P
    long = 0.992 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
    top = plank.wrist + math.sqrt(long ** 2 - (plank.wide - 0.205) ** 2 - plank.away ** 2) - 0.014  # the shoulder blades take up the rest
    ball, toes = rolling(ctx, plank, top), 0.98

    def pose(P, s, blade):
        other, s = "l" if s >= 0 else "r", abs(s)
        plank.pose(mix(top, 0.300, s), toes=())
        middle, shift = P.head(f"upperarm_{other}").x, kit.ease(min(1.0, s / 0.2))
        for _ in range(3):  # as far over as the long arm lets the shoulder go
            a = P.head(f"upperarm_{other}")
            reach = math.sqrt(max(0.0, long ** 2 - (a.z - plank.wrist) ** 2 - (a.y - plank.y) ** 2))
            over = mix(middle, kit.SX[other] * (plank.wide - reach), shift) - a.x
            P.turn("pelvis", kit.Quaternion((0, 0, 1), math.asin(over / (toes - a.y))), Vector((0, toes, 0)))
        for foot in "lr":
            hip, heel = P.head(f"thigh_{foot}"), 68.0
            for _ in range(4):  # each foot rolls as far as its straight leg asks: 2.8 mm at the ankle for a degree
                at = (kit.SX[foot] * plank.toe_x, toes, ball(heel))
                heel += ((P.ankle_on_toes(foot, at, heel) - hip).length - 0.9955 * plank.leg) / 0.0028
            P.on_toes(foot, at, heel, 0, Vector((0, -0.3, -1)))
        plank.hands_down((0.9, 0.55, 0.5), out=22, blade=blade)
        return {}

    rep = kit.reps(1.3, 0.2, 0.25)
    return kit.make(ctx, kit.gliding(P, pose), [*rep, *((-s, work) for s, work in rep)], ["chest", "triceps"], HELP, P=P, camera=CAMERA, planted=("hand_l", "hand_r", "ball_l", "ball_r"), slack=0.006,
                    allow=[("upperarm", "torso")])


def clapping(ctx):
    """So hard off the floor that there is time to clap."""
    import keys
    plank = Plank(ctx, wide=0.265)
    P, top = plank.P, plank.arm_height()
    way = keys.tracks({"high": {0: top - 0.025, 0.30: 0.285, 0.37: 0.285, 0.555: top + 0.004, 0.725: top + 0.135, 0.895: top + 0.004},
                       "clap": {0: 0, 0.555: 0, 0.700: 1, 0.750: 1, 0.895: 0}, "up": {0: 0, 0.555: 0, 0.725: 1, 0.895: 0}, "tuck": {0: 0.6, 0.30: 1, 0.37: 1, 0.555: 0, 0.895: 0}})

    def pose(P, t):
        v = way(t)
        plank.pose(v["high"])
        c, blade = v["clap"], (0, mix(4, 14, 1 - v["tuck"]))
        for side in "lr":
            x = kit.SX[side]
            at = Vector((x * mix(plank.wide, 0.042, c), mix(plank.y, plank.y - 0.02, c), plank.wrist + 0.135 * v["up"] + 0.02 * c))
            P.arm(side, at, Vector((x * 0.75, mix(0.8, 0.2, c), 0.35)), blade=blade)
            P.hand(side, kit.mixv((x * 0.14, -0.99, 0), (0, -1, -0.12), c).normalized(), kit.mixv((0, 0, -1), (-x, 0, -0.05), c).normalized())
        return {}

    return kit.make(ctx, pose, kit.cycle(1.75), WORK, HELP, P=P, camera=CAMERA, planted=("ball_l", "ball_r"), slack=0.012, jerk=12, flies=True, allow=[("upperarm", "torso"), ("hand", "hand")])


def pike(ctx):
    """An upside-down V: the hips high, the arms in line with the back; the head goes down between and in front of the hands."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    leg, arm = 0.990 * (P.length["thigh_l"] + P.length["calf_l"]), 0.990 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
    P.reset()
    trunk = P.head("upperarm_l").z - P.hip_middle().z
    ball, heel, wide = Vector((0.12, 0.62, kit.BALL + 0.006)), 40, 0.255
    ankle = P.ankle_on_toes("l", ball, heel)

    def shoulders(at):
        """The body with the shoulder joints at (y, z): straight legs from the toes, the hips where both reach."""
        y, z = at
        dy, dz = y - ankle.y, z - ankle.z
        c = math.hypot(dy, dz)
        along = (leg ** 2 - trunk ** 2 + c ** 2) / (2 * c)
        up = math.sqrt(leg ** 2 - along ** 2)
        hy, hz = ankle.y + (along * dy + up * dz) / c, ankle.z + (along * dz - up * dy) / c  # above the line from the toes to the shoulders
        P.reset()
        P.hips((0, hy, hz), pitch=90 + math.degrees(math.atan2(hz - z, hy - y)))
        P.shift("pelvis", Vector((0, y, z)) - Vector((0, P.head("upperarm_l").y, P.head("upperarm_l").z)))
        for side in "lr":
            P.on_toes(side, (kit.SX[side] * ball.x, ball.y, ball.z), heel, 0, Vector((0, -1, -0.3)))

    slope = kit.rad(50)
    hand_y = ankle.y - math.sqrt(leg ** 2 - ((arm + trunk) * math.sin(slope) + wrist - ankle.z) ** 2) - (arm + trunk) * math.cos(slope)
    flat = math.sqrt(arm ** 2 - (wide - 0.205) ** 2)
    top, low = (hand_y + flat * math.cos(slope), wrist + flat * math.sin(slope)), (hand_y + 0.055, wrist + 0.265)

    def pose(P, s, blade):
        shoulders((mix(top[0], low[0], s), mix(top[1], low[1], s)))
        P.spine(0, neck=mix(2, -10, s))
        for side in "lr":
            x = kit.SX[side]
            kit.palm(P, side, Vector((x * wide, hand_y, wrist)), Vector((x * 0.8, 0.9, 0.2)), 6, blade)
        return {}

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.25, 0.2, 0.2), ["shoulders"], ["triceps", "traps"], P=P, camera=CAMERA, planted=("hand_l", "hand_r", "ball_l", "ball_r"), slack=0.008,
                    allow=[("upperarm", "torso"), ("upperarm", "head"), ("leg", "torso")])


def pushup(ctx, wide=0.29, knees=False, up=0.0, toes_up=0.0, static=None, camera=CAMERA, soft=None, low=LOW, pole=(0.75, 0.8, 0.35), band=False, out=8, work=None, touch=()):
    plank = Plank(ctx, wide=wide, knees=knees, up=up, toes_up=toes_up)
    top = plank.arm_height()

    def pose(P, s, blade):
        plank.pose(mix(top, low + up, s))
        plank.hands_down(pole, out, blade=blade)
        return over_back() if band else {}

    if band:
        over_back = across(ctx, plank, top)
        soft = {"Wrap": 0.008, "Band": 0.012}
    planted = ("hand_l", "hand_r") + (() if knees else ("ball_l", "ball_r"))
    return kit.make(ctx, kit.gliding(plank.P, pose), kit.reps(1.15, 0.2, 0.25), work or WORK, HELP, P=plank.P, camera=camera, planted=planted, slack=0.006,
                    static=static(plank) if static else (), soft=soft, on={"hand_l": up, "hand_r": up, "ball_l": toes_up, "ball_r": toes_up}, allow=[("upperarm", "torso"), *touch])


def across(ctx, plank, top):
    """A band under both palms and over the shoulder blades. Returns what lays it out as the body moves."""
    import bands
    P = plank.P
    plank.pose(top)
    plank.hands_down((0.75, 0.8, 0.35))
    sh, hip = (P.head("upperarm_l") + P.head("upperarm_r")) / 2, P.hip_middle()
    along = (hip - sh).normalized()
    up = (kit.UP - kit.UP.dot(along) * along).normalized()
    wrap = bands.Wrap(P, kit.Skin(ctx, P), "spine_03", sh + 0.145 * along, kit.LEFT.cross(up), ["spine", "clavicle", "pelvis"], (-14, 194))
    strips = {s: bands.unit_strip() for s in "lr"}

    def lay():
        out, left, right = wrap.lay()
        for side, end in (("l", left), ("r", right)):
            floor = Vector((kit.SX[side] * (plank.wide - 0.050), plank.y + 0.020, 0.004))  # from under the thumb side of the palm
            out[strips[side]] = bands.strip(end, floor, kit.BACK)
        return out
    return lay


def build(entry, ctx):
    key = entry["key"]
    if key == "pushup.inchworm.none":
        from motions.burpee import inchworm
        return inchworm(ctx)
    if key == "pushup.base.none":
        return pushup(ctx)
    if key == "pushup.wide.none":
        return pushup(ctx, wide=0.41, pole=(1, 0.45, 0.35), out=16)
    if key == "pushup.narrow.none":
        return pushup(ctx, wide=0.150, pole=(0.30, 1, 0.3), out=0, work=["triceps", "chest"], low=0.285, touch=[("arm", "torso")])
    if key == "pushup.diamond.none":
        return pushup(ctx, wide=0.122, pole=(0.55, 1, 0.3), out=-42, work=["triceps", "chest"], low=0.290, touch=[("arm", "torso"), ("hand", "hand")])
    if key == "pushup.archer.none":
        return archer(ctx)
    if key == "pushup.clappush.none":
        return clapping(ctx)
    if key == "pike.base.none":
        return pike(ctx)
    if key == "pushup.base.band":
        return pushup(ctx, band=True)
    if key == "pushup.kneepush.none":
        return pushup(ctx, knees=True, low=0.285)  # any lower and the thighs rest on the floor
    if key in ("pushup.inclinepush.none", "pushup.declinepush.none-decline"):
        import equipment
        top = 0.42
        hands_up = "incline" in key

        def bench(plank):
            y = plank.y + 0.02 if hands_up else 1.02
            return [equipment.group("Bench", [
                equipment.block("Seat", (1.0, 0.32, 0.09), (0, y, top - 0.045)),
                *[equipment.tube("Leg", (x, y, top - 0.09), (x, y, 0.03), 0.028) for x in (-0.36, 0.36)],
                *[equipment.tube("Foot", (x, y - 0.17, 0.026), (x, y + 0.17, 0.026), 0.026) for x in (-0.36, 0.36)]])]
        if hands_up:
            return pushup(ctx, up=top, static=bench, soft={"Seat": 0.004}, low=0.285)
        return pushup(ctx, toes_up=top, static=bench, soft={"Seat": 0.004}, low=0.262)
    raise NotImplementedError(f"{key}: not made yet")
