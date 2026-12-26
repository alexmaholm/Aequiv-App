"""Back extensions: on a 45-degree bench until the body is one line, and sitting against a machine's roller."""
import math

import equipment
import kit
from cables import Seated
from kit import SX, Vector, mix, rad
from machines import SIDE, SOFT, grips, leg_by, middle, turned
from motions.core import temples

SLOPE = 45.0


def bench(ctx):
    P, tube, block = kit.Poser(ctx.rig), equipment.tube, equipment.block
    skin = kit.Skin(ctx, P)
    a = rad(SLOPE)
    along, front = Vector((0, math.sin(a), -math.cos(a))), Vector((0, -math.cos(a), -math.sin(a)))  # towards the feet, and out from the thighs
    hip = Vector((0, 0, 0.93))

    def lie(s):
        P.reset()
        P.hips(hip, pitch=mix(108, SLOPE - 1, s))
        P.spine(mix(28, -3, s))
        P.gaze(mix(104, 52, s))
        for side in "lr":
            d = along + Vector((SX[side] * 0.035, 0, 0))
            leg_by(P, side, d, d, point=0)

    lie(1)
    out = lambda p, q: ((p - q).dot(along), (p - q).dot(front))
    thigh = max(f for d, f in (out(p, hip) for p in skin.points("thigh", "pelvis")) if 0.12 < d < 0.30)
    ankle = (P.head("foot_l") + P.head("foot_r")) / 2
    calf = min(f for d, f in (out(p, ankle) for p in skin.points("calf")) if -0.14 < d < -0.05)
    sole = max(d for d, f in (out(p, ankle) for p in skin.points("foot", "ball")))
    pad = hip + 0.215 * along + (thigh + 0.024) * front
    plate = ankle + (sole + 0.010) * along + 0.05 * front
    roll = ankle - 0.095 * along + (calf - 0.040) * front
    spine = pad + 0.05 * front  # the rail the pad and the plate sit on
    foot = plate - 0.02 * along + 0.02 * front
    gear = equipment.group("Bench", [block("ThighPad", (0.40, 0.19, 0.075), pad, turn=-SLOPE), block("Plate", (0.40, 0.27, 0.02), plate, "steel", 0.005, turn=SLOPE),
        tube("Rail", spine, foot + 0.10 * front, 0.026), tube("Post", spine + 0.05 * along, (0, spine.y - 0.08, 0.03), 0.032), tube("Post", foot + 0.09 * front - 0.03 * along, (0, foot.y - 0.03, 0.03), 0.028),
        tube("Beam", (0, spine.y - 0.10, 0.026), (0, foot.y + 0.10, 0.026), 0.026), tube("Foot", (-0.30, spine.y - 0.10, 0.026), (0.30, spine.y - 0.10, 0.026), 0.026),
        tube("Foot", (-0.26, foot.y + 0.10, 0.026), (0.26, foot.y + 0.10, 0.026), 0.026), tube("Roller", roll - Vector((0.21, 0, 0)), roll + Vector((0.21, 0, 0)), 0.042, "pad"),
        tube("Axle", roll - Vector((0.225, 0, 0)), roll + Vector((0.225, 0, 0)), 0.013, "iron"), tube("Stem", roll, (0, plate.y, plate.z), 0.014)])

    def pose(P, s):
        lie(s)
        temples(P)
        return {}

    return kit.make(ctx, pose, kit.reps(1.35, 0.35), ["lower_back"], ["glutes", "hams"], P=P, static=[gear], planted=(), camera=SIDE,
                    soft={"ThighPad": 0.028, "Roller": 0.012, "Plate": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "head"), ("hand", "head"), ("leg", "leg")])


def machine(ctx):
    sit = Seated(ctx, top=0.50, feet=-0.44, width=0.16)
    P, tube, block, skin = sit.P, equipment.tube, equipment.block, sit.skin

    def trunk(s):
        sit.pose(mix(24, -7, s), spine=mix(27, -5, s), gaze=mix(34, 4, s))

    trunk(0.5)
    c = P.head("spine_03").copy()
    r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
    up, fwd = r @ kit.UP, r @ kit.FORWARD
    back = min((p - c).dot(fwd) for p in skin.points("spine", "clavicle") if abs((p - c).dot(up) - 0.06) < 0.05 and abs(p.x) < 0.15)
    spot, start = c + 0.06 * up + (back - 0.040) * fwd, P.M["spine_03"].inverted()
    where = lambda: P.M["spine_03"] @ start @ spot
    way = []
    for s in (0, 0.5, 1):
        trunk(s)
        way.append(where())
    axle = middle(*way)
    angle = lambda p: math.degrees(math.atan2(axle.y - p.y, p.z - axle.z))
    x, first = 0.374, angle(way[1])
    arm = equipment.group("Lever", [tube("Roller", (-0.20, spot.y, spot.z), (0.20, spot.y, spot.z), 0.048, "pad"), tube("Axle", (-x, spot.y, spot.z), (x, spot.y, spot.z), 0.014, "iron"),
        *[m for q in (x, -x) for m in (tube("Lever", (q, spot.y, spot.z), (q, axle.y, axle.z), 0.017), equipment.ball("Bend", 0.0172, (q, spot.y, spot.z), "steel"), tube("Hub", (q - 0.02, axle.y, axle.z), (q + 0.02, axle.y, axle.z), 0.034, "iron"))]], at=axle)
    trunk(1)
    low = max(p.y for p in skin.points("pelvis", "spine") if abs(p.z - 0.66) < 0.05 and abs(p.x) < 0.10)
    post = low + 0.16
    a = P.head("upperarm_l")
    meshes, held, hold = grips(P, (0.262, a.y - 0.235, 0.545), (0, -1, 0), (0.25, 1, 0.1))
    q = x + 0.03
    frame = equipment.group("Machine", [block("Seat", (0.36, 0.42, 0.09), (0, -0.10, 0.455)), tube("Post", (0, post, 0.03), (0, post, axle.z), 0.034), tube("Beam", (0, post, 0.40), (0, -0.28, 0.40), 0.030),
        tube("Leg", (0, -0.26, 0.40), (0, -0.26, 0.03), 0.030), tube("Foot", (-0.28, -0.26, 0.026), (0.28, -0.26, 0.026), 0.026), tube("Foot", (-0.30, post, 0.026), (0.30, post, 0.026), 0.026), tube("Beam", (0, -0.26, 0.026), (0, post, 0.026), 0.024),
        *[m for k in (q, -q) for m in (tube("Bracket", (k, axle.y, axle.z), (k, post, axle.z), 0.020), equipment.ball("Corner", 0.0202, (k, post, axle.z), "steel"),
                                     tube("Side", (math.copysign(0.262, k), a.y - 0.165, 0.545), (math.copysign(0.262, k), a.y - 0.165, 0.42), 0.012), tube("Side", (math.copysign(0.262, k), a.y - 0.165, 0.42), (0, a.y - 0.165, 0.42), 0.012))],
        tube("Cross", (-q, post, axle.z), (q, post, axle.z), 0.020), *meshes])

    def pose(P, s):
        trunk(s)
        hold(blade=(0, 0))
        return {arm: turned(axle, first - angle(where()))}

    return kit.make(ctx, pose, kit.reps(1.3, 0.3), ["lower_back"], ["glutes", "hams", "lats"], P=P, held=held, static=[frame], camera=SIDE,
                    soft={**SOFT, "Roller": 0.014}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "leg"), ("hand", "leg")])


def build(entry, ctx):
    if entry["key"] == "hyperext.base.none":
        return bench(ctx)
    if entry["key"] == "hyperext.base.none-machine":
        return machine(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
