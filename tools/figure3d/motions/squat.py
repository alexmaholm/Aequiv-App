"""Squats: hips back and down between the feet, the knees over the toes, the mass over the middle of the feet."""
import math

import equipment
import hands
import kit
from kit import FORWARD, LEFT, SX, UP, Vector, direction, mix, mixv

TOP, BOTTOM = kit.HIP, 0.40  # hip joints over the floor; the thighs are level at the bottom
WORK = ["quads", "glutes"]
HELP = ["hams"]


def down(P, s, back, lean, width=0.185, toes=22, bottom=BOTTOM):
    kit.lower(P, mix(TOP, bottom, s), back, lean * s, width, toes, gaze=12 * s)


def bodyweight(ctx):
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")

    def pose(P, s):
        def place(back):
            down(P, s, back, 38)
            for side in "lr":
                a = mix(6, 84, 1 - (1 - s) ** 2)  # the hands lead: clear of the thighs on the way down
                up = direction(mix(9, 0, s), a, side)
                P.blade(side, kit.follow_blade(a), mix(0, 8, s))
                elbow = P.head(f"upperarm_{side}") + P.length[f"upperarm_{side}"] * up
                fore = direction(mix(6, -4, s), a + 6, side)
                P.limb("arm", side, elbow + P.length[f"lowerarm_{side}"] * fore, kit.DOWN + 0.3 * kit.BACK)
                P.hand(side, fore, mixv(-SX[side] * LEFT, (-SX[side], 0, -0.25), s))
            return {}, ()
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, allow=[("upperarm", "torso"), ("leg", "torso")])


def on_back(ctx, plate=0.225, width=0.185, toes=22, lean=42, bottom=BOTTOM, box=False, pause=0.0):
    """`box`: sit back on to a box and up again. `pause`: seconds held at the bottom."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=plate)
    z, half = 1.592, 0.335
    seat = (0, shape.back(z, 0.2) + equipment.BAR_RADIUS + 0.001, z)

    def pose(P, s):
        def place(back):
            down(P, s, back, lean, width, toes, bottom)
            at = kit.on_body(P, "spine_03", seat)
            m = kit.on_bar(P, at, half, (0.35, 0.55, -1), blade=(4, -10))
            return {bar: m}, [(60, at)]
        return kit.balanced(P, place)

    still = []
    if box:
        P.reset()
        pose(P, 1)
        skin, y = kit.Skin(ctx, P), P.hip_middle().y
        top = min(p.z for p in skin.points("pelvis", "thigh") if p.y > y - 0.02)
        still = [equipment.box((0.50, 0.42, top + 0.004), (0, y + 0.13))]
    return kit.make(ctx, pose, kit.reps(1.3, 0.35 if box else pause), WORK, HELP, P=P, held=kit.bar_held(bar, half), static=still,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(60, d[bar].translation)], soft={**kit.ON_BACK, "BoxBody": 0.012})


def in_rails(ctx):
    """The bar on the back runs straight up and down in the machine; the feet stand a little ahead of it."""
    from machines import Smith
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    rails = Smith(0.075)
    z, half = 1.592, 0.335
    seat = (0, shape.back(z, 0.2) + equipment.BAR_RADIUS + 0.001, z)

    def pose(P, s):
        back = 0.0
        for _ in range(5):
            P.reset()
            down(P, s, back, 27, bottom=0.42)
            back += rails.y - kit.on_body(P, "spine_03", seat).y
        P.reset()
        down(P, s, back, 27, bottom=0.42)
        at = kit.on_body(P, "spine_03", seat)
        at.y = rails.y
        return {rails.bar: kit.on_bar(P, at, half, (0.35, 0.55, -1), blade=(4, -10))}

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, held=kit.bar_held(rails.bar, half), static=[rails.frame],
                    allow=[("upperarm", "torso"), ("leg", "torso")], soft=kit.ON_BACK)


def front_rack(ctx):
    """The bar on the front of the shoulders, the elbows ahead of it."""
    P = kit.Poser(ctx.rig)
    hands.hook(P)
    bar = equipment.barbell()

    def pose(P, s):
        def place(back):
            down(P, s, back, 21, width=0.19, toes=24, bottom=0.40)
            m = kit.front_rack(P)
            return {bar: m}, [(50, m.translation)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, held=kit.bar_held(bar, kit.RACK["half"]), allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "arm"), ("hand", "torso"), ("arm", "torso")],
                    load=lambda d: [(50, d[bar].translation)], soft={"Shaft": 0.012})


def zercher(ctx):
    """The bar in the crooks of the elbows, the fists up under the chin."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "grip")
    bar = equipment.barbell(plate=0.21, half=0.50)

    def pose(P, s):
        def place(back):
            down(P, s, back, 24, width=0.225, toes=30, bottom=0.43)
            lean = 24 * s
            for side in "lr":
                u, f = direction(4, 47 - lean, side), direction(-16, 160 - lean, side)
                P.blade(side, 2, 10)
                a = P.head(f"upperarm_{side}")
                elbow = a + P.length[f"upperarm_{side}"] * u
                wrist = elbow + P.length[f"lowerarm_{side}"] * f
                P.limb("arm", side, wrist, (elbow - a) - (elbow - a).project(wrist - a))
                P.hand(side, f, Vector((-SX[side], 0.25, 0)))
            e, u = P.head("lowerarm_l"), (P.head("upperarm_l") - P.head("lowerarm_l")).normalized()
            inside = (u + (P.head("hand_l") - e).normalized()).normalized()
            at = Vector((0, *(e + 0.060 * inside)[1:]))
            return {bar: kit.bar_matrix(at)}, [(50, at)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, load=lambda d: [(50, d[bar].translation)], soft={"Shaft": 0.018},
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("upperarm", "arm"), ("hand", "hand"), ("arm", "leg"), ("upperarm", "leg")])


def sissy(ctx):
    """The knees go forward and the body leans back in one line from knees to head; a hand on a post."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="r")
    kit.stand(P, 0.135, 8)
    ball = {s: P.head(f"ball_{s}").copy() for s in "lr"}
    grip = Vector((0.42, -0.20, 1.10))
    post = equipment.tube("Shaft", (grip.x, grip.y, 0.02), (grip.x, grip.y, 1.55), equipment.BAR_RADIUS, "steel")
    frame = equipment.group("Post", [post, equipment.tube("Base", (grip.x, grip.y, 0), (grip.x, grip.y, 0.018), 0.13, "iron")])
    at = equipment.group("Grip", [], at=grip)
    at.matrix_world = kit.bar_matrix(grip, UP)

    def pose(P, s):
        tip, knee, lean = mix(8, 54, s), kit.rad(mix(7, 63, s)), kit.rad(mix(1, 34, s))
        rolled = Vector((0, 0, 0.0002 * (tip - 8)))  # over on to the toes the ball of the foot comes up a little
        ankle = P.ankle_on_toes("l", ball["l"] + rolled, tip, 8)
        k = ankle + P.length["calf_l"] * Vector((0, -kit.math.sin(knee), kit.math.cos(knee)))
        hip = k + P.length["thigh_l"] * Vector((0, kit.math.sin(lean), kit.math.cos(lean)))
        P.hips((0, hip.y, hip.z), pitch=-kit.math.degrees(lean))
        P.spine(4 * s, neck=16 * s)
        for side in "lr":
            P.on_toes(side, ball[side] + rolled, tip, 8)
        P.hold("l", grip, UP, Vector((0.6, 0.6, -0.8)))
        fore = direction(10, 34 * s + 8, "r")
        P.limb("arm", "r", P.head("upperarm_r") + 0.266 * direction(15, 14 * s, "r") + 0.256 * fore, kit.BACK)
        P.hand("r", fore, LEFT)
        return {}

    return kit.make(ctx, pose, kit.reps(1.35), ["quads"], ["shins"], P=P, held=[kit.Held("l", post, at)], static=[frame], planted=("ball_l", "ball_r"), slack=0.012,
                    camera=Vector((-3.4, -2.3, 0.6)), allow=[("upperarm", "torso"), ("leg", "torso")])


def on_carriage(ctx, pendulum=False):
    """Hack squat: the back against a pad that slides down slanting rails. `pendulum`: the pad swings on long arms instead."""
    from machines import grips as fixed
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    tube, block = equipment.tube, equipment.block
    lean = 28.0 if pendulum else 32.0
    plate = 14.0 if pendulum else 24.0
    ankle = Vector((0.145, -0.42, 0.26))
    ahead = kit.rad(25 if pendulum else 40)  # the feet stand ahead of the hips: the knees stay over the toes and the ankles within what they bend
    top = Vector((0, ankle.y, ankle.z)) + 0.955 * Vector((0, kit.math.sin(ahead), kit.math.cos(ahead)))
    along = Vector((0, kit.math.sin(kit.rad(lean)), kit.math.cos(kit.rad(lean))))
    travel, reach = 0.45, 1.10
    pivot = Vector((0, top.y + reach * 0.97, top.z - travel / 2))
    swing = 2 * kit.math.degrees(kit.math.asin(travel / 2 / reach))

    def carried(s):
        """How the pad has moved from its top place."""
        if not pendulum:
            return kit.Matrix.Translation(-travel * s * along)
        return kit.Matrix.Translation(pivot) @ kit.Matrix.Rotation(kit.rad(swing * s), 4, "X") @ kit.Matrix.Translation(-pivot)

    def body(s):
        P.reset()
        P.hips(carried(s) @ top, pitch=-lean + (swing * s if pendulum else 0))
        P.gaze(4)
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * ankle.x, ankle.y, ankle.z)), Vector((x * 0.28, -1, 0.5)))
            P.foot(side, 12, -plate)

    body(0)
    a, across = P.head("upperarm_l").copy(), Vector((0, along.z, -along.y))  # across: from the back out through the pad
    pts = skin.points("spine", "clavicle", "pelvis")
    behind = max((p - top).dot(across) for p in pts if -0.05 < (p - top).dot(along) < 0.5)
    crown = max((p - a).dot(along) for p in skin.points("clavicle", "upperarm", "spine") if abs(p.x - 0.155) < 0.03 and abs((p - a).dot(across)) < 0.05)
    grip = Vector((0.235, *(a - 0.235 * across + 0.0 * along)[1:]))
    thumb = Vector((0, *(0.25 * across + along)[1:])).normalized()
    pad = top + 0.31 * along + (behind + 0.034) * across
    shafts, meshes = {}, [block("BackPad", (0.32, 0.80, 0.08), pad, turn=90 - lean)]
    for side in "lr":
        x = SX[side]
        m = lambda v: Vector((x * v.x, v.y, v.z))
        over = Vector((0.155, *a[1:])) + (crown + 0.026) * along
        shafts[side] = tube("Shaft", m(grip - 0.07 * thumb), m(grip + 0.07 * thumb), equipment.BAR_RADIUS, "iron")
        meshes += [block("ShoulderPad", (0.10, 0.19, 0.055), m(over), turn=-lean), shafts[side], tube("Bracket", m(over + 0.06 * across), m(over + (behind + 0.07) * across), 0.02),
                   tube("Bracket", m(over - 0.07 * across + 0.03 * along), m(grip + 0.085 * thumb), 0.0145), tube("Bracket", m(grip + 0.068 * thumb), m(grip + 0.09 * thumb), 0.0145)]
    under = (behind + 0.105) * across
    low, high = top - 0.62 * along + under, top + 0.86 * along + under
    if pendulum:
        for x in (-0.20, 0.20):
            meshes += [tube("Arm", (x, *(pad + 0.055 * across + 0.10 * along)[1:]), (x, *pivot[1:]), 0.024), tube("Arm", (x, *(pad + 0.055 * across - 0.25 * along)[1:]), (x, *pivot[1:]), 0.020)]
        meshes.append(tube("Hub", (-0.24, *pivot[1:]), (0.24, *pivot[1:]), 0.036, "iron"))
        meshes.append(tube("Cross", (-0.21, *(pad + 0.055 * across + 0.10 * along)[1:]), (0.21, *(pad + 0.055 * across + 0.10 * along)[1:]), 0.022))
        still = [*[tube("Post", (s * 0.29, pivot.y, 0.03), (s * 0.29, pivot.y, pivot.z + 0.03), 0.032) for s in (-1, 1)], *[tube("Axle", (s * 0.24, *pivot[1:]), (s * 0.31, *pivot[1:]), 0.024, "iron") for s in (-1, 1)],
                 *[tube("Beam", (s * 0.29, pivot.y + 0.12, 0.026), (s * 0.29, ankle.y - 0.22, 0.026), 0.028) for s in (-1, 1)], tube("Cross", (-0.29, pivot.y + 0.10, 0.026), (0.29, pivot.y + 0.10, 0.026), 0.026)]
    else:
        still = [*[tube("Rail", (s * 0.20, *low[1:]), (s * 0.20, *high[1:]), 0.022) for s in (-1, 1)], *[tube("Post", (s * 0.20, *high[1:]), (s * 0.20, high.y, 0.03), 0.028) for s in (-1, 1)],
                 *[tube("Beam", (s * 0.20, high.y + 0.05, 0.026), (s * 0.20, ankle.y - 0.22, 0.026), 0.026) for s in (-1, 1)], tube("Cross", (-0.20, *high[1:]), (0.20, *high[1:]), 0.022),
                 *[tube("Post", (s * 0.20, *low[1:]), (s * 0.20, low.y, 0.03), 0.022) for s in (-1, 1)], *[equipment.ball("Joint", 0.022, (s * 0.20, *low[1:]), "steel") for s in (-1, 1)],
                 tube("Foot", (-0.34, high.y, 0.026), (0.34, high.y, 0.026), 0.026)]
    face = Vector((0, -kit.math.sin(kit.rad(plate)), kit.math.cos(kit.rad(plate))))  # square off the foot plate
    face = Vector((0, kit.math.sin(kit.rad(plate)), kit.math.cos(kit.rad(plate))))
    middle = Vector((0, ankle.y, ankle.z)) - (kit.ANKLE + 0.0135) * face + 0.06 * Vector((0, -face.z, face.y))
    still += [block("FootPlate", (0.62, 0.42, 0.025), middle, "steel", 0.006, turn=-plate), *[tube("Leg", (s * 0.24, middle.y - 0.10, middle.z), (s * 0.24, middle.y - 0.10, 0.03), 0.024) for s in (-1, 1)]]
    carriage, frame = equipment.group("Carriage", meshes), equipment.group("Machine", still)
    roots = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    heel, face_at = min(skin.points("foot_l"), key=lambda p: p.z), middle + 0.0125 * face
    under_heel = face_at.z - (heel.y - face_at.y) * face.y / face.z

    def pose(P, s):
        body(s)
        m = carried(s)
        out = {carriage: m}
        for side in "lr":
            x = SX[side]
            at, t = m @ Vector((x * grip.x, grip.y, grip.z)), m.to_3x3() @ thumb
            P.hold(side, at, t, Vector((x * 0.7, -0.1, -1)))
            out[roots[side]] = kit.bar_matrix(at, t)
        return out

    return kit.make(ctx, pose, kit.reps(1.35), WORK, HELP, P=P, held=[kit.Held(s, shafts[s], roots[s]) for s in "lr"], static=[frame], camera=Vector((-3.4, -2.2, 0.7)),
                    planted=("foot_l", "foot_r"), on={"foot_l": under_heel, "foot_r": under_heel}, slack=0.006, soft={"BackPad": 0.035, "ShoulderPad": 0.03, "FootPlate": 0.006}, allow=[("upperarm", "torso"), ("leg", "torso")])


def belt(ctx):
    """The weight hangs from a belt between two blocks; the arms balance ahead."""
    import bands
    high, stand = 0.20, 0.235
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    blocks = equipment.group("Blocks", [equipment.block("Block", (0.24, 0.46, high), (x, -0.05, high / 2), "steel", 0.010) for x in (-0.265, 0.265)])

    def body(s):
        def place(back):
            down(P, s, back, 40, width=stand, toes=20, bottom=0.46)
            for side in "lr":
                a = mix(20, 80, 1 - (1 - s) ** 2)
                u, f = direction(mix(9, 2, s), a - 8, side), direction(mix(2, -8, s), a + 16, side)
                P.blade(side, kit.follow_blade(a), mix(0, 8, s))
                P.limb("arm", side, P.head(f"upperarm_{side}") + P.length[f"upperarm_{side}"] * u + P.length[f"lowerarm_{side}"] * f, kit.DOWN + 0.4 * kit.BACK)
                P.hand(side, f, -SX[side] * LEFT)
            return {}, [(30, P.hip_middle() - Vector((0, 0.05, 0.4)))]
        kit.balanced(P, place)
        P.shift("pelvis", Vector((0, 0, high)))

    body(0.0)
    waist = bands.Wrap(P, skin, "pelvis", P.hip_middle() + Vector((0, 0, 0.088)), kit.UP, ["pelvis", "spine", "thigh"], high=0.060)
    front = min(waist.line, key=lambda p: p.y).copy()
    chain = equipment.cable("Chain", 0.007, "iron")
    load = equipment.group("Weights", [*[equipment.tube(f"Plate{i}", (0, 0, z), (0, 0, z + 0.042), 0.115, "rubber", 96) for i, z in enumerate((-0.10, -0.054))],
                                       equipment.tube("Pin", (0, 0, -0.115), (0, 0, 0.05), 0.013, "iron"), equipment.tube("Hub", (0, 0, -0.012), (0, 0, 0.004), 0.04, "iron")])

    def pose(P, s):
        body(s)
        here, *_ = waist.lay()
        tie = here[waist.root] @ front
        at = Vector((0, tie.y + 0.02, tie.z - 0.43))
        return {**here, chain: kit.stretch(at + Vector((0, 0, 0.045)), tie), load: kit.Matrix.Translation(at)}

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, static=[blocks], on=dict.fromkeys(kit.FEET, high), soft={"Wrap": 0.014, "Chain": 0.03},
                    allow=[("upperarm", "torso"), ("leg", "torso")])


class Goblet:
    """A kettlebell against the chest, a hand on each of its horns."""

    def __init__(self, ctx, P):
        self.P, self.bell = P, equipment.kettlebell(horn=0.13)  # room for a whole hand on each horn
        self.horns = {s: next(m for m in equipment.parts(self.bell) if m.name.startswith("Horn") and m.location.x * SX[s] > 0) for s in "lr"}
        self.grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
        self.chest = (0, kit.Shape(ctx, P).front(1.33, 0.12) - 0.108, 1.495)

    def lay(self, upright=0.0):
        """Bell and hands on the trunk as posed, the bell leaning `upright` degrees less than the chest."""
        P = self.P
        m = P.M["spine_03"] @ P.rest["spine_03"].inverted()
        turn = m.to_3x3() @ kit.Matrix.Rotation(kit.rad(-upright), 3, "X")
        root = kit.Matrix.Translation(kit.on_body(P, "spine_03", self.chest)) @ turn.to_4x4()
        out = {self.bell: root}
        for side in "lr":
            x = SX[side]
            axis = (turn @ Vector((-x * 0.014, 0, 0.13))).normalized()
            at = root @ Vector((x * 0.0615, 0, -0.050))
            P.hold(side, at, axis, Vector((x * 0.45, 0.10, -1)))
            out[self.grips[side]] = kit.bar_matrix(at, axis)
        return out, root.translation

    def held(self):
        return [kit.Held(s, self.horns[s], self.grips[s]) for s in "lr"]


def goblet(ctx, heels=False):
    """A kettlebell held by the horns against the chest. `heels`: up on a weight plate."""
    P = kit.Poser(ctx.rig)
    weight = Goblet(ctx, P)

    def pose(P, s):
        def place(back):
            down(P, s, back, 24 if heels else 30, width=0.16 if heels else 0.205, toes=16 if heels else 28, bottom=0.40)
            if heels:
                for side in "lr":
                    ankle = P.ankle_on_toes(side, ball[side], 13, 16)
                    P.leg(side, ankle, Vector((SX[side] * 0.28, -1, 0)))
                    P.foot(side, 16, 13, ball=13)
            out, at = weight.lay(upright=0.6 * 30 * s)  # the bell stays nearly upright
            return out, [(16, at)]
        return kit.balanced(P, place)

    held, still = weight.held(), []
    if heels:
        kit.stand(P, 0.16, 16)
        ball = {s: P.head(f"ball_{s}").copy() for s in "lr"}
        pose(P, 0)
        heel = min((p for p in kit.Skin(ctx, P).points("foot") if p.y > 0.0), key=lambda p: p.z)
        still = [equipment.group("HeelPlate", [equipment.tube("PlateA", (0, 0.13, 0.0005), (0, 0.13, heel.z - 0.0005), 0.235, "rubber", 96), equipment.tube("Hub", (0, 0.13, 0.0), (0, 0.13, heel.z + 0.004), 0.07, "iron")])]
    return kit.make(ctx, pose, kit.reps(1.3), ["quads"] if heels else WORK, ["glutes"] if heels else HELP, P=P, held=held, static=still, slack=0.006, planted=("ball_l", "ball_r") if heels else kit.FEET,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def good_morning(ctx):
    """The bar on the back, the hips travel back until the trunk is nearly level, the knees barely bend."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=0.16)
    z, half = 1.592, 0.335
    seat = (0, shape.back(z, 0.2) + equipment.BAR_RADIUS + 0.004, z)

    def pose(P, s):
        def place(back):
            kit.knee_bend(P, back, 68 * s, mix(6, 22, s), 0.15, 12, gaze=34 * s)
            at = kit.on_body(P, "spine_03", seat)
            return {bar: kit.on_bar(P, at, half, (0.35, 0.55, -1), blade=(4, -10))}, [(30, at)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.35), ["hams", "glutes", "lower_back"], ["upper_back"], P=P, held=kit.bar_held(bar, half),
                    camera=Vector((-3.1, -2.9, 0.75)), allow=[("upperarm", "torso"), ("leg", "torso")],
                    load=lambda d: [(30, d[bar].translation)], soft=kit.ON_BACK)


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        def place(back):
            down(P, s, back, 44, width=0.125, toes=8, bottom=0.40)
            out = {gear[side]: kit.hang(P, side, out=mix(13, 16, s)) for side in "lr"}
            return out, [(12, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, held=kit.each_held(gear),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def band(ctx):
    """Standing on the band with the handles at the shoulders."""
    from bands import Band, piece
    P = kit.Poser(ctx.rig)
    foot = (0.285, 0.03, 0.012)
    rubber, under = Band(foot), piece("Under", (-foot[0], *foot[1:]), foot)

    def pose(P, s):
        def place(back):
            down(P, s, back, 39, width=0.19, toes=15, bottom=0.44)
            at = kit.on_body(P, "spine_03", (0.350, -0.215, 1.545))
            turn = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
            out = rubber.lay(P, at, -LEFT, turn @ Vector((0.55, -0.55, -1)), tilt=10, blade=(0, 0))
            return out, ()
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, held=rubber.held(), static=[under], soft={"Under": 0.014},
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "upperarm")])


def spanish(ctx):
    """A band behind the knees, tied to a post in front, holds the shins upright while the hips sink straight back."""
    from bands import Sling, frame
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    y, width = -1.20, 0.13

    def stand(s):
        P.reset()
        shin = P.length["calf_l"]
        knee = Vector((0, -0.035, kit.ANKLE + shin * 0.997))
        phi = kit.rad(mix(11, 86, s))  # the thighs, from all but upright to level
        aside = width - 0.105
        P.hips((0, knee.y + P.length["thigh_l"] * kit.math.sin(phi), knee.z + kit.math.sqrt(P.length["thigh_l"] ** 2 - aside ** 2) * kit.math.cos(phi)), pitch=mix(3, 14, s))
        P.gaze(6)
        kit.feet(P, width, 5)

    stand(0.0)
    sling = Sling(P, skin, "calf", 0.128, (0.03, y, 0.0), high=0.045)
    level = sling.wraps["l"].line[0].z
    for s in "lr":
        sling.ends[s].z = level

    def pose(P, s):
        stand(s)
        for side in "lr":
            a = mix(30, 80, s)
            upper, fore = direction(mix(8, 2, s), a, side), direction(mix(4, -3, s), a + 8, side)
            P.blade(side, kit.follow_blade(a), mix(0, 8, s))
            P.limb("arm", side, P.head(f"upperarm_{side}") + P.length[f"upperarm_{side}"] * upper + P.length[f"lowerarm_{side}"] * fore, kit.DOWN + 0.3 * kit.BACK)
            P.hand(side, fore, -SX[side] * LEFT)
        return sling.lay()

    from cables import FACING
    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["quads"], ["glutes"], P=P, static=[frame(0, y - 0.03, 0.95)], camera=FACING,
                    soft={"Wrap": 0.008, "Band": 0.008}, allow=[("upperarm", "torso"), ("leg", "torso")])


def sumo(ctx):
    """A wide stance, the toes out, and a dumbbell on end between the legs: both hands carry it by its upper weight."""
    from motions.lifts import cup
    P = kit.Poser(ctx.rig)
    hands.blend(P, "loose", "grip", 0.30)  # the fingers bent in under the weight
    bell = equipment.dumbbell()
    up, edge, _ = equipment.PLATES[0]
    arm = 0.970 * (P.length["upperarm_l"] + P.length["lowerarm_l"])

    def pose(P, s):
        def place(back):
            kit.lower(P, mix(TOP, 0.50, s), back, mix(4, 20, s), 0.36, 42, gaze=6 * s)
            a = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            y = mix(-0.264, a.y - 0.14, kit.ease(s))
            at = Vector((0, y, a.z - math.sqrt(arm ** 2 - (a.y - y) ** 2 - 0.13 ** 2) - 0.085))
            for side in "lr":
                x = SX[side]
                cup(P, side, at, edge, x * LEFT, kit.DOWN, Vector((x, 0.2, 0)), blade=(0, 4 * s))
            return {bell: kit.Matrix.Translation(at - up * UP) @ kit.Matrix.Rotation(math.pi / 2, 4, "Y")}, [(24, at - up * UP)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), ["glutes", "adductors", "quads"], ["hams"], P=P, soft={"Weight": 0.012},
                    allow=[("arm", "torso"), ("leg", "torso"), ("arm", "arm"), ("arm", "leg")])  # the forearms rest against the hips, the fingertips meet


def build(entry, ctx):
    if entry["key"] == "squat.sumo.dumbbell":
        return sumo(ctx)
    if entry["key"] == "squat.wallball.medball":
        from motions.lifts import wall_ball
        return wall_ball(ctx)
    more = {"squat.boxsquat.barbell": lambda c: on_back(c, width=0.23, toes=26, lean=46, bottom=0.47, box=True), "squat.pause.barbell": lambda c: on_back(c, pause=2.0),
            "squat.base.barbell-machine": in_rails, "squat.frontsquat.barbell": front_rack,
            "squat.zercher.barbell": zercher, "squat.sissy.none": sissy, "squat.hack.none-machine": on_carriage, "squat.belt.none": belt,
            "squat.heelgoblet.kettlebell": lambda c: goblet(c, heels=True)}.get(entry["key"])
    if more:
        return more(ctx)
    key = entry["key"]
    if key == "squat.base.none":
        return bodyweight(ctx)
    if key == "squat.base.barbell":
        return on_back(ctx)
    if key == "squat.base.dumbbell":
        return dumbbells(ctx)
    if key == "squat.base.band":
        return band(ctx)
    if key == "squat.spanish.band":
        return spanish(ctx)
    if key == "squat.goblet.kettlebell":
        return goblet(ctx)
    raise NotImplementedError(f"{key}: not made yet")
