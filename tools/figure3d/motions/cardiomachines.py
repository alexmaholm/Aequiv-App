"""The cardio machines that drive arms and legs together: cross trainer, ski machine and climbing ladder."""
import math

import equipment
import hands
import keys
import kit
from cables import Line
from kit import FORWARD, SX, Matrix, Vector, rad
from machines import SIDE

TOUCH = [("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")]


def crosstrainer(ctx):
    """Each foot stands on a bar from a crank behind to the lower end of a hand lever in front: the levers' own geometry
    gives the path of the feet, and the hand goes back as the foot on its side goes ahead."""
    P, tube, block, ball = kit.Poser(ctx.rig), equipment.tube, equipment.block, equipment.ball
    crank, r = Vector((0, 0.66, 0.30)), 0.170
    pivot, down, up = Vector((0, -0.385, 0.95)), 0.68, 0.50
    long, foot_at, wide, step = 1.045, 0.40, 0.250, 0.125
    lift = 0.052  # the plates' tops over the bars
    levers, bars, shafts, grips, spins = {}, {}, {}, {}, {}
    for side in "lr":
        x = SX[side]
        shafts[side] = tube("Shaft", (0, 0, up - 0.085), (0, 0, up + 0.085), equipment.BAR_RADIUS, "iron")
        levers[side] = equipment.group(f"Lever_{side}", [shafts[side], tube("Lever", (0, 0, -down), (0, 0, up - 0.08), 0.0165), ball("Joint", 0.024, (0, 0, -down), "iron"), tube("Hub", (-0.022, 0, 0), (0.022, 0, 0), 0.034, "iron")])
        y = -(1 - foot_at) * long
        bars[side] = equipment.group(f"Bar_{side}", [tube("Bar", (0, 0, 0), (0, -long, 0), 0.0185), ball("Joint", 0.024, (0, 0, 0), "iron"), block("Plate", (0.135, 0.33, 0.022), (-x * (wide - step), y, lift - 0.011), "rubber", 0.008),
                                                    tube("Carrier", (0, y, 0), (-x * (wide - step), y, 0.018), 0.016)])
        spins[side] = equipment.group(f"Crank_{side}", [tube("Crank", (x * 0.12, 0, 0), (x * 0.12, 0, r), 0.016, "iron"), tube("Pin", (x * 0.12, 0, r), (x * wide, 0, r), 0.012, "iron")])
        grips[side] = equipment.group(f"Grip_{side}", [])
    still = equipment.group("Machine", [tube("Beam", (0, 1.0, 0.035), (0, -0.66, 0.035), 0.032), tube("Foot", (-0.29, 1.0, 0.028), (0.29, 1.0, 0.028), 0.028), tube("Foot", (-0.32, -0.66, 0.028), (0.32, -0.66, 0.028), 0.028),
        tube("Column", (0, -0.62, 0.04), (0, pivot.y - 0.03, pivot.z), 0.036), tube("Axle", (-wide - 0.03, pivot.y, pivot.z), (wide + 0.03, pivot.y, pivot.z), 0.020), tube("Column", (0, pivot.y - 0.03, pivot.z), (0, pivot.y - 0.10, 1.30), 0.026),
        block("Console", (0.20, 0.035, 0.14), (0, pivot.y - 0.115, 1.37), "steel", 0.012, turn=16), tube("Wheel", crank - Vector((0.045, 0, 0)), crank + Vector((0.045, 0, 0)), 0.255, "iron", 96), tube("Rim", crank - Vector((0.050, 0, 0)), crank + Vector((0.050, 0, 0)), 0.09, "steel", 48),
        tube("Shaft0", crank - Vector((0.13, 0, 0)), crank + Vector((0.13, 0, 0)), 0.020, "iron"), tube("Post", (0, crank.y + 0.10, 0.04), crank, 0.028)])

    def side_of(side, t):
        a = 2 * math.pi * (t + (0.0 if side == "r" else 0.5))
        rear = crank + r * Vector((0, -math.sin(a), math.cos(a)))
        lo, hi = -0.7, 0.7
        for _ in range(40):  # the lever's angle that lets the bar reach from the crank
            mid = (lo + hi) / 2
            front = pivot + down * Vector((0, math.sin(mid), -math.cos(mid)))
            lo, hi = (mid, hi) if (front - rear).length > long else (lo, mid)
        return a, rear, mid, math.asin((rear.z - front.z) / long)

    bob = keys.track({0.0: 1.282, 0.25: 1.270, 0.5: 1.282, 0.75: 1.270}, smooth=True)

    def pose(P, t):
        state = {s: side_of(s, t) for s in "lr"}
        turn = math.cos(2 * math.pi * t)
        P.reset()
        keys.body(P, (0.010 * math.sin(2 * math.pi * t), 0.035, bob(t)), pitch=6, yaw=3 * math.sin(2 * math.pi * t), twist=-6 * math.sin(2 * math.pi * t), flex=3, gaze=5)
        out = {}
        for side in "lr":
            x, (a, rear, swing, tip) = SX[side], state[side]
            bar = Matrix.Translation(rear + Vector((x * wide, 0, 0))) @ Matrix.Rotation(tip, 4, "X")
            sole = bar @ Vector((-x * (wide - step), -(1 - foot_at) * long, lift))
            P.leg(side, sole + Matrix.Rotation(tip, 3, "X") @ Vector((0, 0.062, kit.ANKLE)), Vector((x * 0.08, -1, 0.1)))
            P.foot(side, 3, math.degrees(tip))
            lever = Matrix.Translation(pivot + Vector((x * wide, 0, 0))) @ Matrix.Rotation(swing, 4, "X")
            at, along = lever @ Vector((0, 0, up)), (lever.to_3x3() @ kit.UP).normalized()
            P.hold(side, at, along, Vector((x * 0.55, 0.5, -0.8)), blade=(0, 6 + 25 * swing))
            out.update({levers[side]: lever, bars[side]: bar, spins[side]: Matrix.Translation(crank) @ Matrix.Rotation(a, 4, "X"), grips[side]: kit.bar_matrix(at, along)})
        return out

    return kit.make(ctx, pose, kit.cycle(1.2), ["quads", "glutes"], ["hams", "calves", "back", "shoulders"], P=P, held=[kit.Held(s, shafts[s], grips[s]) for s in "lr"], static=[still], planted=(), camera=SIDE,
                    soft={"Plate": 0.005}, allow=TOUCH, jerk=keys.FLING, flies=True)


def ski(ctx):
    """Both arms pull the handles down past the thighs while the trunk folds and the knees give, then all rises again."""
    P, tube, block = kit.Poser(ctx.rig), equipment.tube, equipment.block
    back = -0.80
    lines = {s: Line(exit_=(SX[s] * 0.115, back + 0.115, 2.085), cable=equipment.cable(f"Cord_{s}", 0.0045, "rope")) for s in "lr"}
    handles = {s: equipment.handle(f"Handle_{s}") for s in "lr"}
    still = equipment.group("Machine", [block("Column", (0.15, 0.10, 2.04), (0, back, 1.05), "steel", 0.02), block("Head", (0.36, 0.20, 0.20), (0, back + 0.01, 2.13), "rubber", 0.04), block("Base", (0.50, 0.42, 0.03), (0, back - 0.02, 0.015), "steel", 0.008),
        block("Console", (0.17, 0.03, 0.13), (0, back + 0.085, 1.45), "rubber", 0.012), *[tube("Pulley", (x * 0.115 - 0.010, back + 0.10, 2.085), (x * 0.115 + 0.010, back + 0.10, 2.085), 0.030, "iron") for x in (1, -1)]])
    way = keys.tracks({
        "hip": {0.0: (0.0, 1.036), 0.10: (0.01, 1.032), 0.42: (0.155, 0.905), 0.50: (0.150, 0.910), 0.90: (0.0, 1.036)}, "pitch": {0.0: 3, 0.10: 6, 0.42: 40, 0.50: 39, 0.90: 3}, "flex": {0.0: -3, 0.12: 2, 0.42: 18, 0.50: 17, 0.90: -3}, "gaze": {0.0: -4, 0.42: 30, 0.50: 29, 0.90: -3},
        "at": {0.0: (0.165, -0.355, 1.970), 0.12: (0.180, -0.430, 1.700), 0.22: (0.200, -0.465, 1.350), 0.32: (0.235, -0.400, 0.990), 0.42: (0.268, -0.165, 0.735), 0.50: (0.268, -0.150, 0.735), 0.62: (0.245, -0.345, 0.960), 0.76: (0.205, -0.440, 1.420), 0.90: (0.170, -0.370, 1.900)},
        "pole": {0.0: (0.4, -0.1, -0.7), 0.22: (0.3, 0.35, -0.7), 0.42: (0.5, 1.0, 0.2), 0.50: (0.5, 1.0, 0.2), 0.76: (0.3, 0.3, -0.7)}, "thumb": {0.0: (-1, 0.1, 0), 0.22: (-1, 0.05, 0), 0.34: (-1, -0.2, 0), 0.42: (-0.87, -0.45, 0), 0.50: (-0.87, -0.45, 0), 0.58: (-0.97, -0.25, 0), 0.68: (-1, 0, 0), 0.80: (-1, 0.1, 0)},
        "blade": {0.0: (25, 2), 0.22: (4, 10), 0.42: (0, 4), 0.50: (0, 4), 0.76: (6, 8)}, "back": {0.0: 0, 0.24: 0, 0.40: 26, 0.52: 26, 0.70: 0}})  # at the bottom the wrist bends clear of the strap

    def pose(P, t):
        v = way(t)
        P.reset()
        keys.body(P, (0, *v["hip"]), pitch=v["pitch"], flex=v["flex"], gaze=v["gaze"])
        out = {}
        for side in "lr":
            m = lambda d: Vector((SX[side] * d[0], d[1], d[2]))
            keys.step(P, side, 0.125, 0.0, 0.0, 0, 8, knee=(0.14, -1, 0))
            at, thumb = m(v["at"]), m(v["thumb"]).normalized()
            f = lines[side].frame(at, thumb)
            P.hold(side, at, thumb, m(v["pole"]), tilt=v["back"], blade=tuple(v["blade"]))
            out.update({handles[side]: f, **lines[side].lay(f, 0.11)})
        return out

    work = lambda t: 1.0 if 0.08 < t < 0.42 else 0.45
    return kit.make(ctx, pose, keys.pulse(1.9, work), ["back", "triceps", "abs"], ["quads", "glutes", "shoulders"], P=P, held=kit.each_held(handles), static=[still], camera=SIDE, allow=[*TOUCH, ("arm", "leg"), ("hand", "leg")], jerk=keys.FLING, flies=True)


def ladder(ctx):
    """Climbing a belt of rungs that rolls down towards the figure: right hand with left foot, then the other two."""
    P, tube, block = kit.Poser(ctx.rig), equipment.tube, equipment.block
    slope, gap, stance = rad(40), 0.22, 0.60  # the slope, between the rungs, and the part of a round a hand or foot rides down
    up, out, start = Vector((0, -math.cos(slope), math.sin(slope))), Vector((0, math.sin(slope), math.cos(slope))), Vector((0, 0.10, 0.83))
    on = lambda a, b, x=0.0: start + a * up + b * out + Vector((x, 0, 0))
    low, high, half = -1.02, 1.00, 0.30
    rungs = equipment.group("Rungs", [tube("Shaft", on(i * gap, 0, -half + 0.03), on(i * gap, 0, half - 0.03), 0.0165, "iron") for i in range(-4, 6)])
    turn = math.degrees(slope)
    end = lambda a, long: block("Cover", (2 * half + 0.09, long, 0.13), on(a, -0.01), "steel", 0.02, turn=-turn)
    still = equipment.group("Ladder", [*[tube("Rail", on(low - 0.12, 0, x * half), on(high + 0.05, 0, x * half), 0.030) for x in (1, -1)], end(low - 0.09, 0.20), end(high + 0.06, 0.18),
        *[m for x in (1, -1) for m in (tube("Post", on(high - 0.06, -0.02, x * half), (x * half, on(high - 0.06, 0).y - 0.10, 0.03), 0.030), tube("Foot", (x * half, on(high, 0).y - 0.30, 0.028), (x * half, on(low, 0).y + 0.28, 0.028), 0.028))],
        tube("Cross", (-half, on(high, 0).y - 0.10, 0.028), (half, on(high, 0).y - 0.10, 0.028), 0.026)])
    travel = 2 * gap
    ride = keys.tracks({"a": {**{round(stance * k / 4, 4): -travel * stance * k / 4 for k in range(5)}, 0.68: -travel * stance - 0.018, 0.80: -travel * stance * 0.42, 0.93: 0.030, 0.97: 0.0156}, "b": {0.0: 0.0, stance: 0.0, 0.70: 0.090, 0.84: 0.105, 0.97: 0.012},
                        "open": {0.0: 0, 0.53: 0, 0.65: 1, 0.86: 1, 0.98: 0}})
    lean = keys.tracks({"a": {0.10: 0.080, 0.35: 0.095, 0.60: 0.080, 0.85: 0.095}, "x": {0.05: 0.014, 0.55: -0.014}, "yaw": {0.05: 4, 0.55: -4}}, smooth=("a", "x", "yaw"))

    def pose(P, t):
        v = lean(t)
        P.reset()
        keys.body(P, on(v["a"], 0.62, v["x"]), pitch=65,  # far enough out for the knees to pass over the rungs
                  yaw=v["yaw"], flex=5, twist=-1.6 * v["yaw"], gaze=22)
        for side in "lr":
            x = SX[side]
            f, h = ride((t + (0.5 if side == "r" else 0.0)) % 1.0), ride((t + (0.0 if side == "r" else 0.5)) % 1.0)
            ball = on(-2 * gap + f["a"], f["b"], x * 0.125) + Vector((0, 0.006, 0.0165 + kit.BALL))
            tip = 14 + 120 * f["b"]
            P.leg(side, P.ankle_on_toes(side, ball, tip, 5), Vector((x * 0.38, -1, 0.35)))
            P.foot(side, 5, tip)
            hands.blend(P, "grip", "loose", h["open"], sides=side)  # round the rung, and open on the way up to the next one
            P.hold(side, on(3 * gap + h["a"], h["b"], x * 0.196), Vector((-x, 0, 0)), Vector((x * 0.85, 0.75, -0.4)), tilt=35, blade=(10 + 30 * h["a"], 8))
        return {rungs: Matrix.Translation(-((t * travel) % gap) * up)}

    return kit.make(ctx, pose, kit.cycle(1.5), ["quads", "glutes"], ["calves", "back", "shoulders", "core"], P=P, static=[still], planted=(), camera=SIDE, soft={"Shaft": 0.014}, allow=TOUCH, jerk=keys.FLING, flies=True)
