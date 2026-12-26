"""Walking and running on the spot: the ground goes by under the figure at an even speed, as on a treadmill."""
import math
from dataclasses import dataclass

import keys
import kit
from kit import SX, Vector

CAMERA = Vector((-3.1, -2.9, 0.65))
TOUCH = [("upperarm", "torso"), ("leg", "torso")]


@dataclass
class Style:
    """One way to walk or run. The feet are given by where the ankle would be with the foot flat, y ahead of the hips."""
    seconds: float  # for a step with each foot
    duty: float  # the share of the round a foot stands on the ground
    front: float  # where it lands
    back: float  # and where it leaves
    strike: float  # the foot's tip as it lands: toes up below zero
    push: float  # and as it leaves, heel up
    swing: tuple  # (share of the way back to the front, y, height, tip) in the air
    hip: float = 0.985  # the hip joints' height
    bob: float = 0.04  # how much they rise in the air; below zero they are highest over the standing foot, as in a walk
    lean: float = 8.0
    turn: float = 7.0  # degrees the hips turn with the legs
    width: float = 0.09
    ahead: float = -6.0  # the upper arm's middle, degrees ahead of hanging
    reach: float = 36.0  # and how far it swings from there
    elbow: float = 92.0
    give: float = 14.0  # the elbow closes in front and opens behind
    flat: tuple = (0.18, 0.5)  # the part of the stance with the whole sole down
    gaze: float = 4.0
    across: float = 22.0


JOG = Style(0.8, 0.38, -0.24, 0.46, -4, 46, ((0.24, 0.52, 0.17, 78), (0.46, 0.24, 0.24, 84), (0.7, -0.14, 0.15, 40), (0.88, -0.33, 0.05, 4)))
SPRINT = Style(0.67, 0.3, -0.2, 0.52, 10, 56, ((0.2, 0.56, 0.24, 92), (0.42, 0.24, 0.40, 104), (0.66, -0.26, 0.38, 56), (0.86, -0.42, 0.12, 14)),
               hip=0.985, bob=0.035, lean=14, turn=8, ahead=-6, reach=50, elbow=90, give=12, flat=(0.4, 0.45), across=12)
WALK = Style(1.0, 0.6, -0.40, 0.42, -20, 48, ((0.28, 0.30, 0.055, 52), (0.55, -0.08, 0.035, 14), (0.82, -0.42, 0.04, -14)),
             hip=0.992, bob=-0.014, lean=5, turn=7, ahead=2, reach=30, elbow=62, give=14, flat=(0.16, 0.52), across=12)
KNEES = Style(0.8, 0.34, -0.03, 0.03, 26, 30, ((0.22, 0.10, 0.22, 52), (0.5, -0.30, 0.52, 26), (0.78, -0.12, 0.24, 30)),
              hip=1.0, bob=0.03, lean=-2, turn=5, ahead=2, reach=44, elbow=90, give=10, flat=(0.4, 0.6))


class Stride:
    """The legs and the body of a Style, posed at the time t of the round."""

    def __init__(self, ctx, P, style, slope=0.0, ground=0.0):
        self.sole = keys.soles(ctx, P, style.width)
        self.P, self.style, self.slope, self.ground = P, style, slope, ground
        d, e = style.duty, style.flat
        at = lambda u: style.front + (style.back - style.front) * u  # even speed over the ground
        tip = {0.0: style.strike, e[0] * d: max(0.0, style.strike if style.strike > 0 else 0.0), e[1] * d: max(0.0, style.strike), d: style.push}
        y = {u * d: at(u) for u in (0.0, 0.25, 0.5, 0.75, 1.0)}
        clear = {0.0: 0.0, 0.5 * d: 0.0, d: 0.0}
        for u, a, b, c in style.swing:
            t = d + u * (1 - d)
            y[t], clear[t], tip[t] = a, b, c
        self.y, self.clear, self.tip = keys.track(y, True), keys.track(clear), keys.track(tip)

    def pose(self, t, twist=1.0):
        P, st = self.P, self.style
        mid = st.duty / 2
        sway = math.cos(2 * math.pi * (t - mid))  # +1 over the left foot, -1 over the right
        step = math.cos(2 * math.pi * t)  # +1 as the left foot is in front
        z = st.hip - st.bob * math.cos(4 * math.pi * (t - mid))
        keys.body(P, (0.012 * sway, 0, z + self.ground), pitch=st.lean, roll=-2.0 * sway, yaw=-st.turn * step,
                  side=-1.5 * sway, twist=1.6 * st.turn * step * twist, gaze=st.gaze - 0.6 * self.slope)
        P.turn("neck_01", kit.Quaternion((0, 0, 1), kit.rad(-0.8 * st.turn * step)))  # the face stays ahead
        for side in "lr":
            u = t if side == "l" else (t + 0.5) % 1.0
            tip = self.tip(u)
            keys.step(P, side, st.width, self.y(u), max(0.0, self.clear(u)) + self.sole(tip), tip, slope=self.slope, ground=self.ground)

    def swing(self, side, t):
        """(ahead, elbow) of an arm: it goes with the other leg."""
        st = self.style
        go = -math.cos(2 * math.pi * (t + 0.03)) * SX[side]
        return st.ahead + st.reach * go, st.elbow + st.give * go

    def arms(self, t):
        for side in "lr":
            ahead, bend = self.swing(side, t)
            keys.arm(self.P, side, 13, ahead, bend, self.style.across * kit.ease((ahead + 25) / 55))


def run(ctx, style, muscles, helping, slope=0.0, ground=0.0, static=(), camera=CAMERA, soft=None):
    P = kit.Poser(ctx.rig)
    stride = Stride(ctx, P, style, slope, ground)

    def pose(P, t):
        stride.pose(t)
        stride.arms(t)
        return {}

    return kit.make(ctx, pose, kit.cycle(style.seconds), muscles, helping, P=P, camera=camera, static=static, planted=(), allow=TOUCH,
                    jerk=keys.FLING, soft=soft, flies=True)
