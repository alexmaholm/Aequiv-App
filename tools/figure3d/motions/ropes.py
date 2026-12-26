"""Battle ropes: a half squat, the arms beat up and down in turn and a wave runs out along each rope."""
import math

import equipment
import keys
import kit
from kit import SX, UP, Vector
from machines import SIDE

PIECES, FAR, WAVES, BEAT = 30, -2.30, 2.4, 0.150  # pieces of each rope, where it is fastened, waves on it, how far the hands beat


def build(entry, ctx):
    if entry["key"] != "ropes.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P, r = kit.Poser(ctx.rig), equipment.BAR_RADIUS
    ends = {s: equipment.group(f"End_{s}", [equipment.cylinder("Shaft", r, 0.17, 0, "rope")]) for s in "lr"}
    ropes = {s: [equipment.cable(f"Rope_{s}_{i}", r, "rope") for i in range(PIECES)] for s in "lr"}
    knots = {s: [equipment.ball(f"Knot_{s}_{i}", r * 1.004, (0, 0, 0), "rope") for i in range(PIECES)] for s in "lr"}
    post = equipment.group("Anchor", [equipment.block("Base", (0.44, 0.22, 0.022), (0, FAR - 0.02, 0.011), "steel", 0.005), equipment.tube("Post", (0, FAR - 0.02, 0.02), (0, FAR - 0.02, 0.16), 0.032), equipment.tube("Ring", (-0.17, FAR, 0.045), (0.17, FAR, 0.045), 0.019, "iron")])

    def line(hand, x, t):
        """Points along the rope: it drops from the fist, meets the floor and lies there but for the waves."""
        pts = []
        for i in range(PIECES + 1):
            u = i / PIECES
            y = hand.y - 0.012 - (hand.y - FAR) * (0.40 * u + 0.60 * u ** 1.6)
            drop = (hand.z - 0.085 - r) * (1 - u) ** 4.2
            wave = 0.125 * min(1.0, u / 0.16) * (1 - u) ** 0.9 * (1 + math.sin(2 * math.pi * (t - WAVES * u)))
            pts.append(Vector((x * (abs(hand.x) * (1 - u) + 0.115 * u), y, r + 0.002 + drop + wave)))
        pts[-1].z = 0.045
        return pts

    def pose(P, t):
        P.reset()
        beat = math.sin(2 * math.pi * t)
        keys.body(P, (0, 0.115, 0.790 + 0.006 * math.cos(4 * math.pi * t)), pitch=24, flex=6, twist=5 * beat, gaze=16)
        out = {}
        for side in "lr":
            x = SX[side]
            keys.step(P, side, 0.205, 0.0, 0.0, 0, 18, knee=(0.32, -1, 0))
            go = beat if side == "r" else -beat
            at = Vector((x * 0.175, -0.545 - 0.03 * go, 0.985 + BEAT * go))
            thumb = Vector((-x * 0.10, 0.10 - 0.20 * go, 1)).normalized()
            P.hold(side, at, thumb, Vector((x * 0.55, 0.6, -0.8)), blade=(3 * go, 6))
            out[ends[side]] = kit.bar_matrix(at, thumb)
            pts = line(at, x, t if side == "r" else t + 0.5)
            pts[0] = at - 0.083 * thumb
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                out[ropes[side][i]] = kit.stretch(a, b)
                out[knots[side][i]] = kit.Matrix.Translation(a)
        return out

    return kit.make(ctx, pose, kit.cycle(0.8), ["shoulders"], ["abs", "biceps", "back", "quads"], P=P, held=kit.each_held(ends), static=[post], camera=SIDE, allow=[("upperarm", "torso"), ("leg", "torso")], jerk=keys.FLING, flies=True)
