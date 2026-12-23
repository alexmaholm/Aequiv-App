"""Shadow boxing: a straight left and a straight right from the guard, light on the feet."""
import hands
import keys
import kit
from gait import CAMERA, TOUCH
from kit import SX, Vector


def build(entry, ctx):
    if entry["key"] != "punch.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "grip")
    guard_l, guard_r = (0.14, -0.355, 1.455), (0.165, -0.29, 1.475)
    way = keys.tracks({
        "hip": {0.0: (0.030, 0.970), 0.10: (0.032, 0.962), 0.18: (-0.010, 0.972), 0.32: (0.010, 0.976), 0.42: (0.020, 0.960), 0.52: (-0.035, 0.968), 0.68: (0.000, 0.978), 0.80: (0.030, 0.965), 0.90: (0.032, 0.978)},
        "yaw": {0.0: -30, 0.10: -28, 0.18: -38, 0.32: -30, 0.42: -34, 0.52: 14, 0.60: 4, 0.72: -30}, "twist": {0.0: -4, 0.18: -16, 0.32: -4, 0.42: -8, 0.52: 24, 0.60: 12, 0.72: -4}, "pitch": {0.0: 7, 0.18: 10, 0.32: 7, 0.52: 13, 0.72: 7},
        "l": {0.0: guard_l, 0.09: guard_l, 0.185: (0.035, -0.800, 1.455), 0.32: guard_l, 0.46: (0.155, -0.365, 1.475)}, "r": {0.0: guard_r, 0.08: guard_r, 0.18: (0.245, -0.225, 1.475), 0.32: guard_r, 0.42: (0.19, -0.25, 1.465), 0.525: (0.015, -0.775, 1.460), 0.70: guard_r},
        "palm_l": {0.0: 0, 0.10: 0, 0.185: 1, 0.32: 0}, "palm_r": {0.0: 0, 0.42: 0, 0.525: 1, 0.70: 0},
        "y_l": {0.0: -0.215, 0.09: -0.215, 0.165: -0.290, 0.66: -0.290, 0.76: -0.215}, "up_l": {0.09: 0.0, 0.127: 0.026, 0.165: 0.0, 0.66: 0.0, 0.71: 0.026, 0.76: 0.0}, "tip_l": {0.0: 8, 0.52: 4, 0.72: 12},
        "y_r": {0.0: 0.275, 0.16: 0.275, 0.24: 0.215, 0.74: 0.215, 0.84: 0.275}, "up_r": {0.16: 0.0, 0.20: 0.022, 0.24: 0.0, 0.74: 0.0, 0.79: 0.022, 0.84: 0.0}, "tip_r": {0.0: 22, 0.42: 22, 0.52: 42, 0.62: 36, 0.74: 24}, "turn_r": {0.0: 38, 0.42: 38, 0.52: 4, 0.62: 12, 0.74: 38}})

    def pose(P, t):
        v = way(t)
        P.reset()
        keys.body(P, (0, *v["hip"]), pitch=v["pitch"], yaw=v["yaw"], flex=5, twist=v["twist"], gaze=8)
        for bone in ("neck_01", "head"):  # the face stays on the target
            P.turn(bone, kit.Quaternion((0, 0, 1), kit.rad(-0.46 * (v["yaw"] + v["twist"]))))
        keys.step(P, "l", 0.110, v["y_l"], max(0.0, v["up_l"]), v["tip_l"], -10, knee=(-0.05, -1, 0))
        keys.step(P, "r", 0.150, v["y_r"], max(0.0, v["up_r"]), v["tip_r"], v["turn_r"], knee=(0.35, -1, 0))
        for side in "lr":
            x, w = SX[side], v[side]
            P.arm(side, Vector((x * w[0], w[1], w[2])), Vector((x * (0.5 + 0.35 * v[f"palm_{side}"]), 0.25, -1)), blade=(6 * v[f"palm_{side}"], 4 + 12 * v[f"palm_{side}"]))
            f = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            inward, k = Vector((-x, 0, 0)), v[f"palm_{side}"]
            P.hand(side, f, (1 - k) * (inward - inward.dot(f) * f) + k * Vector((-0.12 * x, 0, -1)))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.8), ["shoulders", "triceps"], ["obliques", "chest", "calves"], P=P, planted=(), camera=CAMERA, allow=[*TOUCH, ("arm", "torso"), ("hand", "torso"), ("hand", "head")], jerk=keys.FLING, flies=True)
