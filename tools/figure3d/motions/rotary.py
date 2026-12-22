"""Rotary torso machine: sitting still from the hips down, the chest and the handles turn from side to side."""
import math

import equipment
import keys
import kit
from cables import FACING
from kit import SX, Matrix, Vector
from machines import SOFT, Chair

TURN = 37.0


def rotary(ctx):
    chair = Chair(ctx, lean=1, tall=0.30, half=0.13)
    P, tube, skin = chair.P, equipment.tube, chair.skin
    way = keys.track({0.0: -1.0, 0.06: -1.0, 0.44: 1.0, 0.56: 1.0, 0.94: -1.0})

    def trunk(v):
        chair.pose()
        P.spine(0, twist=TURN * v)
        r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        f = r @ kit.FORWARD
        return math.atan2(f.x, -f.y)

    trunk(0)
    a = P.head("upperarm_l").copy()
    hand = Vector((0.205, a.y - 0.375, a.z - 0.115))
    mid = Vector((0, P.head("spine_03").y, 0))
    top = max(p.z for p in skin.points("head")) + 0.10
    shafts = {s: tube("Shaft", (SX[s] * hand.x, hand.y, hand.z - 0.075), (SX[s] * hand.x, hand.y, hand.z + 0.085), equipment.BAR_RADIUS, "iron") for s in "lr"}
    yoke = equipment.group("Yoke", [*shafts.values(), tube("Hub", (0, mid.y, top - 0.045), (0, mid.y, top + 0.045), 0.040, "iron"), *[m for x in (1, -1) for m in (
        tube("Arm", (0, mid.y, top), (x * hand.x, hand.y, top), 0.019), equipment.ball("Corner", 0.0192, (x * hand.x, hand.y, top), "steel"),
        tube("Drop", (x * hand.x, hand.y, top), (x * hand.x, hand.y, hand.z + 0.08), 0.0165))]], at=mid)
    knee = P.head("calf_l")
    wide = max(abs(p.x) for p in skin.points("thigh", "calf") if abs(p.y - knee.y - 0.05) < 0.03 and p.z > knee.z - 0.06)
    post, low, behind = chair.post, chair.top - 0.12, knee.y + 0.20  # behind the calves
    frame = equipment.group("Machine", [*chair.meshes, tube("Column", (0, post, chair.top + 0.40), (0, post, top + 0.095), 0.030), equipment.ball("Bend", 0.0302, (0, post, top + 0.095), "steel"),
        tube("Boom", (0, post, top + 0.095), (0, mid.y, top + 0.095), 0.030), tube("Pin", (0, mid.y, top + 0.125), (0, mid.y, top + 0.04), 0.034),
        tube("Foot", (-0.30, post, 0.026), (0.30, post, 0.026), 0.026),
        *[m for x in (1, -1) for m in (equipment.block("KneePad", (0.05, 0.17, 0.12), (x * (wide + 0.022), knee.y + 0.05, knee.z)), tube("Stay", (x * (wide + 0.055), knee.y + 0.05, knee.z - 0.02), (x * (wide + 0.055), behind, low), 0.016), equipment.ball("Corner", 0.0162, (x * (wide + 0.055), behind, low), "steel"),
                                     tube("Stay", (x * (wide + 0.055), behind, low), (0, behind, low), 0.016))], tube("Beam", (0, behind, low), (0, 0, low), 0.028)])
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, t):
        turn = trunk(way(t))
        r = Matrix.Rotation(turn, 4, "Z")
        m = Matrix.Translation(mid) @ r
        out = {yoke: m}
        for side in "lr":
            x = SX[side]
            at = m @ (Vector((x * hand.x, hand.y, hand.z)) - mid)
            P.hold(side, at, kit.UP, r.to_3x3() @ Vector((x * 0.55, 0.15, -1)), blade=(0, 6))
            out[grips[side]] = kit.bar_matrix(at, kit.UP)
        return out

    work = lambda t: abs(way(t + 0.02) - way(t - 0.02)) / 0.24
    return kit.make(ctx, pose, keys.pulse(3.6, lambda t: 0.35 + 0.65 * min(1.0, work(t))), ["obliques"], ["abs"], P=P, held=[kit.Held(s, shafts[s], grips[s]) for s in "lr"], static=[frame],
                    camera=FACING, soft={**SOFT, "KneePad": 0.012}, allow=[("upperarm", "torso"), ("leg", "torso")])
