"""Machine crunch: sitting, a handle beside each shoulder, the trunk rolls together over the belly."""
import math

import equipment
import kit
from cables import FACING
from kit import SX, Vector, mix
from machines import SOFT, Chair, middle, turned


def build(entry, ctx):
    if entry["key"] != "machinecrunch.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    chair = Chair(ctx, lean=3, tall=0.44)
    P, tube = chair.P, equipment.tube
    wide, out = 0.245, 0.375

    def trunk(s):
        chair.sit.pose(-3, spine=mix(-2, 47, s), gaze=mix(2, 38, s))

    trunk(0)
    a = P.head("upperarm_l")
    grip, back = Vector((0, a.y - 0.225, a.z + 0.095)), P.M["spine_03"].inverted()
    where = lambda: P.M["spine_03"] @ back @ grip
    way = []
    for s in (0, 0.5, 1):
        trunk(s)
        way.append(where())
    axle = middle(*way)
    angle = lambda p: math.degrees(math.atan2(axle.y - p.y, p.z - axle.z))
    post, start = chair.post, angle(way[0])
    shafts = {s: tube("Shaft", (SX[s] * (wide - 0.085), grip.y, grip.z), (SX[s] * out, grip.y, grip.z), equipment.BAR_RADIUS, "iron") for s in "lr"}
    yoke = equipment.group("Yoke", [*shafts.values(), *[m for x in (out, -out) for m in (
        equipment.ball("Elbow", 0.0172, (x, grip.y, grip.z), "steel"), tube("Lever", (x, grip.y, grip.z), (x, axle.y, axle.z), 0.017),
        tube("Hub", (x - 0.02, axle.y, axle.z), (x + 0.02, axle.y, axle.z), 0.034, "iron"))]], at=axle)
    side = out + 0.045
    frame = equipment.group("Machine", [*chair.meshes, *[m for x in (side, -side) for m in (
        tube("Bracket", (x, axle.y - 0.02, axle.z), (x, post, axle.z), 0.022), equipment.ball("Corner", 0.0222, (x, post, axle.z), "steel"))],
        tube("Cross", (-side, post, axle.z), (side, post, axle.z), 0.022), tube("Foot", (-0.30, post, 0.026), (0.30, post, 0.026), 0.026)])
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, s):
        trunk(s)
        m = turned(axle, start - angle(where()))
        r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        left, up, fwd = r @ kit.LEFT, r @ kit.UP, r @ kit.FORWARD
        out_ = {yoke: m}
        for side in "lr":
            x = SX[side]
            at, thumb = m @ (Vector((x * wide, grip.y, grip.z)) - axle), Vector((-x, 0, 0))
            P.hold(side, at, thumb, x * 0.40 * left - up + 0.35 * fwd, blade=(4, 8))
            out_[grips[side]] = kit.bar_matrix(at, thumb)
        return out_

    return kit.make(ctx, pose, kit.reps(1.15, 0.3), ["abs"], ["obliques"], P=P, held=[kit.Held(s, shafts[s], grips[s]) for s in "lr"], static=[frame], camera=FACING,
                    soft=SOFT, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "arm")])
