"""Cycling: the feet go round with the pedals; on the fan bike the handles go to and fro with them."""
import math

import equipment
import keys
import kit
from kit import FORWARD, SX, UP, Matrix, Vector
from machines import SIDE, grips

HIP, CRANK, ARM = Vector((0, 0, 1.150)), Vector((0, -0.235, 0.315)), 0.170  # the hips, the pedals' axle and the length of its arms
STEP = 0.118  # how far out the feet stand


def pedal(side, t):
    a = 2 * math.pi * (t + (0.0 if side == "r" else 0.5))
    return CRANK + ARM * Vector((0, -math.sin(a), math.cos(a)))


def frame(front, fan):
    tube, block, ball = equipment.tube, equipment.block, equipment.ball
    wheel = Vector((0, front, 0.36 if not fan else 0.42))
    meshes = [tube("Beam", (0, 0.42, 0.045), (0, front - 0.12, 0.045), 0.032), tube("Foot", (-0.27, 0.42, 0.028), (0.27, 0.42, 0.028), 0.028), tube("Foot", (-0.27, front - 0.12, 0.028), (0.27, front - 0.12, 0.028), 0.028),
              tube("SeatPost", (0, 0.10, 0.05), (0, 0.045, HIP.z - 0.13), 0.028), tube("Stay", (0, 0.092, 0.30), CRANK, 0.026), tube("Stay", CRANK, wheel, 0.026), tube("Bottom", CRANK - Vector((0.036, 0, 0)), CRANK + Vector((0.036, 0, 0)), 0.036, "iron"),
              block("Saddle", (0.185, 0.155, 0.055), (0, 0.075, HIP.z - 0.112), bevel=0.024), block("Nose", (0.055, 0.20, 0.048), (0, -0.055, HIP.z - 0.114), bevel=0.022)]
    if fan:
        n = 12
        ring = [wheel + 0.335 * Vector((0, math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48))) for i in range(48)]
        meshes += [m for x in (0.055, -0.055) for m in (*[tube("Ring", a + Vector((x, 0, 0)), b + Vector((x, 0, 0)), 0.009, "steel", 12) for a, b in zip(ring, ring[1:] + ring[:1])],
                   *[tube("Spoke", wheel + Vector((x, 0, 0)), ring[4 * i] + Vector((x, 0, 0)), 0.004, "steel", 8) for i in range(n)])]
        meshes += [tube("Hub", wheel - Vector((0.066, 0, 0)), wheel + Vector((0.066, 0, 0)), 0.045, "iron"), tube("Fork", (0, front - 0.12, 0.05), wheel, 0.026)]
    else:
        meshes += [tube("Wheel", wheel - Vector((0.019, 0, 0)), wheel + Vector((0.019, 0, 0)), 0.235, "iron", 96), tube("Rim", wheel - Vector((0.024, 0, 0)), wheel + Vector((0.024, 0, 0)), 0.055, "steel", 48), tube("Fork", (0, front - 0.12, 0.05), wheel, 0.024)]
    return meshes


def cranks():
    tube = equipment.tube
    arms = equipment.group("Cranks", [m for x, d in ((-0.052, 1), (0.052, -1)) for m in (tube("Crank", (x, 0, 0), (x, 0, d * ARM), 0.013, "iron"), equipment.ball("End", 0.0145, (x, 0, d * ARM), "iron"),
                                      tube("Spindle", (x, 0, d * ARM), (x * 1.30, 0, d * ARM), 0.008, "iron"))])
    plates = {s: equipment.group(f"Pedal_{s}", [equipment.block("Plate", (0.100, 0.105, 0.020), (SX[s] * STEP, 0, 0), "rubber", 0.006)]) for s in "lr"}
    return arms, plates


def ride(ctx, fan=False):
    P = kit.Poser(ctx.rig)
    lean, front = (17.0, -0.80) if fan else (40.0, -0.66)
    arms, plates = cranks()
    meshes = frame(front, fan)
    heel = keys.track({0.0: 9, 0.25: 7, 0.50: 20, 0.75: 27})  # the heel comes up as the foot pulls through

    def sit(t):
        P.reset()
        rock = math.cos(2 * math.pi * t)
        keys.body(P, HIP, pitch=lean, roll=0.8 * rock, flex=9 if fan else 11, gaze=6 if fan else 16)
        for side in "lr":
            x, p = SX[side], pedal(side, t)
            tip = heel((t + (0.0 if side == "r" else 0.5)) % 1.0)
            ball = p + Vector((x * (STEP - 0.004), 0.004, 0.0205 + kit.BALL))
            P.leg(side, P.ankle_on_toes(side, ball, tip, 3), Vector((x * 0.04, -1, 0.2)))
            P.foot(side, 3, tip)

    sit(0)
    a = P.head("upperarm_l").copy()
    if fan:
        reach, axle, hand = 0.105, Vector((0, front + 0.36, 0.44)), Vector((0.235, a.y - 0.405, a.z - 0.205))
        out = 0.235
        levers, shafts = {}, {}
        for side in "lr":
            x = SX[side]
            foot, top = Vector((x * out, axle.y, axle.z)), Vector((x * hand.x, hand.y, hand.z))
            d = (top - foot).normalized()
            shafts[side] = equipment.tube("Shaft", top - 0.085 * d, top + 0.085 * d, equipment.BAR_RADIUS, "iron")
            levers[side] = equipment.group(f"Lever_{side}", [shafts[side], equipment.tube("Lever", foot, top - 0.08 * d, 0.0165), equipment.tube("Hub", foot - Vector((0.02, 0, 0)), foot + Vector((0.02, 0, 0)), 0.03, "iron")], at=foot)
        long = (Vector((0, hand.y, hand.z)) - axle).length
        meshes += [equipment.tube("Axle", (-out, axle.y, axle.z), (out, axle.y, axle.z), 0.018), equipment.tube("Stay", axle, (0, front, 0.42), 0.022)]
        grip = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
        held = [kit.Held(s, shafts[s], grip[s]) for s in "lr"]
    else:
        spot = (0.205, a.y - 0.395, a.z - 0.335)
        handles, held, hold = grips(P, spot, (-1, 0, 0), (0.7, 0.35, -0.8))
        meshes += [*handles, equipment.tube("HandleBar", (-0.27, spot[1], spot[2]), (0.27, spot[1], spot[2]), 0.0145, "iron"), equipment.tube("Stem", (0, spot[1], spot[2]), (0, front + 0.09, 0.62), 0.026),
                   equipment.tube("Stem", (0, front + 0.09, 0.62), (0, front, 0.36), 0.026), equipment.ball("Bend", 0.0262, (0, front + 0.09, 0.62), "steel")]
    still = equipment.group("Bike", meshes)

    def pose(P, t):
        sit(t)
        out_ = {arms: Matrix.Translation(CRANK) @ Matrix.Rotation(2 * math.pi * t, 4, "X"), **{plates[s]: Matrix.Translation(pedal(s, t)) for s in "lr"}}
        if not fan:
            hold(blade=(2, 6))
            return out_
        for side in "lr":
            x = SX[side]
            ahead = -(CRANK.y - pedal(side, t).y) / ARM * reach  # the hand goes back as the foot on its side goes ahead
            turn = Matrix.Rotation(math.asin(ahead / long), 4, "X")
            m = Matrix.Translation((x * out, axle.y, axle.z)) @ turn
            at = m @ Vector((x * (hand.x - out), hand.y - axle.y, hand.z - axle.z))
            along = (turn.to_3x3() @ Vector((0, hand.y - axle.y, hand.z - axle.z))).normalized()
            P.hold(side, at, along, Vector((x * 0.55, 0.6, -0.8)), blade=(0, 6 + 60 * ahead))
            out_.update({levers[side]: m, grip[side]: kit.bar_matrix(at, along)})
        return out_

    return kit.make(ctx, pose, kit.cycle(0.92 if fan else 0.83), ["quads", "glutes"], ["calves", "hams", "shoulders", "back"] if fan else ["calves", "hams"], P=P, held=held, static=[still], planted=(), camera=SIDE,
                    soft={"Saddle": 0.05, "Nose": 0.045, "Plate": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")], jerk=keys.FLING, flies=True)


def build(entry, ctx):
    if entry["key"] in ("bike.base.none", "bike.assault.none"):
        return ride(ctx, fan="assault" in entry["key"])
    raise NotImplementedError(f"{entry['key']}: not made yet")
