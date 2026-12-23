"""Steps and leaps on the legs in turn: step-ups, walking and curtsy lunges, side lunges, jumps that change legs, the pistol."""
import equipment
import hands
import kit
import keys
from kit import SX, Vector, direction, ease, mix

CAMERA = Vector((-3.1, -2.9, 0.65))
TOUCH = [("upperarm", "torso"), ("leg", "torso")]
WORK, HELP = ["quads", "glutes"], ["hams"]


class OnBack:
    """A bar on the back, for any stance."""

    def __init__(self, ctx, P, plate=0.19):
        self.bar, self.half, z = equipment.barbell(plate=plate), 0.335, 1.592
        self.seat = (0, kit.Shape(ctx, P).back(z, 0.2) + equipment.BAR_RADIUS + 0.001, z)
        self.held = kit.bar_held(self.bar, self.half)

    def lay(self, P):
        return {self.bar: kit.on_bar(P, kit.on_body(P, "spine_03", self.seat), self.half, (0.35, 0.55, -1), blade=(4, -10))}


def relaxed(P, swing=0.0, bend=16.0, out=12.0):
    """Both arms hang; `swing` degrees ahead for the left and behind for the right."""
    for side in "lr":
        keys.arm(P, side, out, SX[side] * swing, bend + 0.5 * abs(swing), 6)


def step_up(ctx, bar=False):
    """On to a box with the left foot, up until both stand on it, and down again the same way."""
    P = kit.Poser(ctx.rig)
    high, front = 0.38, -0.40
    box = equipment.box((0.62, 0.42, high), (0, front - 0.03))
    load = OnBack(ctx, P) if bar else None
    if not bar:
        hands.use(P, "loose")
    path = keys.tracks({"y": {0: 0.13, 0.09: 0.135, 0.21: 0.07, 0.32: -0.13, 0.43: -0.37, 0.5: front}, "z": {0: 0.0, 0.10: 0.04, 0.21: 0.33, 0.32: 0.515, 0.43: 0.425, 0.5: high},
                        "tip": {0: 8, 0.10: 44, 0.21: 58, 0.34: 26, 0.45: 4, 0.5: 0}})

    def pose(P, s):
        up = ease(s * 1.02)
        f = path(min(0.5, s / 2))
        y, z = mix(-0.03, front - 0.005, up), mix(0.965, high + kit.HIP - 0.006, up)
        ankles = {"l": Vector((0.105, front, high + kit.ANKLE))}
        P.hips((0.02 * kit.math.sin(kit.math.pi * s), y, z), pitch=mix(17, 1, up))
        z = min(z, high + kit.highest(P, y - front, 0.105))
        P.hips((0.02 * kit.math.sin(kit.math.pi * s), y, z), pitch=mix(17, 1, up))
        P.gaze(mix(12, 2, up))
        P.leg("l", ankles["l"], Vector((0.06, -1, 0)))
        P.foot("l", 4)
        keys.step(P, "r", 0.105, f["y"], f["z"], f["tip"], 4)
        if load:
            return load.lay(P)
        relaxed(P, 16 * (1 - up))
        return {}

    return kit.make(ctx, pose, kit.reps(1.45, 0.25, 0.1), ["quads@l", "glutes@l"], ["hams@l", "calves@r"], P=P, camera=Vector((-3.6, -2.1, 0.75)), static=[box], held=load.held if load else (),
                    planted=("foot_l", "ball_l"), on={"foot_l": high, "ball_l": high}, slack=0.006, allow=TOUCH, jerk=12, soft=dict(kit.ON_BACK) if bar else None)


def side_step(ctx):
    """Beside the box: the near foot is on it, the body goes up and sideways on to it."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    high, on = 0.34, 0.34
    box = equipment.box((0.56, 0.46, high), (on - 0.075, -0.06))
    path = keys.tracks({"x": {0: 0.135, 0.10: 0.135, 0.24: 0.09, 0.36: -0.05, 0.5: -(on - 0.21)}, "z": {0: 0.0, 0.10: 0.02, 0.25: 0.40, 0.36: 0.47, 0.45: 0.375, 0.5: high}, "tip": {0: 4, 0.10: 30, 0.24: 40, 0.40: 12, 0.5: 0}})

    def pose(P, s):
        up, f = ease(s * 1.02), path(min(0.5, s / 2))
        x, z = mix(0.055, on - 0.105, up), mix(0.955, high + kit.HIP - 0.006, up)
        P.hips((x, 0.03 * (1 - up), z), pitch=mix(17, 1, up), roll=mix(-3, 0, up))
        P.gaze(mix(10, 2, up))
        P.leg("l", Vector((on, 0, high + kit.ANKLE)), Vector((0.12, -1, 0)))
        P.foot("l", 6)
        keys.step(P, "r", f["x"], 0.0, f["z"], f["tip"], 6)
        for side in "lr":
            keys.arm(P, side, 12 + 9 * kit.math.sin(kit.math.pi * up), mix(34, 0, up), mix(62, 16, up), 10, lean=8 * (1 - up))
        return {}

    return kit.make(ctx, pose, kit.reps(1.35, 0.25, 0.1), ["quads@l", "glutes@l"], ["glute_side@l", "hams@l"], P=P, camera=Vector((-2.6, -3.3, 0.65)), static=[box], planted=("foot_l", "ball_l"),
                    on={"foot_l": high, "ball_l": high}, slack=0.006, allow=TOUCH, jerk=12)


def switch(ctx, seconds, low, high, air, arms):
    """Jumps from one lunge to the other: the legs change places in the air."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    sole = keys.soles(ctx, P, 0.115)
    # half a round: down in the lunge, up and off the floor, down in the other
    z = {0.0: low, 0.20: high, 0.25: high + air, 0.30: high, 0.5: low, 0.70: high, 0.75: high + air, 0.80: high}
    run = keys.tracks({"z": z, "y": {0.0: -0.42, 0.17: -0.42, 0.25: -0.02, 0.33: 0.40, 0.5: 0.40, 0.67: 0.40, 0.75: -0.02, 0.83: -0.42},
                       "lift": {0.0: 0.0, 0.17: 0.0, 0.25: air + 0.075, 0.33: 0.0, 0.5: 0.0, 0.67: 0.0, 0.75: air + 0.13, 0.83: 0.0},
                       "tip": {0.0: 0.0, 0.10: 0.0, 0.18: 30.0, 0.27: 46.0, 0.34: 42.0, 0.5: 60.0, 0.66: 44.0, 0.75: 34.0, 0.83: 4.0, 0.88: 0.0}}, smooth=("z",))

    def pose(P, t):
        go = kit.math.cos(2 * kit.math.pi * t)  # +1 with the left leg in front
        a = {s: run(t if s == "l" else (t + 0.5) % 1) for s in "lr"}
        keys.body(P, (0, -0.02, a["l"]["z"]), pitch=7, yaw=-3 * go, twist=5 * go, gaze=5)
        for side in "lr":
            f = a[side]
            keys.step(P, side, 0.115, f["y"], f["lift"] + sole(f["tip"]), f["tip"], 2, knee=(0.03, -1, -0.15))
            ahead = -SX[side] * go * arms
            keys.arm(P, side, 13, ahead + 4, 84 + 0.15 * ahead, 14 * ease((ahead + 20) / 40))
        return {}

    return kit.make(ctx, pose, kit.cycle(seconds), WORK, ["hams", "calves"], P=P, camera=CAMERA, planted=(), allow=TOUCH, jerk=keys.FLING, flies=True)


def walking(ctx):
    """Lunge after lunge: the camera goes along, so the floor slides back under the feet."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    sole = keys.soles(ctx, P, 0.11)
    # the left foot by the share of a round (a lunge on each leg), measured from the hips
    run = keys.tracks({"y": {0.0: -0.42, 0.07: -0.415, 0.25: -0.02, 0.43: 0.385, 0.5: 0.40, 0.57: 0.405, 0.66: 0.30, 0.77: -0.06, 0.88: -0.40, 0.94: -0.43},
                       "lift": {0.0: 0.0, 0.5: 0.0, 0.58: 0.0, 0.68: 0.13, 0.78: 0.12, 0.88: 0.055, 0.94: 0.0}, "tip": {0.0: 0, 0.26: 0, 0.42: 40, 0.5: 60, 0.58: 58, 0.68: 60, 0.78: 18, 0.88: -14, 0.94: -4, 0.98: 0},
                       "z": {0.0: 0.593, 0.06: 0.615, 0.22: 0.965, 0.28: 0.965, 0.42: 0.745, 0.5: 0.593, 0.56: 0.615, 0.72: 0.965, 0.78: 0.965, 0.92: 0.745}}, smooth=("z",))

    def pose(P, t):
        go = kit.math.cos(2 * kit.math.pi * t)
        a = {s: run(t if s == "l" else (t + 0.5) % 1) for s in "lr"}
        sway = 0.03 * kit.math.sin(2 * kit.math.pi * t)  # over the leg that carries
        keys.body(P, (sway, 0, a["l"]["z"]), pitch=6, yaw=-3 * go, twist=5 * go, gaze=4)
        for side in "lr":
            f = a[side]
            keys.step(P, side, 0.11, f["y"], f["lift"] + sole(f["tip"]), f["tip"], 3, knee=(0.03, -1, -0.1))
            keys.arm(P, side, 12, -SX[side] * go * 16, 24, 6)
        return {}

    return kit.make(ctx, pose, kit.cycle(3.2), WORK, HELP, P=P, camera=CAMERA, planted=(), allow=TOUCH, jerk=keys.FLING, flies=True)


def curtsy(ctx):
    """The right foot goes back behind the other, the hips sink straight down over the left one."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    path = keys.tracks({"x": {0: 0.12, 0.14: 0.03, 0.28: -0.275, 0.5: -0.300}, "y": {0: 0.0, 0.14: 0.23, 0.28: 0.550, 0.5: 0.560}, "z": {0: 0.0, 0.05: 0.012, 0.15: 0.075, 0.27: 0.0, 0.5: 0.0}, "tip": {0: 0, 0.06: 22, 0.16: 42, 0.28: 42, 0.5: 58}})

    def pose(P, s):
        f, sink = path(s / 2), ease((s - 0.22) / 0.78)
        P.hips((mix(0, 0.055, ease(s * 2)), mix(0, 0.17, ease(s * 1.2)), mix(kit.HIP - 0.012, 0.62, sink)), pitch=mix(0, 17, ease(s * 1.3)), yaw=mix(0, -8, sink))
        P.spine(0, twist=mix(0, 7, sink))
        P.gaze(8 * sink)
        P.leg("l", Vector((0.12, 0, kit.ANKLE)), Vector((0.10, -1, 0)))
        P.foot("l", 7)
        keys.step(P, "r", f["x"], f["y"], f["z"], f["tip"], -12, knee=(0.10, -1, -0.3))
        for side in "lr":
            keys.arm(P, side, 15, mix(0, 46, sink), mix(16, 86, sink), mix(6, 34, sink), lean=12 * sink)
        return {}

    return kit.make(ctx, pose, kit.reps(1.5, 0.12, 0.1), ["glutes@l", "quads@l"], ["glute_side@l", "hams@l"], P=P, camera=CAMERA, planted=("foot_l", "ball_l"), slack=0.006, allow=[*TOUCH, ("leg", "leg"), ("hand", "hand"), ("arm", "arm")], jerk=12)


def side_lunge(ctx):
    """A long step to the side and down over that leg, the other one straight."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    path = keys.tracks({"x": {0: 0.12, 0.12: 0.40, 0.25: 0.80, 0.5: 0.82}, "z": {0: 0.0, 0.05: 0.01, 0.13: 0.075, 0.25: 0.0, 0.5: 0.0}, "tip": {0: 0, 0.07: 14, 0.16: 8, 0.25: 0, 0.5: 0}})

    def pose(P, s):
        f, go, sink, lift = path(s / 2), ease(s * 1.15), ease((s - 0.18) / 0.82), ease(s * 1.7)  # the hands are up before the thigh is

        def place(back):
            P.hips((mix(0, -0.50, go), mix(0, 0.10, sink) + back, mix(kit.HIP - 0.012, 0.565, sink)), pitch=mix(0, 40, sink), roll=mix(0, -3, sink))
            P.gaze(16 * sink)
            P.leg("l", Vector((0.12, 0, kit.ANKLE)), Vector((0.12, -1, 0.1)))
            P.foot("l", 4)
            keys.step(P, "r", f["x"], 0.0, f["z"], f["tip"], mix(4, 16, sink), knee=(0.20, -1, 0))
            for side in "lr":
                keys.arm(P, side, 13, mix(0, 58, lift), mix(16, 88, lift), mix(6, 38, lift), lean=26 * sink)
            return {}, ()
        place(0.0)
        return {}

    return kit.make(ctx, pose, kit.reps(1.5, 0.12, 0.1), ["quads@r", "glutes@r"], ["adductors", "hams@r"], P=P, camera=Vector((-2.4, -3.4, 0.6)), planted=("foot_l", "ball_l"), slack=0.008, allow=[*TOUCH, ("hand", "hand"), ("arm", "arm")], jerk=12)


def cossack(ctx):
    """The feet stay wide: deep down over one leg, the other straight with its toes up, then over to the other side."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    wide = 0.52

    def pose(P, s):
        go = mix(1, -1, s)  # +1 over the left leg
        deep = abs(go) ** 1.5
        over = 0.33 * go
        P.hips((over, mix(0.02, 0.13, deep), mix(0.80, 0.50, deep)), pitch=mix(16, 38, deep), roll=2.5 * go, yaw=5 * go)
        P.gaze(mix(6, 16, deep))
        for side in "lr":
            x = SX[side]
            up = max(0.0, -x * go) ** 1.5  # how much this leg is the straight one
            ankle = Vector((x * wide, 0.0, kit.ANKLE + 0.012 * up))
            P.leg(side, ankle, Vector((x * mix(0.55, 0.05, up), -1, mix(0.0, 0.9, up))))
            P.foot(side, mix(28, 8, up), -34 * up)
            keys.arm(P, side, 13, 62, 92, 40, lean=22)
        return {}

    return kit.make(ctx, pose, kit.reps(1.7, 0.1, 0.1), ["adductors", "glutes"], ["quads", "hams"], P=P, camera=Vector((-1.9, -3.7, 0.6)), planted=(), allow=[*TOUCH, ("hand", "hand"), ("arm", "arm")], jerk=12)


def pistol(ctx):
    """Down on the left leg with the other straight ahead, both hands on uprights for balance."""
    P = kit.Poser(ctx.rig)
    y, z = -0.42, 1.08  # in reach both standing and sitting on the heel
    shafts = {s: equipment.tube("Shaft", (SX[s] * 0.25, y, 0.03), (SX[s] * 0.25, y, 1.75), equipment.BAR_RADIUS, "steel") for s in "lr"}
    frame = equipment.group("Rack", [*shafts.values(), *[equipment.tube("Foot", (x, y - 0.30, 0.024), (x, y + 0.16, 0.024), 0.024) for x in (-0.25, 0.25)], equipment.tube("Cross", (-0.25, y, 1.74), (0.25, y, 1.74), 0.022)])
    roots = {}
    for side in "lr":
        at = Vector((SX[side] * 0.25, y, z))
        roots[side] = equipment.group(f"Grip_{side}", [])
        roots[side].matrix_world = kit.bar_matrix(at, kit.UP)

    def pose(P, s):
        P.hips((mix(0.055, 0.045, s), mix(0.0, 0.30, ease(s) * 0.5 + s * 0.5), mix(kit.HIP - 0.010, 0.375, s)), pitch=mix(2, 34, s))
        P.gaze(mix(2, 6, s))
        P.leg("l", Vector((0.085, 0, kit.ANKLE)), Vector((0.10, -1, 0)))
        P.foot("l", 5)
        a, up = P.head("thigh_r"), kit.rad(mix(20, 86, s))
        P.leg("r", a + 0.955 * Vector((-0.03, -kit.math.sin(up), -kit.math.cos(up))), Vector((-0.05, -0.4, 1)))
        P.foot("r", 4, mix(-14, -66, s))
        for side in "lr":
            P.hold(side, Vector((SX[side] * 0.25, y, z)), kit.UP, Vector((SX[side] * 0.6, 0.5, -0.9)))
        return {}

    return kit.make(ctx, pose, kit.reps(1.6), ["quads@l", "glutes@l"], ["hams@l"], P=P, held=[kit.Held(s, shafts[s], roots[s]) for s in "lr"], static=[frame], planted=("foot_l", "ball_l"), slack=0.006,
                    camera=Vector((-3.4, -2.2, 0.65)), allow=TOUCH)


def in_rails(ctx):
    """A split squat under the bar of a machine that runs straight up and down."""
    from machines import Smith
    from motions.lunge import split
    P = kit.Poser(ctx.rig)
    load = OnBack(ctx, P)
    rails = Smith(0.10)
    load.bar.matrix_world = kit.Matrix.Translation((0, 0, -9))  # only its place on the back is used
    bottom = split(P, 1.0)

    def pose(P, s):
        y = None
        for _ in range(3):
            split(P, s, bottom=bottom, hip_y=y)
            at = kit.on_body(P, "spine_03", load.seat)
            y = P.hip_middle().y + rails.y - at.y
        split(P, s, bottom=bottom, hip_y=y)
        at = kit.on_body(P, "spine_03", load.seat)
        at.y = rails.y
        return {rails.bar: kit.on_bar(P, at, load.half, (0.35, 0.55, -1), blade=(4, -10))}

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, camera=CAMERA, held=kit.bar_held(rails.bar, load.half), static=[rails.frame], planted=("foot_l", "ball_l", "ball_r"),
                    allow=TOUCH, soft=kit.ON_BACK, slack=0.006)


ALL = {"lunge.stepup.none": step_up, "lunge.stepup.barbell": lambda c: step_up(c, bar=True), "lunge.lateralstep.none": side_step, "lunge.walking.none": walking, "lunge.curtsy.none": curtsy,
       "lunge.jump.none": lambda c: switch(c, 2.0, 0.60, 0.93, 0.15, 34), "lunge.splitjack.none": lambda c: switch(c, 1.35, 0.80, 0.93, 0.06, 40), "lunge.base.barbell-machine": in_rails,
       "sidelunge.base.none": side_lunge, "sidelunge.cossack.none": cossack, "pistol.base.none": pistol}


def build(entry, ctx):
    if entry["key"] not in ALL:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return ALL[entry["key"]](ctx)
