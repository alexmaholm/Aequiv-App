"""Renegade row: a plank on two dumbbells, one at a time is rowed up to the hip."""
import equipment
import hands
import keys
import kit
from kit import FORWARD, SX, Vector, mixv
from motions.pushup import Plank


def build(entry, ctx):
    if entry["key"] != "renegade.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    size = max(p[1] for p in equipment.PLATES)  # the weights stand on the floor
    plank = Plank(ctx, wide=0.215, toe_x=0.235)
    plank.up = size + 0.081 - plank.wrist
    P = plank.P
    hands.use(P, "grip")
    high = plank.arm_height()
    way = keys.tracks({"up": {0.04: 0.0, 0.20: 1.0, 0.27: 1.0, 0.44: 0.0}, "sway": {0.06: 0.0, 0.16: 1.0, 0.31: 1.0, 0.42: 0.0}})

    def pose(P, t):
        r, l = way(t), way((t + 0.5) % 1.0)
        plank.pose(high - 0.004, gaze=70, toes=())
        shift = 0.030 * (r["sway"] - l["sway"])
        P.shift("pelvis", Vector((shift, 0, 0)))
        ball = Vector((0, 0.965, plank.ball))
        for side in "lr":
            P.on_toes(side, (SX[side] * 0.235, ball.y, ball.z), 68, 0, Vector((0, -0.3, -1)))
        out = {}
        for side, v in (("r", r), ("l", l)):
            x, s = SX[side], v["up"]
            at = mixv((x * 0.215, plank.y, size + 0.0005), (x * 0.255, plank.y + 0.265, size + 0.335), s)
            at.y += 0.05 * kit.math.sin(kit.math.pi * s)
            P.hold(side, at, FORWARD, mixv((x * 0.35, 1, 0.1), (x * 0.25, 0.35, 1), s), blade=(0, 14 * (1 - s) - 8 * s))
            out[gear[side]] = kit.bar_matrix(at, FORWARD)
        return out

    return kit.make(ctx, pose, keys.pulse(3.4, lambda t: 0.35 + 0.65 * max(way(t)["up"], way((t + 0.5) % 1.0)["up"])), ["back", "abs"], ["biceps", "obliques", "triceps"], P=P, held=kit.each_held(gear), planted=("ball_l", "ball_r"), slack=0.012,
                    camera=Vector((-3.1, -2.3, 1.0)), allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso")])
