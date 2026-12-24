"""Endurance work on foot and in machines: all of it goes round, seen as it passes by."""
import math
from dataclasses import replace

import equipment
import gait
import hands
import keys
import kit
from equipment import block, group, tube
from keys import soles
from kit import SX, Matrix, Quaternion, Vector

LEGS, HELP = ["quads", "calves", "glutes"], ["hams", "abs"]


def treadmill(top=0.17, slope=0.0):
    """The deck lies under the runner, the console stands ahead of the hands."""
    deck = [block("Deck", (0.74, 1.72, 0.10), (0, 0.02, top - 0.066), "steel", 0.02),
            block("Belt", (0.52, 1.66, 0.016), (0, 0.02, top - 0.008), "rubber", 0.006),
            tube("Roll", (-0.27, 0.86, top - 0.045), (0.27, 0.86, top - 0.045), 0.036, "rubber")]
    turn = keys.tilt(slope, (0, 0, top))
    for m in deck:
        m.matrix_world = turn @ m.matrix_world
    base = (turn @ Vector((0, -0.88, top))).z
    front = [block("Motor", (0.74, 0.30, base + 0.02), (0, -0.93, (base + 0.02) / 2 + 0.004), "steel", 0.04)]
    for x in (-0.36, 0.36):
        front += [tube("Post", (x, -0.94, 0.06), (x, -0.84, base + 1.02), 0.026), tube("Rail", (x, -0.84, base + 0.90), (x, -0.46, base + 0.86), 0.02, "pad")]
    front += [block("Console", (0.76, 0.05, 0.24), (0, -0.86, base + 1.09), "steel", 0.02, turn=-24)]
    return group("Treadmill", deck + front)


def uphill(ctx):
    slope, up = 11, 0.24
    rise = lambda y: up - y * math.tan(kit.rad(slope))
    ground = group("Hill", [equipment.solid("Slope", [(1.14, 0.0), (1.14, rise(1.14)), (-1.05, rise(-1.05)), (-1.05, 0.0)], 0.46)])
    style = replace(gait.SPRINT, front=-0.30, back=0.46, hip=0.975, lean=17, seconds=0.73)
    return gait.run(ctx, style, ["glutes", "quads", "hams", "calves"], ["abs"], slope=slope, ground=up, static=[ground], soft={"Slope": 0.005})


WRIST = 22  # degrees the wrist bends towards the thumb


def poles(ctx):
    """Nordic walking: each pole is planted with the other side's foot and pushes back past the hip."""
    P = kit.Poser(ctx.rig)
    style = replace(gait.WALK, ahead=2, reach=30, elbow=38, give=14, lean=8)
    stride = gait.Stride(ctx, P, style)
    long = 1.27
    pole = {s: group(f"Pole_{s}", [equipment.cylinder("Shaft", equipment.BAR_RADIUS, 0.15, 0.02, "rubber"), equipment.cylinder("ShaftLow", 0.0065, long, 0.02 - long / 2, "iron"),
                                   equipment.cylinder("Tip", 0.016, 0.03, 0.035 - long, "rubber")]) for s in "lr"}
    lift = keys.track({0.0: 0.0, 0.5: 0.0, 0.70: 0.07, 0.9: 0.06})  # the tip's height: planted, pushed off, carried ahead

    def pose(P, t):
        stride.pose(t)
        out = {}
        for side in "lr":
            u = (t + 0.5) % 1.0 if side == "l" else t  # planted as the other foot lands
            ahead, bend = stride.swing(side, t)
            keys.arm(P, side, 9, ahead, bend, 4)
            hand = P.head(f"hand_{side}") + 0.09 * (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            rise = min(1.0, (hand.z - 0.024 - lift(u)) / (long - 0.03))  # the slant that puts the tip on the ground
            axis = Vector((0, -math.sqrt(1 - rise * rise), rise))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            slip = max(0.0, math.asin(-fore.dot(axis)) - kit.rad(WRIST))  # behind the hip the pole slants more than a wrist bends: it swings in the opened hand
            hands.blend(P, "grip", "loose", min(1.0, slip / kit.rad(20)), sides=side)
            P.hold(side, hand, Quaternion(fore.cross(axis), -slip) @ axis, Vector((SX[side] * 0.5, 1, -0.3)))
            out[pole[side]] = kit.bar_matrix(hand, axis)
        return out

    held = [kit.Held(s, equipment.parts(pole[s])[0], pole[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.cycle(style.seconds), ["glutes", "calves", "triceps"], ["quads", "hams", "back"], P=P, held=held, planted=(),
                    camera=gait.CAMERA, allow=gait.TOUCH, jerk=keys.FLING)


RUN, RISE = 0.27, 0.18  # one step of a staircase


class Flight:
    """A staircase that comes down one step for each step up: it slides out of the top and sinks away at the foot."""

    def __init__(self, front, back, half=0.42, lowest=0.0, mat="wall"):
        self.front, self.back, self.low, self.half = front, back, lowest, half
        self.steps = []
        for i in range(math.ceil((back - front) / RUN) + 1):
            self.steps.append(block(f"Step{i}", (1, 1, 1), (0, 0, 0), mat, 0))
            equipment.bpy.ops.object.shade_flat()

    def place(self, t):
        """The steps at the time t; a step's middle passes y = 0 at the height RISE * 2 when t is 0 or a half."""
        out, u = {}, (2 * t) % 1.0
        first = math.floor(self.front / RUN)
        for i, ob in enumerate(self.steps):
            k = first + i
            y0, y1 = max(self.front, (k - 0.5 + u) * RUN), min(self.back, (k + 0.5 + u) * RUN)
            top = max(0.001, self.low + (2 - k - u) * RISE)
            deep = max(0.0005, y1 - y0)
            out[ob] = Matrix.Translation((0, (y0 + y1) / 2 if y1 > y0 else self.front, top / 2)) @ Matrix.Diagonal((2 * self.half, deep, top, 1))
        return out


def climb(ctx, machine=False):
    """Up the stairs without getting anywhere: each foot takes every other step and pushes until the other one stands."""
    P = kit.Poser(ctx.rig)
    flight = Flight(-0.66, 0.74, half=0.30 if machine else 0.36, lowest=0.10 if machine else 0.0, mat="rubber" if machine else "wall")
    base = flight.low
    duty = 0.60
    level = lambda y: base + 2 * RISE - y / RUN * RISE  # the line through the middles of the steps
    y = keys.track({**{u * duty: -RUN + 0.088 + 2 * RUN * u * duty for u in (0, 0.33, 0.66, 1)}, 0.74: 0.12, 0.88: -0.17}, True)
    over = keys.track({0.0: 0.0, duty: 0.0, 0.66: 0.07, 0.74: 0.17, 0.86: 0.21, 0.95: 0.07})
    tip = keys.track({0.0: 0.0, 0.40: 0.0, duty: 34, 0.74: 40, 0.9: 4})
    seconds = 1.3
    static = []
    if machine:
        side = [equipment.solid("Panel", [(0.80, 0.02), (0.80, 0.07), (0.60, 0.07), (-0.66, level(-0.66) - 0.05), (-0.90, level(-0.66) - 0.05), (-0.90, 0.02)], 0.022, "steel") for _ in (0, 1)]
        for m, x in zip(side, (-0.345, 0.345)):
            m.matrix_world = Matrix.Translation((x, 0, 0))
        rails = []
        for x in (-0.345, 0.345):
            rails += [tube("Post", (x, 0.60, 0.05), (x, 0.52, 1.20), 0.02), tube("Shaft", (x, 0.52, 1.20), (x, -0.62, 1.52), 0.02, "pad"), tube("Post", (x, -0.80, 0.8), (x, -0.62, 1.52), 0.024)]
        static = [group("Machine", [*side, *rails, block("Front", (0.69, 0.03, level(-0.66) - 0.08), (0, -0.885, level(-0.66) / 2 - 0.03), "steel", 0.006), tube("Bar", (-0.345, -0.70, 1.62), (0.345, -0.70, 1.62), 0.022), block("Console", (0.40, 0.05, 0.24), (0, -0.70, 1.74), "steel", 0.02, turn=-20),
                                    tube("Post", (-0.345, -0.62, 1.52), (-0.345, -0.70, 1.62), 0.022), tube("Post", (0.345, -0.62, 1.52), (0.345, -0.70, 1.62), 0.022)])]

    def pose(P, t):
        sway = math.cos(2 * math.pi * (t - 0.27))
        z = base + 2 * RISE + 0.945 + 0.016 * math.cos(4 * math.pi * (t - 0.42))
        keys.body(P, (0.018 * sway, 0.02, z), pitch=11, roll=-2 * sway, yaw=-4 * math.cos(2 * math.pi * t), side=-1.5 * sway, twist=6 * math.cos(2 * math.pi * t), gaze=8)
        for side in "lr":
            u = t if side == "l" else (t + 0.5) % 1.0
            stood = -RUN + 2 * RUN * u if u < duty else y(u)
            ground = level(stood) if u < duty else kit.mix(level(-RUN + 2 * RUN * duty), level(-RUN) , kit.ease((u - duty) / (1 - duty)))
            keys.step(P, side, 0.095, y(u), max(0.0, over(u)), tip(u), ground=ground, toes=5)
            if not machine:
                go = -math.cos(2 * math.pi * (t + 0.05)) * SX[side]
                keys.arm(P, side, 17, 24 * go - 4, 78 + 10 * go, 6)
        out = flight.place(t)
        if machine:
            for side in "lr":
                a = Vector((SX[side] * 0.345, -0.30, 1.52 - (0.62 - 0.30) * 0.32 / 1.14))
                P.hold(side, a, Vector((0, -1.14, 0.32)).normalized(), Vector((SX[side] * 0.6, 0.8, -0.6)))
        return out

    return kit.make(ctx, pose, kit.cycle(seconds), ["glutes", "quads", "calves"], ["hams"], P=P, camera=Vector((-3.5, -1.7, 1.0)), static=static, planted=(), allow=gait.TOUCH,
                    jerk=keys.FLING, soft={"Step": 0.008})


def skater(ctx):
    """A leap from side to side: soft down on one leg, the other sweeps in behind it and the arms swing across."""
    P = kit.Poser(ctx.rig)
    sole = soles(ctx, P)
    mid = keys.tracks({  # the same on both sides: half a round is one leap
        "z": {0: 0.815, 0.34: 0.95, 0.5: 1.06, 0.66: 0.95}, "pitch": {0: 40, 0.4: 24, 0.6: 24}, "flex": {0: 12, 0.5: 4}}, smooth=("z",))
    over = keys.tracks({  # + is to its left, where it stands at 0
        "x": {0: 0.33, 0.17: 0.17, 0.33: -0.17, 0.5: -0.33, 0.67: -0.17, 0.83: 0.17},
        "roll": {0: -7, 0.5: 7}, "yaw": {0: 9, 0.5: -9}, "twist": {0: 16, 0.5: -16}}, smooth=("x",))
    foot = keys.tracks({  # the left foot: it stands at 0, then trails behind the other
        "x": {-0.17: 0.45, 0.17: 0.45, 0.27: 0.36, 0.5: -0.34, 0.60: -0.26, 0.74: 0.24},
        "y": {-0.17: 0.0, 0.17: 0.0, 0.30: 0.24, 0.5: 0.50, 0.62: 0.42, 0.76: 0.12},
        "up": {-0.17: 0.0, 0.17: 0.0, 0.27: 0.15, 0.40: 0.21, 0.5: 0.17, 0.62: 0.20, 0.76: 0.13},
        "tip": {-0.17: 20, -0.10: 0, 0.06: 0, 0.17: 50, 0.27: 64, 0.5: 58, 0.72: 36}})
    arm = keys.tracks({  # the left arm goes back as the left foot stands, and across as it trails
        "out": {0: 34, 0.5: 8}, "ahead": {0: -40, 0.5: 58}, "bend": {0: 46, 0.5: 58}, "across": {0: 0, 0.5: 34}})

    def pose(P, t):
        m, o = mid(2 * t % 1.0), over(t)
        P.reset()
        keys.body(P, (o["x"], 0.10, m["z"]), pitch=m["pitch"], roll=o["roll"], yaw=o["yaw"], flex=m["flex"], twist=o["twist"], gaze=14)
        for side in "lr":
            u = t if side == "l" else (t + 0.5) % 1.0
            f, a = foot(u), arm(u)
            keys.step(P, side, f["x"], f["y"], f["up"] + sole(f["tip"]), f["tip"], 8, (0.12, -1, 0))
            keys.arm(P, side, a["out"], a["ahead"], a["bend"], a["across"], lean=0.8 * m["pitch"])
        return {}

    return kit.make(ctx, pose, keys.pulse(1.9, lambda t: 0.75 + 0.25 * math.cos(4 * math.pi * t)), ["quads", "glutes", "calves"], ["glute_side", "abs"],
                    P=P, camera=gait.CAMERA, planted=(), jerk=keys.FLING, flies=True, allow=gait.TOUCH)


def build(entry, ctx):
    key = entry["key"]
    if key in ("cardio.elliptical.none", "cardio.skierg.none-machine", "cardio.jacob.none"):
        import motions.cardiomachines as machines
        return (machines.crosstrainer if "elliptical" in key else machines.ski if "ski" in key else machines.ladder)(ctx)
    if key == "cardio.swim.none":
        from motions.swim import crawl
        return crawl(ctx)
    if key == "cardio.base.none":
        return gait.run(ctx, gait.JOG, LEGS, HELP)
    if key == "cardio.sprint.none":
        return gait.run(ctx, gait.SPRINT, ["quads", "glutes", "hams", "calves"], ["abs"])
    if key == "cardio.highknees.none":
        return gait.run(ctx, gait.KNEES, ["quads", "calves", "abs"], ["glutes"])
    if key == "cardio.treadmill.none":
        return gait.run(ctx, gait.JOG, LEGS, HELP, ground=0.17, static=[treadmill()])
    if key == "cardio.inclinewalk.none":
        return gait.run(ctx, gait.WALK, ["glutes", "calves", "hams"], ["quads", "abs"], slope=7, ground=0.22, static=[treadmill(0.22, 7)], soft={"Belt": 0.004})
    if key == "cardio.hill.none":
        return uphill(ctx)
    if key == "cardio.nordicwalk.none":
        return poles(ctx)
    if key == "cardio.skater.none":
        return skater(ctx)
    if key in ("cardio.stairs.none", "cardio.stairmaster.none"):
        return climb(ctx, machine="master" in key)
    raise NotImplementedError(f"{key}: not made yet")
