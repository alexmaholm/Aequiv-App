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


def pushup(ctx, wide=0.29, knees=False, up=0.0, toes_up=0.0, static=None, camera=CAMERA, soft=None, low=LOW, pole=(0.75, 0.8, 0.35)):
    plank = Plank(ctx, wide=wide, knees=knees, up=up, toes_up=toes_up)
    top = plank.arm_height()

    def pose(P, s, blade):
        plank.pose(mix(top, low + up, s))
        plank.hands_down(pole, blade=blade)
        return {}

    planted = ("hand_l", "hand_r") + (() if knees else ("ball_l", "ball_r"))
    return kit.make(ctx, kit.gliding(plank.P, pose), kit.reps(1.15, 0.2, 0.25), WORK, HELP, P=plank.P, camera=camera, planted=planted, slack=0.006,
                    static=static(plank) if static else (), soft=soft, on={"hand_l": up, "hand_r": up, "ball_l": toes_up, "ball_r": toes_up}, allow=[("upperarm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "pushup.base.none":
        return pushup(ctx)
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
