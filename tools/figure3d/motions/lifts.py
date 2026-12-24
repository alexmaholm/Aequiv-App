"""Lifts in many phases: a weight goes from the floor to the shoulders, over the head, against a wall or down again."""
import math

import equipment
import hands
import keys
import kit
from kit import LEFT, SX, Vector, mix, rad

CAMERA = Vector((-3.1, -2.9, 0.75))
PRESS = (0, -0.205, 1.475)  # a bar ready to be pressed, in the approved stance
SLOW = 1.15  # the quick lifts are shown this much slower than the times in their tables
LIFT, HELP = ["glutes", "hams", "quads"], ["back", "shoulders", "traps", "forearms"]
TOUCH = [("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("hand", "torso"), ("arm", "arm"), ("arm", "leg"), ("hand", "leg")]


class Lifter:
    """The figure on both feet, its weight and what it holds kept over them."""

    def __init__(self, ctx, width=0.15, toes=14.0, kilos=40.0):
        self.P, self.width, self.toes, self.kilos = kit.Poser(ctx.rig), width, toes, kilos
        self.P.give = 0.018
        self.shape = kit.Shape(ctx, self.P)
        self.long = self.P.length["upperarm_l"] + self.P.length["lowerarm_l"] + 0.063  # shoulder to bar, arms hanging

    def within(self, at):
        """`at`, no lower than hanging arms reach: the weight keeps its distance from the body instead of swinging in."""
        at, chest = Vector(at), (self.P.head("upperarm_l") + self.P.head("upperarm_r")) / 2
        low = chest.z - math.sqrt(max(0.0, self.long ** 2 - (at.y - chest.y) ** 2))
        return Vector((at.x, at.y, -kit.soft_min(-at.z, -low, 0.006)))

    def clear(self, at, thick=equipment.BAR_RADIUS):
        """`at`, moved ahead of the legs where something `thick` would go into them."""
        at = Vector(at)
        front = self.shape.leg_front(self.P, at.z, reach=max(0.02, thick)) - thick - 0.007
        return Vector((at.x, kit.soft_min(at.y, front, 0.010), at.z))

    def stand(self, v, hold):
        """The body by the table's `z` (the hips' height), `pitch`, `flex`, `twist` and `gaze`, the heels `tip` degrees up
        and the feet `up` metres over the floor. `hold()` takes the weight and returns (equipment, where it is)."""
        P, tip, up, w = self.P, max(0.0, v.get("tip", 0.0)), max(0.0, v.get("up", 0.0)), self.width
        ankle = keys.tipped(P, "l", w, 0.0, up, tip, self.toes)

        def place(back):
            z = kit.soft_min(v["z"], ankle.z + kit.leg_height(P, back - ankle.y, ankle.x - 0.105, knee=8))
            keys.body(P, (v.get("sway", 0.0), back, z), v["pitch"], flex=v.get("flex", 0.0), twist=v.get("twist", 0.0), side=v.get("side", 0.0), gaze=v.get("gaze", 0.45 * v["pitch"]))
            for side in "lr":
                keys.step(P, side, w, 0.0, up, tip, self.toes, knee=(math.tan(rad(self.toes)), -1, 0))
            out, at = hold()
            return out, [(self.kilos, at)]
        return kit.balanced(P, place, aim=kit.MIDFOOT - 0.0018 * tip, tries=5)

    def reach(self, v, hold, height):
        """The hips' height at which straight arms bring the weight down to `height`. `hold` aims lower than that."""
        v = dict(v)
        for _ in range(12):
            _, at = self.stand(v, lambda: (lambda o, a: ((o, a), a))(*hold()))
            v["z"] += height - at.z
        return v["z"]


def knuckles_to(P, at, deg):
    """Where the knuckles point: 0 along arms that hang to `at`, 90 ahead, 180 up, more is up and back."""
    chest = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
    a = rad(deg) + math.atan2(chest.y - at.y, chest.z - at.z) * (1 - kit.ease(deg / 60))
    return Vector((0, -math.sin(a), -math.cos(a)))


def both_on(P, bar, half, at, pole, knuckles=0.0, blade=None, hook=None):
    """Both hands on a bar that wants to be at `at`: where the arms do not reach, it stays in the hands. `hook` 0..1: how
    far the hands have gone from closed to bent back under it."""
    at = Vector(at)
    if hook is not None:
        hands.hook(P, hook)
    along = knuckles_to(P, at, knuckles)
    got = [P.hold(s, at + SX[s] * half * LEFT, -SX[s] * LEFT, Vector((SX[s] * pole[0], pole[1], pole[2])), blade=blade, along=along).translation for s in "lr"]
    at = (got[0] + got[1]) / 2
    return {bar: kit.bar_matrix(at)}, at


def hang_clean(ctx):
    """From the hang at the knees: the hips throw the bar up, the figure drops under it and stands up with it."""
    man, half, rack = Lifter(ctx, 0.15, 14, 50), 0.31, kit.RACK["knuckles"]
    P = man.P
    bar, total = equipment.barbell(), 3.5
    way = keys.timed(total, {
        "z": {0: 0.970, 0.18: 0.970, 0.48: 1.03, 0.62: 1.10, 0.76: 1.02, 0.90: 0.905, 1.02: 0.88, 1.5: 1.044, 2.1: 1.044, 2.25: 1.02, 2.5: 1.040, 3.25: 0.970},
        "pitch": {0: 62, 0.18: 62, 0.48: 20, 0.62: -4, 0.76: 4, 0.90: 11, 1.02: 13, 1.5: 1, 2.1: 1, 2.5: 8, 3.25: 62}, "gaze": {0: 26, 0.62: -4, 1.0: 2, 2.5: 4, 3.25: 26},
        "tip": {0: 0, 0.44: 0, 0.60: 26, 0.70: 22, 0.84: 0},
        "bar": {0: (-0.160, 0.52), 0.18: (-0.160, 0.52), 0.48: (-0.160, 0.82), 0.56: (-0.190, 0.95), 0.64: (-0.206, 1.08), 0.72: (-0.217, 1.21), 0.80: (-0.225, 1.32), 0.90: (-0.225, 1.40), 2.10: (-0.225, 1.47), 2.32: (-0.215, 1.17), 2.55: (-0.140, 0.78), 3.25: (-0.160, 0.52)},
        "rack": {0: 0, 0.80: 0, 1.02: 1, 2.02: 1, 2.20: 0}, "hook": {0: 0, 0.84: 0, 1.06: 1, 2.00: 1, 2.20: 0},
        "pole": {0: (1, 0.8, 0), 0.50: (1, 0.7, 0.1), 0.62: (1, 0.45, 0.4), 0.72: (1, 0.2, 0.5), 0.80: (1, 0.3, 0.0), 0.88: (1, 0.2, -0.5), 0.96: (1.2, -0.4, -0.8), 1.06: (0.12, -1, -1.2), 2.00: (0.12, -1, -1.2), 2.10: (1.2, -0.4, -0.8), 2.20: (1, 0.2, -0.4), 2.32: (1, 0.3, 0.0), 2.41: (1, 0.4, 0.3), 2.55: (1, 0.8, 0)},
        "knuckles": {0: 0, 0.54: 0, 0.64: 16, 0.72: 42, 0.80: 84, 0.88: 140, 0.97: 210, 1.08: rack, 1.98: rack, 2.09: 210, 2.20: 135, 2.32: 72, 2.41: 38, 2.55: 0}, "blade": {0: (0, 4), 0.50: (2, 2), 0.66: (14, 2), 0.80: (10, 3), 1.06: kit.RACK["blade"], 2.00: kit.RACK["blade"], 2.25: (6, 3), 2.55: (0, 4)},
        "work": {0: 0.55, 0.20: 0.7, 0.45: 1, 1.1: 1, 1.6: 0.55, 2.1: 0.45, 3.0: 0.7},
    })

    def pose(P, t):
        v = way(t)
        hold = lambda: both_on(P, bar, half, man.clear(man.within((0, *v["bar"]))).lerp(kit.on_body(P, "spine_03", kit.SHELF), v["rack"]), v["pole"], v["knuckles"], v["blade"], v["hook"])
        return man.stand(v, hold)

    return kit.make(ctx, pose, keys.pulse(SLOW * total, lambda t: way(t)["work"]), LIFT, HELP, P=P, held=kit.bar_held(bar, half), planted=(), camera=CAMERA, jerk=keys.FLING, soft={"Shaft": 0.012}, allow=TOUCH)


def clean_press(ctx):
    """The bar from the floor to the shoulders, and on over the head."""
    man, half = Lifter(ctx, 0.15, 11, 40), 0.29
    P = man.P
    bar, total = equipment.barbell(), 5.4
    low = {"z": 0.57, "pitch": 53, "gaze": 22}
    ground = lambda: both_on(P, bar, half, man.clear(man.within((0, -0.170, 0.10))), (1, 0.8, 0), 0, (0, 4))  # as in pose(), or the bar stops over the floor
    low["z"] = man.reach(low, ground, 0.2255)
    way = keys.timed(total, {
        "z": {0: low["z"], 0.22: low["z"], 0.72: 0.93, 1.00: 1.03, 1.14: 1.10, 1.28: 1.02, 1.42: 0.915, 1.54: 0.89, 1.95: 1.044, 3.55: 1.044, 3.70: 1.02, 3.95: 1.035, 4.45: 0.95, 5.10: low["z"]},
        "pitch": {0: 53, 0.22: 53, 0.72: 60, 1.00: 20, 1.14: -4, 1.28: 4, 1.42: 9, 1.54: 11, 1.95: 0, 3.55: 0, 3.95: 8, 4.45: 58, 5.10: 53}, "gaze": {0: 22, 0.72: 24, 1.14: -4, 1.54: 2, 2.0: -7, 2.35: -7, 2.75: 0, 3.55: -5, 3.95: 4, 4.45: 24, 5.10: 22},
        "tip": {0: 0, 0.96: 0, 1.12: 26, 1.22: 22, 1.36: 0},
        "bar": {0: (-0.170, 0.10), 0.22: (-0.170, 0.10), 0.72: (-0.160, 0.45), 1.00: (-0.160, 0.82), 1.08: (-0.194, 0.95), 1.16: (-0.213, 1.08), 1.24: (-0.225, 1.21), 1.32: (-0.230, 1.32), 1.42: (-0.225, 1.37), 3.57: (-0.215, 1.44), 3.74: (-0.215, 1.17), 3.99: (-0.140, 0.78), 4.45: (-0.160, 0.45), 5.10: (-0.170, 0.10)},
        "rack": {0: 0, 1.30: 0, 1.47: 1, 3.54: 1, 3.68: 0}, "press": {0: 0, 2.05: 0, 2.75: 1, 3.05: 1, 3.55: 0},
        "pole": {0: (1, 0.8, 0), 1.02: (1, 0.7, 0.1), 1.14: (1, 0.45, 0.4), 1.24: (1, 0.2, 0.5), 1.32: (1, 0.3, 0.0), 1.39: (0.8, 0.4, -0.6), 1.48: (0.42, -0.30, -1), 2.05: (0.42, -0.30, -1), 2.75: (0.5, -1, -0.1), 3.05: (0.5, -1, -0.1), 3.55: (0.42, -0.30, -1), 3.65: (0.8, 0.4, -0.6), 3.74: (1, 0.3, 0.0), 3.83: (1, 0.4, 0.3), 3.99: (1, 0.8, 0)},
        "knuckles": {0: 0, 1.06: 0, 1.16: 16, 1.24: 42, 1.32: 84, 1.40: 134, 1.50: 174, 2.05: 174, 2.75: 184, 3.05: 184, 3.55: 174, 3.65: 125, 3.74: 75, 3.83: 38, 3.99: 0}, "blade": {0: (0, 4), 1.02: (2, 2), 1.18: (15, 2), 1.32: (10, 4), 1.46: (0, 4), 2.05: (0, 4), 2.75: (27, 0), 3.05: (27, 0), 3.55: (0, 4)},
        "work": {0: 0.6, 0.30: 1, 1.2: 1, 1.7: 0.8, 2.0: 0.7, 2.3: 1, 2.8: 0.9, 3.5: 0.5, 5.0: 0.6},
    })

    def pose(P, t):
        v = way(t)
        z = mix(PRESS[2], 2.195, v["press"])
        over = Vector((0, mix(PRESS[1], -0.03, kit.ease((z - 1.76) / 0.34)), z))
        hold = lambda: both_on(P, bar, half, man.clear(man.within((0, *v["bar"]))).lerp(kit.on_body(P, "spine_03", PRESS).lerp(over, min(1.0, 6 * v["press"])), v["rack"]), v["pole"], v["knuckles"], v["blade"])
        return man.stand(v, hold)

    return kit.make(ctx, pose, keys.pulse(SLOW * total, lambda t: way(t)["work"]), ["shoulders", "quads", "glutes"], ["triceps", "traps", "hams", "back"], P=P, held=kit.bar_held(bar, half), planted=(), camera=CAMERA, jerk=keys.FLING, allow=TOUCH)


def snatch(ctx):
    """One dumbbell from the floor between the feet to straight over the shoulder in one pull."""
    man = Lifter(ctx, 0.28, 34, 14)
    P, bell, total = man.P, equipment.dumbbell("Dumbbell_r"), 3.7
    hands.use(P, "loose", sides="l")
    low = {"z": 0.52, "pitch": 62, "gaze": 20, "twist": 12, "side": 0}

    def take(v):
        def hold():
            at = man.within((-v["at"][0], v["at"][1], v["at"][2]))
            at = at.lerp(man.clear(at, 0.064), v["front"])
            got = P.hold("r", at, LEFT, Vector((-v["pole"][0], v["pole"][1], v["pole"][2])), blade=v["blade"], along=knuckles_to(P, at, v["knuckles"])).translation
            keys.arm(P, "l", v["out"], v["ahead"], v["bend"])
            return {bell: kit.bar_matrix(got)}, got
        return hold

    low["z"] = man.reach(low, take({"at": (0.030, -0.150, -0.05), "pole": (1, 0.8, 0), "blade": (0, 6), "front": 0, "knuckles": 0, "out": 50, "ahead": -35, "bend": 16}), 0.0632)
    way = keys.timed(total, {
        "z": {0: low["z"], 0.20: low["z"], 0.62: 1.00, 0.76: 1.10, 0.90: 1.04, 1.06: 0.95, 1.16: 0.94, 1.45: 1.044, 2.5: 1.044, 2.75: 1.02, 3.40: low["z"]},
        "pitch": {0: 62, 0.20: 62, 0.62: 18, 0.76: -3, 0.90: 1, 1.10: 5, 1.45: 0, 2.5: 0, 2.75: 12, 3.40: 62}, "gaze": {0: 20, 0.76: -5, 1.4: 0, 2.5: 0, 2.75: 6, 3.40: 20},
        "twist": {0: 12, 0.20: 12, 0.62: 4, 0.80: -4, 1.2: 0, 2.5: 0, 2.8: 3, 3.40: 12}, "tip": {0: 0, 0.58: 0, 0.74: 28, 0.84: 24, 1.00: 0},
        "at": {0: (0.030, -0.150, -0.05), 0.20: (0.030, -0.150, -0.05), 0.40: (0.035, -0.250, 0.36), 0.52: (0.050, -0.255, 0.58), 0.62: (0.080, -0.235, 0.82), 0.70: (0.102, -0.300, 0.98), 0.78: (0.140, -0.348, 1.18), 0.86: (0.188, -0.326, 1.42), 0.94: (0.232, -0.250, 1.66), 1.02: (0.248, -0.155, 1.87), 1.12: (0.236, -0.065, 2.05), 1.25: (0.222, -0.030, 2.16), 1.45: (0.215, -0.020, 2.20), 2.0: (0.215, -0.020, 2.20), 2.32: (0.300, -0.165, 1.58), 2.53: (0.260, -0.400, 1.28), 2.68: (0.200, -0.370, 1.02), 2.86: (0.100, -0.250, 0.78), 3.02: (0.045, -0.285, 0.55), 3.20: (0.032, -0.240, 0.25), 3.40: (0.030, -0.150, -0.05)},
        "pole": {0: (1, 0.8, 0), 0.62: (1, 0.7, 0.1), 0.78: (1, 0.35, 0.6), 0.86: (1, 0.15, 0.3), 0.94: (0.9, -0.3, -0.5), 1.04: (0.5, -1, -0.2), 2.0: (0.5, -1, -0.1), 2.32: (0.5, 0.1, -1), 2.53: (0.6, 0.5, -0.8), 2.68: (0.8, 0.7, -0.5), 2.86: (1, 0.8, -0.1), 3.40: (1, 0.8, 0)},
        "knuckles": {0: 0, 0.62: 0, 0.70: 12, 0.78: 36, 0.86: 74, 0.94: 122, 1.02: 160, 1.12: 178, 1.45: 184, 2.0: 184, 2.32: 172, 2.53: 90, 2.68: 44, 2.86: 8, 3.00: 0}, "front": {0: 0, 0.50: 0, 0.63: 1, 2.82: 1, 2.98: 0},
        "blade": {0: (0, 6), 0.62: (2, 2), 0.80: (14, 3), 1.10: (27, 0), 2.0: (27, 0), 2.36: (4, 4), 2.75: (0, 4)},
        "out": {0: 50, 0.20: 50, 0.76: 26, 1.1: 30, 1.5: 13, 2.5: 13, 2.95: 34, 3.40: 50}, "ahead": {0: -35, 0.20: -35, 0.76: -14, 1.1: 6, 1.5: 0, 2.5: 0, 3.40: -35}, "bend": {0: 16, 1.1: 30, 1.5: 14}, "work": {0: 0.6, 0.25: 1, 1.1: 1, 1.6: 0.6, 2.4: 0.5, 3.3: 0.6},
    })

    def pose(P, t):
        v = way(t)
        return man.stand(v, take(v))

    return kit.make(ctx, pose, keys.pulse(SLOW * total, lambda t: way(t)["work"]), ["shoulders@r", "glutes", "hams"], ["traps@r", "triceps@r", "quads", "core"], P=P, held=[kit.Held("r", equipment.parts(bell)[0], bell)], planted=(), camera=CAMERA, jerk=keys.FLING, allow=TOUCH)


def thruster(ctx, one=False):
    """A squat with the weight at the shoulders that goes straight on into a press."""
    man, sides, total = Lifter(ctx, 0.185, 20, 12 if one else 24), "r" if one else "lr", 2.9
    P, gear = man.P, {s: equipment.dumbbell(f"Dumbbell_{s}") for s in sides}
    if one:
        hands.use(P, "loose", sides="l")
    way = keys.timed(total, {"down": {0: 0, 0.10: 0, 0.85: 1, 0.95: 1, 1.45: 0}, "press": {0: 0, 1.22: 0, 1.82: 1, 2.08: 1, 2.75: 0}})

    def pose(P, t):
        v = way(t)
        s, p = v["down"], v["press"]

        def hold():
            r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
            out, spot = {}, Vector()
            for side in sides:
                x = SX[side]
                rack = kit.on_body(P, "spine_03", (x * 0.225, 0.027, 1.515)) + Vector((0, -0.21, 0.12))  # as high beside the chin however much the trunk leans
                at = rack.lerp(Vector((x * 0.215, -0.02, 2.200)), p) + Vector((0, -0.05 * math.sin(math.pi * p), 0))
                pole = (r @ Vector((x * 0.30, -0.35, -1))).lerp(Vector((x * 0.35, -1, -0.2)), p)
                out[gear[side]] = kit.bar_matrix(P.hold(side, at, kit.BACK, pole, blade=(mix(0, 27, p), mix(6, 0, p))).translation, kit.BACK)  # palms towards each other
                spot += at / len(sides)
            if one:
                keys.arm(P, "l", mix(14, 24, s), mix(2, 62, s), mix(16, 24, s))
            return out, spot
        return man.stand({"z": mix(1.044, 0.50, s), "pitch": mix(0, 26, s), "gaze": mix(0, 8, s) - 6 * math.sin(math.pi * min(1.0, 1.6 * p)) * (p < 0.625)}, hold)

    work = keys.track({0: 0.45, 0.3: 0.7, 0.4: 1, 0.7: 1, 0.85: 0.5})
    return kit.make(ctx, pose, keys.pulse(total, work), ["quads", "glutes"] + (["shoulders@r"] if one else ["shoulders"]), ["core"] + (["triceps@r"] if one else ["triceps"]), P=P, held=kit.each_held(gear), planted=kit.FEET, slack=0.006, jerk=12, allow=TOUCH)


def thruster_one(ctx):
    return thruster(ctx, one=True)


def kettlebell_clean(ctx):
    """One kettlebell from the floor between the feet to the rack at the shoulder: the hand turns thumb up on the way, so
    that the bell goes round the outside of the forearm and never over the hand."""
    man = Lifter(ctx, 0.24, 28, 16)
    P, horn, total = man.P, 0.12, 3.4
    bell = equipment.kettlebell(horn=horn)
    hands.use(P, "loose", sides="l")
    low = {"z": 0.75, "pitch": 62, "gaze": 22, "twist": 8}

    def take(v):
        def hold():
            thumb = Vector(v["thumb"]).normalized()  # inward, up, behind
            rack = kit.on_body(P, "spine_03", (-0.240, -0.175, 1.600))  # the fist at the collarbone, over the elbow
            at = man.within((-v["at"][0], v["at"][1], v["at"][2]))
            under = Vector((0, 0, 0.17))  # the bell hangs that far below the hand
            at = at.lerp(man.clear(at - under, 0.100) + under, v["front"]).lerp(rack, v["rack"])
            got = P.hold("r", at, thumb, Vector((-v["pole"][0], v["pole"][1], v["pole"][2])), 0.0, v["blade"]).translation
            along = (P.head("hand_r") - P.head("lowerarm_r")).normalized()
            palm = thumb.cross(along).normalized()
            hangs = math.degrees(math.atan2(palm.z, along.z)) % 360  # straight down; 180 beyond the knuckles, 90 at the back of the hand
            keys.arm(P, "l", v["out"], v["ahead"], 16)
            return {bell: equipment.on_the_back(got, thumb, along, palm, mix(hangs, v["deep"], v["wrap"]))}, got - Vector((0, 0, 0.15))
        return hold

    first = {"at": (0.030, -0.140, 0.05), "pole": (0.6, 1, 0), "thumb": (1, 0, 0), "rack": 0, "deep": 180, "wrap": 0, "front": 0, "blade": (0, 6), "out": 32, "ahead": -8}
    low["z"] = man.reach(low, lambda: (lambda o, a: (o, a + Vector((0, 0, 0.15))))(*take(first)()), 0.172 + horn + 0.0008)
    way = keys.timed(total, {
        "z": {0: low["z"], 0.20: low["z"], 0.62: 1.02, 0.78: 1.050, 0.95: 1.00, 1.10: 0.985, 1.45: 1.044, 2.1: 1.044, 2.3: 1.01, 2.6: 1.02, 3.15: low["z"]},
        "pitch": {0: 62, 0.20: 62, 0.62: 14, 0.78: -3, 1.0: 3, 1.45: 0, 2.1: 0, 2.3: 4, 2.6: 18, 3.15: 62}, "gaze": {0: 22, 0.78: 0, 2.1: 0, 2.6: 10, 3.15: 22}, "twist": {0: 8, 0.62: 3, 0.9: 0, 2.1: 0, 2.6: 3, 3.15: 8},
        "at": {0: first["at"], 0.20: first["at"], 0.44: (0.055, -0.255, 0.54), 0.62: (0.110, -0.215, 0.80), 0.78: (0.190, -0.225, 1.10), 0.92: (0.255, -0.225, 1.38), 1.02: (0.262, -0.205, 1.50), 2.08: (0.262, -0.205, 1.50), 2.20: (0.260, -0.255, 1.38), 2.32: (0.225, -0.285, 1.20), 2.46: (0.175, -0.270, 1.00), 2.62: (0.120, -0.250, 0.81), 2.85: (0.050, -0.270, 0.50), 3.15: first["at"]},
        "front": {0: 0, 0.46: 0, 0.62: 1, 2.62: 1, 2.80: 0}, "rack": {0: 0, 0.90: 0, 1.10: 1, 2.06: 1, 2.22: 0}, "wrap": {0: 0, 0.58: 0, 0.74: 1, 2.46: 1, 2.62: 0}, "deep": {0: 180, 0.72: 180, 0.86: 140, 0.97: 100, 1.10: 62, 2.04: 62, 2.18: 100, 2.31: 140, 2.47: 180},
        "thumb": {0: (1, 0, 0), 0.60: (1, 0, 0), 0.74: (0.75, 0, 0.66), 0.86: (0.10, 0.15, 1), 0.98: (0.10, 0.75, 0.65), 1.10: (0.21, 0.98, 0), 2.04: (0.21, 0.98, 0), 2.18: (0.10, 0.75, 0.65), 2.31: (0.10, 0.15, 1), 2.45: (0.75, 0, 0.66), 2.60: (1, 0, 0)},
        "pole": {0: (0.6, 1, 0), 0.20: (0.6, 1, 0), 0.36: (1, 0.8, 0.05), 0.56: (1, 0.8, 0.1), 0.74: (0.4, 1, -0.1), 0.88: (0.2, 0.8, -0.9), 1.07: (0.10, -0.15, -1), 2.06: (0.10, -0.15, -1), 2.27: (0.2, 0.8, -0.9), 2.43: (0.4, 1, -0.1), 2.62: (1, 0.8, 0), 2.96: (1, 0.8, 0), 3.15: (0.6, 1, 0)},
        "blade": {0: (0, 6), 0.70: (6, 2), 1.0: (0, 2), 2.15: (0, 2), 3.15: (0, 6)}, "out": {0: 32, 0.8: 26, 1.45: 13, 2.1: 13, 3.15: 32}, "ahead": {0: -8, 0.8: -14, 1.45: 0, 2.1: 0, 3.15: -8}, "work": {0: 0.6, 0.25: 1, 0.9: 1, 1.5: 0.55, 2.1: 0.5, 3.1: 0.65},
    })

    def pose(P, t):
        v = way(t)
        return man.stand(v, take(v))

    return kit.make(ctx, pose, keys.pulse(SLOW * total, lambda t: way(t)["work"]), ["glutes", "hams"], ["quads", "shoulders@r", "forearms@r", "core"], P=P, held=[kit.Held("r", equipment.parts(bell)[0], bell)], planted=kit.FEET, slack=0.006, camera=CAMERA, jerk=keys.FLING, soft={"Bell": 0.012}, allow=TOUCH)


def cup(P, side, centre, radius, out, along, pole, blade=None):
    """A palm on a ball: it touches where `out` points from the ball's centre, the fingers along `along`."""
    n = out.normalized()
    f = (along - along.dot(n) * n).normalized()
    want = P.hand_rotation(side, f, -n)
    P.arm(side, Vector(centre) + (radius - equipment.BAR_RADIUS) * n - want @ P.bar_in_hand[side].translation, pole, blade)
    P.hand(side, f, -n)


def ball_hands(P, centre, radius, turn, under, pole, blade=None):
    """Both hands on a ball from the side the arms come from. `turn`: where the fingers point, 0 down, 90 ahead, 180 up;
    `under` is how far round from the ball's sides towards the arms they hold it."""
    f = Vector((0, -math.sin(rad(turn)), -math.cos(rad(turn))))
    for s in "lr":
        cup(P, s, centre, radius, Vector((SX[s], 0, 0)) - under * f, f, Vector((SX[s] * pole[0], pole[1], pole[2])), blade)


def slam(ctx):
    """A heavy ball from over the head straight down into the floor, and up again."""
    man, r, total = Lifter(ctx, 0.28, 34, 8), 0.145, 3.1
    P, spot = man.P, (-0.470, r + 0.001)  # where it lands
    hands.on_ball(P)
    ball = equipment.group("Ball", [equipment.ball("Ball", r, (0, 0, 0), "rubber")])
    way = keys.timed(total, {
        "z": {0: 1.075, 0.14: 1.085, 0.34: 0.90, 0.46: 0.72, 0.62: 0.64, 1.05: 0.51, 1.25: 0.51, 1.80: 1.00, 2.20: 1.044, 2.70: 1.060},
        "pitch": {0: -5, 0.14: -7, 0.34: 30, 0.46: 56, 0.62: 62, 1.05: 70, 1.25: 70, 1.80: 14, 2.20: -1, 2.70: -4}, "flex": {0: -4, 0.14: -5, 0.40: 12, 0.62: 14, 1.25: 12, 1.90: 2}, "gaze": {0: -4, 0.30: 12, 0.50: 40, 1.25: 36, 1.90: 4},
        "tip": {0: 18, 0.14: 24, 0.32: 0, 2.30: 0},
        "ball": {0: (-0.130, 2.16), 0.14: (-0.090, 2.17), 0.24: (-0.400, 1.98), 0.32: (-0.660, 1.50), 0.40: (-0.630, 0.86), 0.485: spot, 0.60: (spot[0], spot[1] + 0.035), 0.70: spot, 1.22: spot, 1.55: (-0.395, 0.66), 1.85: (-0.362, 1.16), 2.20: (-0.350, 1.55), 2.62: (-0.150, 2.14)},
        "free": {0: 0, 0.40: 0, 0.485: 1, 0.86: 1, 1.10: 0}, "hand": {0.40: (-0.630, 0.86), 0.50: (-0.590, 0.50), 0.66: (-0.540, 0.37), 0.86: (spot[0] - 0.03, 0.27)},
        "turn": {0: 188, 0.14: 192, 0.24: 142, 0.32: 95, 0.42: 64, 0.60: 46, 0.86: 32, 1.08: 16, 1.22: 14, 1.55: 30, 1.85: 80, 2.20: 140, 2.62: 186}, "under": {0: 0.38, 0.40: 0.34, 0.9: 0.10, 1.25: 0.05, 1.70: 0.45, 2.3: 0.45},
        "pole": {0: (0.5, -0.6, 0.2), 0.24: (0.6, 0.2, -0.6), 0.45: (1, 0.5, 0), 1.25: (1, 0.6, 0.1), 1.85: (0.7, 0.4, -1), 2.25: (0.6, -0.1, -1), 2.62: (0.5, -0.6, 0.2)},
        "work": {0: 0.6, 0.18: 1, 0.5: 1, 0.9: 0.5, 1.3: 0.7, 2.5: 0.6},
    })

    def pose(P, t):
        v = way(t)

        def hold():
            at = Vector((0, *v["ball"]))
            ball_hands(P, at.lerp(Vector((0, *v["hand"])), v["free"]), r + 0.02 * v["free"] + 0.045 * math.sin(math.pi * v["free"]), v["turn"], v["under"], v["pole"])
            return {ball: kit.Matrix.Translation(at) @ kit.Matrix.Rotation(-rad(v["turn"]), 4, "X")}, at if v["free"] < 0.5 else P.head("hand_l")
        return man.stand(v, hold)

    return kit.make(ctx, pose, keys.pulse(total, lambda t: way(t)["work"]), ["core", "lats"], ["shoulders", "glutes", "hams"], P=P, planted=(), camera=CAMERA, jerk=keys.FLING, flies=True, soft={"Ball": 0.014}, allow=[*TOUCH, ("hand", "arm")])


def wall_ball(ctx):
    """A deep squat with the ball at the chest, up and on into a throw high on the wall; the ball comes back into the hands."""
    man, r, total = Lifter(ctx, 0.20, 24, 7), 0.150, 2.9
    P = man.P
    hands.on_ball(P)
    ball = equipment.group("Ball", [equipment.ball("Ball", r, (0, 0, 0), "rubber")])
    high, far, up, down = (-0.255, 2.165), -0.740, 1.44, 2.04  # where it leaves the hands, where it meets the wall, and when
    wall = equipment.group("Wall", [equipment.block("Wall", (0.56, 0.06, 2.80), (0.16, far - r - 0.031, 1.40), "wall", 0.004)])
    top = (up + down) / 2
    way = keys.timed(total, {
        "z": {0: 1.040, 0.08: 1.040, 0.80: 0.47, 0.90: 0.47, 1.34: 1.03, up: 1.085, 1.62: 1.06, 1.78: 1.040, down: 1.040, 2.30: 1.01, 2.60: 1.040},
        "pitch": {0: 2, 0.08: 2, 0.80: 24, 0.90: 24, 1.34: 3, up: -2, 2.0: 0, 2.30: 4, 2.60: 2}, "gaze": {0: 2, 0.80: -4, 1.40: -18, 1.80: -20, 2.1: -14, 2.5: 2}, "tip": {0: 0, 1.26: 0, up: 26, 1.70: 0},
        "carry": {0: 1, 1.10: 1, 1.30: 0, 2.20: 0, 2.42: 1}, "ball": {1.10: (-0.345, 1.30), 1.30: (-0.372, 1.66), up: high, down: high, 2.20: (-0.350, 1.82), 2.42: (-0.310, 1.50)},
        "hand": {0: high, up: high, 1.62: (-0.230, 2.140), 1.90: (-0.230, 2.140), down: high}, "turn": {0: 150, 1.20: 154, up: 190, down: 190, 2.45: 150}, "pole": {0: (0.55, 0.15, -1), 1.15: (0.55, 0.1, -1), up: (0.5, -0.8, -0.2), down: (0.5, -0.8, -0.2), 2.42: (0.55, 0.15, -1)},
        "work": {0: 0.5, 0.5: 0.6, 0.9: 1, up: 1, 1.8: 0.5, 2.4: 0.6},
    })

    def pose(P, t):
        v, now = way(t), t * total

        def hold():
            here = Vector((0, *v["ball"])).lerp(kit.on_body(P, "spine_03", (0, 0.027, 1.515)) + Vector((0, -0.335, 0.03)), v["carry"])  # under the chin, the elbows below it
            grip, flying = here, up < now < down
            if flying:  # thrown: up to the wall, and back
                k = (now - top) / (top - up)
                here = Vector((0, mix(far, high[0], abs(k)), high[1] + 0.5 * 9.81 * (top - up) ** 2 * (1 - k * k)))
                grip = Vector((0, *v["hand"]))
            ball_hands(P, grip, r + 0.012 * flying * math.sin(math.pi * min(1, max(0, (now - up) / (down - up)))), v["turn"], 0.52, v["pole"])
            return {ball: kit.Matrix.Translation(here)}, grip
        return man.stand(v, hold)

    return kit.make(ctx, pose, keys.pulse(total, lambda t: way(t)["work"]), ["quads", "glutes", "shoulders"], ["triceps", "core"], P=P, static=[wall], planted=(), camera=Vector((-3.6, -2.3, 0.55)), jerk=keys.FLING, flies=True, soft={"Ball": 0.014}, allow=TOUCH)


def sandbag(ctx):
    """A filled bag from the floor, along the legs and up against the chest."""
    man, r, total, x0, up = Lifter(ctx, 0.15, 14, 25), 0.130, 4.0, 0.3, 0.12  # the handles sit high on its ends
    P, tube = man.P, equipment.tube
    hand = {s: tube(f"Handle_{s}", (SX[s] * x0, -0.075, up), (SX[s] * x0, 0.075, up), equipment.BAR_RADIUS, "rope") for s in "lr"}
    ends = [m for x in (x0, -x0) for y in (0.075, -0.075) for m in (tube("Strap", (x, y, up), (x * 0.70, y * 0.9, up * 0.6), 0.010, "rope"), equipment.ball("Strap", 0.0152, (x, y, up), "rope"))]
    caps = []
    for x in (0.165, -0.165):
        cap = equipment.ball("Sack", r, (0, 0, 0), "pad")
        cap.matrix_world = kit.Matrix.Translation((x, 0, 0)) @ kit.Matrix.Diagonal((0.52, 1, 1, 1))
        caps.append(cap)
    bag = equipment.group("Sandbag", [tube("Sack", (-0.165, 0, 0), (0.165, 0, 0), r, "pad", 64), *caps, *hand.values(), *ends])
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    chest = (0, kit.Shape(ctx, P).front(1.30, 0.14) - r + 0.010, 1.290)

    def take(at, turn, pole, blade=None, lap=0.0):
        def hold():
            thumb = Vector((0, -math.cos(rad(turn)), math.sin(rad(turn))))
            lift = up * Vector((0, thumb.z, -thumb.y))
            aim = man.clear(man.within(Vector((0, *at)) + lift) - lift, r - 0.015).lerp(kit.on_body(P, "spine_03", chest), lap)
            got = [P.hold(s, aim + lift + Vector((SX[s] * x0, 0, 0)), thumb, Vector((SX[s] * pole[0], pole[1], pole[2])), blade=blade).translation for s in "lr"]
            mid = (got[0] + got[1]) / 2 - lift
            lies = kit.Matrix.Translation(mid) @ kit.Matrix.Rotation(-rad(turn), 4, "X")
            return {bag: lies, **{grips[s]: kit.bar_matrix(mid + lift + Vector((SX[s] * x0, 0, 0)), thumb) for s in "lr"}}, mid
        return hold

    low = {"z": 0.50, "pitch": 66, "gaze": 22}
    floor = (-0.335, 0.00)
    low["z"] = man.reach(low, take(floor, 0, (1, 0.8, 0), (0, 6)), r + 0.001)
    way = keys.timed(total, {
        "z": {0: low["z"], 0.25: low["z"], 0.85: 0.90, 1.30: 1.040, 1.9: 1.044, 2.5: 1.044, 2.95: 1.02, 3.75: low["z"]}, "pitch": {0: 66, 0.25: 66, 0.85: 54, 1.30: 10, 1.55: -3, 1.9: -3, 2.5: -3, 2.95: 14, 3.30: 50, 3.75: 66}, "gaze": {0: 22, 1.3: 6, 1.9: 2, 2.5: 2, 3.0: 8, 3.75: 22},
        "at": {0: floor, 0.25: floor, 0.85: (-0.330, 0.36), 1.30: (-0.275, 0.80), 1.55: (-0.310, 1.05), 1.85: (-0.290, 1.27), 2.5: (-0.290, 1.27), 2.75: (-0.310, 1.02), 2.98: (-0.275, 0.80), 3.35: (-0.330, 0.36), 3.75: floor},
        "lap": {0: 0, 1.45: 0, 1.85: 1, 2.5: 1, 2.85: 0}, "turn": {0: 0, 1.25: 0, 1.85: 62, 2.5: 62, 3.0: 0}, "pole": {0: (1, 0.8, 0), 1.25: (1, 0.8, 0), 1.85: (0.7, 0.5, -1), 2.5: (0.7, 0.5, -1), 3.0: (1, 0.8, 0)}, "blade": {0: (0, 6), 1.25: (0, 4), 1.85: (2, 6), 2.5: (2, 6), 3.75: (0, 6)},
        "work": {0: 0.6, 0.3: 1, 1.6: 1, 2.0: 0.7, 2.5: 0.55, 3.6: 0.65},
    })

    def pose(P, t):
        v = way(t)
        return man.stand(v, take(v["at"], v["turn"], v["pole"], v["blade"], v["lap"]))

    return kit.make(ctx, pose, keys.pulse(total, lambda t: way(t)["work"]), ["glutes", "back"], ["hams", "quads", "biceps", "core"], P=P, held=[kit.Held(s, hand[s], grips[s]) for s in "lr"], planted=kit.FEET, slack=0.006, camera=CAMERA, jerk=12, soft={"Sack": 0.025}, allow=TOUCH)
