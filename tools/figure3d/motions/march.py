"""Marching on the spot with a kettlebell at the chest: one knee up to the hip, then the other."""
import keys
import kit
from motions.squat import Goblet


def build(entry, ctx):
    if entry["key"] != "march.base.kettlebell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    weight = Goblet(ctx, P)
    lift = keys.tracks({"up": {0.03: 0.0, 0.21: 0.435, 0.29: 0.435, 0.47: 0.0}, "y": {0.03: 0.0, 0.21: -0.335, 0.29: -0.335, 0.47: 0.0}, "tip": {0.0: 0.0, 0.10: 34, 0.25: 16, 0.40: 20, 0.49: 0.0}})
    sway = keys.track({0.25: 0.050, 0.75: -0.050}, smooth=True)

    def pose(P, t):
        P.reset()
        x = sway(t)
        keys.body(P, (x, 0.0, kit.HIP - 0.012), pitch=-1, roll=-26 * x, flex=1, gaze=3)
        for side in "lr":
            v = lift((t + (0.5 if side == "l" else 0.0)) % 1.0)
            keys.step(P, side, 0.095, v["y"], max(0.0, v["up"]), v["tip"], 7, knee=(0.10, -1, 0.3))
        return weight.lay()[0]

    return kit.make(ctx, pose, kit.cycle(1.7), ["abs", "obliques"], ["quads", "glutes", "biceps"], P=P, held=weight.held(), planted=(), jerk=keys.FLING, flies=True, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg"), ("arm", "arm"), ("hand", "hand"), ("arm", "leg")])
