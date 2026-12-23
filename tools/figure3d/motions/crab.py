"""Crab walk: belly up on hands and feet, the opposite hand and foot step together."""
import hands
import keys
import kit
from kit import SX, Vector
from motions.climber import crawl


def build(entry, ctx):
    if entry["key"] != "crab.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    for side in "lr":
        kit.palm(P, side, Vector((SX[side] * 0.3, -0.35, 1.2)), Vector((SX[side], 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    go = 0.21
    hand, foot = crawl(0.300, 0.300 + go, 0.050), crawl(-0.605, -0.605 + go, 0.060)
    sway = keys.tracks({"x": {0.30: 0.020, 0.80: -0.020}, "z": {0.05: 0.352, 0.30: 0.362, 0.55: 0.352, 0.80: 0.362}, "roll": {0.30: 2.0, 0.80: -2.0}, "yaw": {0.02: 3.0, 0.52: -3.0}}, smooth=("x", "z", "roll", "yaw"))

    def pose(P, t):
        v = sway(t)
        P.reset()
        keys.body(P, (v["x"], 0.0, v["z"]), pitch=-61, roll=v["roll"], yaw=v["yaw"], flex=6, twist=-1.6 * v["yaw"], gaze=-2)
        for side in "lr":
            x = SX[side]
            h, f = hand((t + (0.0 if side == "r" else 0.5)) % 1.0), foot((t + (0.5 if side == "r" else 0.0)) % 1.0)
            keys.step(P, side, 0.150, f["y"], max(0.0, f["up"]), 0, 8, knee=(0.10, -0.35, 1))
            kit.palm(P, side, Vector((x * 0.265, h["y"], wrist + max(0.0, h["up"]))), Vector((x * 0.5, 1, 0.1)), -20, blade=(-2, -10))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.35), ["triceps", "glutes"], ["shoulders", "abs", "hams"], P=P, planted=(), camera=Vector((-3.0, -2.6, 1.1)), allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")], jerk=keys.FLING, flies=True)
