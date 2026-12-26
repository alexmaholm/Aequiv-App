"""Side steps with a band round the legs: low, one foot out, the other after it, and back again."""
import keys
import kit
from bands import Loop
from kit import Vector

STEP, WIDE = 0.30, 0.155


def build(entry, ctx):
    if entry["key"] != "latstep.base.band":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    run = keys.tracks({
        "x": {0.0: 0.0, 0.05: 0.01, 0.23: 0.16, 0.42: 0.29, 0.5: 0.30, 0.55: 0.29, 0.73: 0.14, 0.92: 0.01},
        "l": {0.03: 0.0, 0.20: STEP, 0.75: STEP, 0.92: 0.0}, "r": {0.25: 0.0, 0.42: STEP, 0.53: STEP, 0.70: 0.0},
        "lift_l": {0.03: 0.0, 0.115: 0.065, 0.20: 0.0, 0.75: 0.0, 0.835: 0.065, 0.92: 0.0},
        "lift_r": {0.25: 0.0, 0.335: 0.065, 0.42: 0.0, 0.53: 0.0, 0.615: 0.065, 0.70: 0.0}}, smooth=("x",))

    def stance(t):
        f = run(t)
        P.reset()
        keys.body(P, (f["x"], 0.17, 0.835), pitch=26, flex=4, gaze=12)
        keys.step(P, "l", WIDE + f["l"], 0.0, f["lift_l"], 0, 8, (0.10, -1, 0))
        keys.step(P, "r", WIDE - f["r"], 0.0, f["lift_r"], 0, 8, (0.10, -1, 0))
        for side in "lr":
            keys.arm(P, side, 16, 34, 98, 26, lean=20)

    stance(0.0)
    loop = Loop(P, skin, "thigh", 0.42)

    def pose(P, t):
        stance(t)
        return loop.lay()

    return kit.make(ctx, pose, keys.rounds(2.6), ["glute_side"], ["glutes", "quads"], P=P, planted=(), jerk=12,
                    soft={"Wrap": 0.008, "Band": 0.008}, allow=[("upperarm", "torso"), ("leg", "torso")])
