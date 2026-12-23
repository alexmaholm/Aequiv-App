"""From standing to a plank on the floor and back up: burpees, and the presses that start with one."""
import math

import equipment
import hands
import keys
import kit
from gait import CAMERA, TOUCH
from keys import soles
from kit import LEFT, SX, Vector, mix

SPOT, BACK, TIP = -0.375, 1.020, 60  # where the wrists stand, the ankles in the plank (as if flat), the heels up there
PLANK, LOW = (-0.005, 0.440), (-0.050, 0.238)  # the hips in the plank with straight arms, and at the bottom of a push-up
WORK, HELP = ["quads", "chest", "core"], ["shoulders", "triceps", "glutes", "calves"]
WALK = [("hand", "leg"), ("arm", "leg"), ("hand", "torso")]


def wrist_height(ctx, P):
    """The wrist over the floor with the palm flat on it."""
    skin = kit.Skin(ctx, P)
    hands.use(P, "flat")
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    high = skin.under("hand_l", *kit.HAND) - 0.001
    P.reset()
    return high


def over_floor(a, b, upper, lower, pole, least):
    """`pole`, turned just enough that the elbow or knee of a limb from `a` to `b` stays `least` over the floor."""
    d, u = (b - a).length, (b - a).normalized()
    x = (upper ** 2 + d * d - lower ** 2) / (2 * d)
    middle, r = a + x * u, math.sqrt(max(1e-9, upper ** 2 - x * x))
    p, up = (pole - pole.dot(u) * u).normalized(), kit.UP - kit.UP.dot(u) * u
    if middle.z + r * p.z >= least:
        return p
    share = min(1.0, (least - middle.z) / (r * up.length))
    up.normalize()
    return share * up + math.sqrt(1 - share * share) * (p - p.dot(up) * up).normalized()


def stand(P, side, wide, y, up, tip, toes, knee, sole, ground=0.0):
    """The foot on its place, or on its way there with the knee kept off the floor. `ground` is the height of what is
    under the foot, where its toes lie flat."""
    up = max(0.0, up) + sole(tip)
    a, ankle, s = P.head(f"thigh_{side}"), keys.tipped(P, side, wide, y, up, tip, toes), SX[side]
    p = over_floor(a, ankle, P.length[f"thigh_{side}"], P.length[f"calf_{side}"], Vector((s * knee[0], knee[1], knee[2])), 0.090)
    keys.step(P, side, wide, y, up - ground, tip, toes, knee=(s * p.x, p.y, p.z), ground=ground)


def table(push=False, at=0.0):
    """The keys of one burpee in seconds, standing with the ankles at y = `at`: (keys, when both feet are back under the
    hips and the hands leave the floor)."""
    p = 0.75 if push else 0.0  # the push-up takes this much longer
    a = lambda y, z: (y + at, z)
    out, land, off, back = 0.55, 0.88, 1.14 + p, 1.44 + p  # the feet leave the floor and come down, both ways
    down = {1.03: a(*PLANK), 1.10: a(*PLANK)}
    pitch = {1.03: 73, 1.10: 73}
    if push:
        down = {1.01: a(*PLANK), 1.08: a(*PLANK), 1.40: a(*LOW), 1.48: a(*LOW), 1.80: a(*PLANK), 1.85: a(*PLANK)}
        pitch = {1.01: 73, 1.08: 73, 1.40: 88, 1.48: 88, 1.80: 73, 1.85: 73}
    return {
        "hip": {0: a(0.0, 1.042), 0.10: a(0.0, 1.042), 0.46: a(0.100, 0.500), 0.56: a(0.090, 0.505), 0.72: a(0.045, 0.585), land: a(0.0, 0.430), **down, off + 0.15: a(0.045, 0.600), back: a(0.110, 0.520), back + 0.13: a(0.110, 0.505)},
        "pitch": {0: 1, 0.10: 1, 0.46: 72, 0.56: 76, 0.72: 96, land: 74, **pitch, off + 0.15: 97, back: 74, back + 0.13: 64},
        "flex": {0: 0, 0.10: 0, 0.46: 20, 0.56: 15, 0.72: 0, land: 0, off: 0, off + 0.15: 2, back: 18, back + 0.13: 20, back + 0.45: 0}, "gaze": {0: 0, 0.46: 44, land: 66, off: 66, back + 0.13: 30},
        "y": {0: at, out: at, land: at + BACK, off: at + BACK, back: at}, "up": {0: 0, out: 0, 0.71: 0.10, land: 0, off: 0, off + 0.15: 0.12, back: 0},
        "tip": {0: 0, 0.42: 22, out: 42, land: TIP, off: TIP, off + 0.15: 58, back: 26, back + 0.11: 12},
        "ahead": {0: 0, 0.30: 34, back + 0.15: 30}, "out": {0: 12, back + 0.15: 10}, "bend": {0: 14, 0.30: 24, back + 0.15: 24}, "plant": {0: 0, 0.16: 0, 0.44: 1, back + 0.05: 1, back + 0.23: 0},
    }, back + 0.13


def join(*tables):
    names = {n for t in tables for n in t}
    return {n: {k: v for t in tables for k, v in t.get(n, {}).items()} for n in names}


def play(ctx, total, moves, work, muscles=WORK, helping=HELP, at=0.0, still=(), wide=0.150, out=0.180, toes=20, knees=(0.25, 0.85), P=None, wrist=None, flies=True, ground=lambda y: 0.0):
    """`moves` is a table of keys in seconds, or a function of the time 0..1 that gives the values. `ground` is the
    height of what is under a foot whose ankle is at y. `knees`: how far they point out standing and in the squat, where
    they pass outside the arms."""
    P = P or kit.Poser(ctx.rig)
    wrist, sole = wrist or wrist_height(ctx, P), soles(ctx, P, wide)
    way = moves if callable(moves) else keys.timed(total, moves)

    def pose(P, t):
        v = way(t)
        P.reset()
        keys.body(P, (0, *v["hip"]), v["pitch"], flex=v.get("flex", 0.0), side=v.get("side", 0.0), gaze=v["gaze"])
        g = kit.ease(v["plant"])
        hands.blend(P, "loose", "flat", g)
        for side in "lr":
            one = lambda n, d=0.0: v.get(f"{n}_{side}", v.get(n, d))
            under, behind = ground(one("y")), max(0.0, min(1.0, one("y") - at))
            deep = kit.ease(max(0.0, min(1.0, (0.78 - v["hip"][1] + under) / 0.26)))
            stand(P, side, wide, one("y"), one("up"), one("tip"), mix(toes, 7, behind), (mix(mix(*knees, deep), 0.05, behind), -1, 0), sole, under)
            keys.arm(P, side, one("out"), one("ahead"), one("bend"), 4)
            keys.plant(P, side, g, (out, at + one("spot", SPOT), wrist + max(0.0, one("lift"))), pole=(0.55, 1.0, 0.35))
        return {}

    return kit.make(ctx, pose, keys.pulse(total, keys.track({k / total: w for k, w in work.items()})), muscles, helping, P=P, static=still, camera=CAMERA, planted=(), allow=[*TOUCH, *WALK], jerk=keys.FLING, flies=flies)


def burpee(ctx, push=False):
    """Hands to the floor, the feet jump back to a plank and in again, and up into a jump."""
    first, t = table(push)
    up, down, high = t + 0.30, t + 0.74, 0.235
    fly = keys.flight(up, down, high)
    jump = {
        "hip": {t + 0.15: (0.08, 0.76), **{k: (-0.005, 1.090 + z) for k, z in fly.items()}, down + 0.16: (0.075, 0.86), down + 0.48: (0.0, 1.035)}, "pitch": {t + 0.15: 32, up: 4, (up + down) / 2: -2, down: 3, down + 0.16: 24, down + 0.48: 1},
        "gaze": {t + 0.15: 12, up: -4, down: 0, down + 0.16: 8, down + 0.48: 0}, "up": {up: 0, **{k: max(0.0, z) for k, z in fly.items()}, down + 0.05: 0}, "tip": {t + 0.18: 0, up: 44, (up + down) / 2: 56, down: 34, down + 0.09: 0},
        "ahead": {t + 0.14: 44, up: 128, up + 0.12: 166, down - 0.08: 164, down + 0.10: 80, down + 0.42: 4}, "out": {up: 10, down + 0.42: 12}, "bend": {up: 30, up + 0.12: 14, down + 0.10: 34, down + 0.42: 14},
    }
    return play(ctx, down + 0.66, join(first, jump), {0: 0.45, 0.5: 0.8, t: 1, up: 1, down: 0.7, down + 0.5: 0.45})


def on_box(ctx):
    """A burpee, and the jump ends on a box; one foot after the other steps down again."""
    at, far, top = 0.240, -0.640, 0.42
    first, t = table(False, at)
    first = {**first, "ahead": {0: 0, 0.30: 34, t - 0.08: 10}}  # the hands leave the floor close to the body, clear of the box
    box = equipment.group("Box", [equipment.block("BoxBody", (0.74, 0.52, top), (0, far - 0.045, top / 2), "wood", 0.012)])
    up, land = t + 0.28, t + 0.80
    stand, off = land + 0.50, land + 0.85
    jump = {
        "hip": {t + 0.14: (at + 0.075, 0.76), up: (at - 0.06, 1.095), up + 0.18: (at - 0.42, 1.36), up + 0.36: (far + 0.21, 1.37), land: (far + 0.085, 1.16), land + 0.14: (far + 0.075, 1.07), stand: (far, top + 1.040), off: (far, top + 1.040),
                off + 0.34: (far + 0.13, top + 0.89), off + 0.66: (far + 0.40, 1.10), off + 0.98: (at - 0.22, 1.03), off + 1.30: (at - 0.05, 1.03), off + 1.55: (at, 1.042)},
        "pitch": {t + 0.14: 36, up: 9, up + 0.24: 15, land: 34, land + 0.14: 36, stand: 2, off: 1, off + 0.36: 17, off + 0.70: 10, off + 1.3: 1}, "gaze": {t + 0.14: 8, up: 10, land: 16, stand: 0, off: 6, off + 0.40: 24, off + 0.8: 16, off + 1.3: 0},
        "ahead": {t + 0.04: 10, t + 0.12: 16, up: 62, up + 0.20: 104, land: 62, stand: 4, off: 6, off + 0.5: 22, off + 1.2: 2}, "out": {up: 14, off + 0.5: 26, off + 0.9: 26, off + 1.3: 12}, "bend": {t + 0.12: 24, up: 48, up + 0.20: 26, land: 40, stand: 14, off + 0.5: 26, off + 1.2: 14},
        "y": {up: at}, "up": {up: 0}, "tip": {t + 0.17: 0, up: 44},
    }
    both = {"y": {up + 0.18: at - 0.32, up + 0.36: far + 0.20, land: far}, "up": {up + 0.18: 0.34, up + 0.36: top + 0.14, land: top}, "tip": {up + 0.18: 40, up + 0.38: 8, land: 0}}
    right = {"y": {off: far, off + 0.22: far + 0.27, off + 0.34: far + 0.45, off + 0.52: far + 0.60, off + 0.62: far + 0.60, off + 1.06: far + 0.60, off + 1.32: at}, "up": {off: top, off + 0.18: top + 0.07, off + 0.34: top + 0.02, off + 0.48: 0.20, off + 0.64: 0.0, off + 1.06: 0.0, off + 1.18: 0.05, off + 1.32: 0.0},
             "tip": {off: 0, off + 0.22: 30, off + 0.46: 36, off + 0.70: 22, off + 0.90: 0, off + 1.10: 10, off + 1.32: 0}}
    left = {"y": {off + 0.60: far, off + 0.84: far + 0.40, off + 1.06: at}, "up": {off + 0.60: top, off + 0.78: top + 0.05, off + 0.94: 0.17, off + 1.08: 0.0}, "tip": {off + 0.34: 0, off + 0.58: 26, off + 0.84: 32, off + 1.08: 8, off + 1.2: 0}}
    moves = join(first, jump)
    for side, last in (("r", right), ("l", left)):
        for n in ("y", "up", "tip"):
            moves[f"{n}_{side}"] = {**{k: x for k, x in moves[n].items()}, **both[n], **last[n]}
    return play(ctx, off + 1.75, moves, {0: 0.45, 0.5: 0.8, t: 1, land: 1, stand: 0.6, off + 0.5: 0.6, off + 1.6: 0.45}, ["quads", "glutes", "chest"], ["shoulders", "triceps", "calves", "core"], at=at, still=[box], ground=lambda y: top * kit.ease((far + 0.40 - y) / 0.25))


BELL, APART = max(p[1] for p in equipment.PLATES) + 0.0005, 0.215  # a dumbbell's middle over the floor, and how far to the side


def with_bells(ctx, total, moves, work, muscles, helping):
    """A dumbbell in each hand all the way. Off the floor a hand is given by its arm: `turn` degrees ahead of hanging,
    `reach` as a share of the whole arm and `aside` metres from the middle; `roll` turns the thumb from ahead (0) past up
    (90) to behind (180). `plant` brings it to its place on the floor, `row` from there up to the hip."""
    P = kit.Poser(ctx.rig)
    P.give = 0.018
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    long = P.length["upperarm_l"] + P.length["lowerarm_l"] + 0.075
    sole = soles(ctx, P, 0.13)
    way = keys.timed(total, moves)

    def pose(P, t):
        v, out = way(t), {}
        P.reset()
        keys.body(P, (v.get("sway", 0.0), *v["hip"]), v["pitch"], flex=v.get("flex", 0.0), twist=v.get("twist", 0.0), gaze=v["gaze"])
        for side in "lr":
            apart, deep = (v["wide"] - 0.13) / 0.17, kit.ease(max(0.0, min(1.0, (1.0 - v["hip"][1]) / 0.44))) * (1 - max(0.0, min(1.0, v["y"])))
            stand(P, side, v["wide"], v["y"], v["up"], v["tip"], mix(6, 24 + 3 * deep, apart), (mix(0.06, mix(0.42, 0.80, deep), apart), -1, 0), sole)
        middle = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
        for side in "lr":
            one = lambda n, d=0.0: v.get(f"{n}_{side}", v.get(n, d))
            x, a, roll, g, s = SX[side], kit.rad(v["turn"]), kit.rad(v["roll"]), v["plant"], one("row")
            free = Vector((x * v["aside"], middle.y - long * v["reach"] * math.sin(a), middle.z - long * v["reach"] * math.cos(a)))
            spot = kit.mixv((x * APART, SPOT, BELL), (x * 0.270, SPOT + 0.255, BELL + 0.330), s) + Vector((0, 0.05 * math.sin(math.pi * s), 0))
            thumb = Vector((0, -math.cos(roll), math.sin(roll)))
            pole = kit.mixv(v["pole"], (0.35 - 0.10 * s, 1 - 0.65 * s, 0.1 + 0.9 * s), g)
            at = P.hold(side, free.lerp(spot, g), thumb, Vector((x * pole.x, pole.y, pole.z))).translation
            out[gear[side]] = kit.bar_matrix(at, thumb)
        return out

    return kit.make(ctx, pose, keys.pulse(total, keys.track({k / total: w for k, w in work.items()})), muscles, helping, P=P, held=kit.each_held(gear), planted=(), camera=CAMERA, allow=[*TOUCH, *WALK, ("arm", "torso")], jerk=keys.FLING, flies=True)


def devil(ctx):
    """A push-up on two dumbbells, the feet jump in outside them, and the weights swing between the legs and on over the head."""
    return with_bells(ctx, 5.2, {
        "hip": {0: (0.0, 1.030), 0.25: (0.0, 1.030), 0.62: (0.025, 1.00), 0.95: (0.14, 0.86), 1.40: (0.140, 0.540), 1.50: (0.130, 0.540), 1.62: (0.060, 0.580), 1.74: (0.0, 0.435), 1.90: PLANK, 2.24: LOW, 2.32: LOW, 2.66: PLANK, 2.72: PLANK, 2.90: (0.070, 0.600), 3.08: (0.150, 0.550),
                3.36: (0.235, 0.820), 3.46: (0.225, 0.850), 3.74: (0.050, 1.00), 3.95: (-0.010, 1.045), 4.25: (0.0, 1.030)},
        "pitch": {0: 0, 0.25: 0, 0.62: 8, 0.95: 38, 1.40: 70, 1.50: 74, 1.62: 93, 1.74: 74, 1.90: 73, 2.24: 88, 2.32: 88, 2.66: 73, 2.72: 73, 2.90: 92, 3.08: 74, 3.36: 74, 3.46: 72, 3.74: 22, 3.95: -5, 4.25: 0}, "flex": {0: 0, 0.62: 0, 1.40: 15, 1.50: 12, 1.74: 0, 2.76: 0, 3.08: 12, 3.46: 0}, "gaze": {0: 0, 0.25: 0, 1.40: 46, 1.9: 66, 2.72: 66, 3.1: 50, 3.46: 40, 3.95: -4, 4.3: 0},
        "wide": {0: 0.30, 1.50: 0.30, 1.74: 0.13, 2.76: 0.13, 3.02: 0.30}, "y": {0: 0, 1.50: 0, 1.74: BACK, 2.76: BACK, 3.02: 0}, "up": {0: 0, 1.50: 0, 1.62: 0.09, 1.74: 0, 2.76: 0, 2.89: 0.12, 3.02: 0}, "tip": {0: 0, 1.32: 0, 1.50: 36, 1.74: TIP, 2.76: TIP, 2.89: 60, 3.02: 22, 3.14: 0},
        "plant": {0: 0, 1.10: 0, 1.42: 1, 3.06: 1, 3.26: 0}, "aside": {0: 0.215, 0.7: 0.235, 1.10: 0.200, 3.10: 0.150, 3.34: 0.076, 3.50: 0.076, 3.70: 0.106, 4.05: 0.215},
        "turn": {0: 179, 0.25: 179, 0.62: 88, 0.86: 38, 1.10: 26, 1.42: 4, 3.10: 0, 3.36: -26, 3.44: -27, 3.72: 42, 3.92: 112, 4.12: 176, 4.35: 179}, "reach": {0: 1.0, 0.25: 1.0, 0.62: 0.62, 0.92: 0.94, 1.12: 1.0, 3.44: 1.0, 3.70: 0.92, 3.92: 0.86, 4.14: 1.0},
        "roll": {0: 180, 0.25: 180, 0.65: 100, 1.05: 14, 1.42: 0, 3.10: 0, 3.40: -20, 3.72: 45, 3.92: 118, 4.14: 180}, "pole": {0: (0.4, -1, 0.0), 0.30: (0.4, -1, -0.1), 0.62: (0.8, 0.1, -1), 1.0: (0.8, 0.8, 0.0), 3.44: (0.8, 0.8, 0.0), 3.76: (1, 0.3, 0.1), 3.96: (0.8, -0.5, -0.5), 4.14: (0.4, -1, 0.0)},
    }, {0: 0.6, 0.3: 0.5, 1.5: 0.6, 2.2: 0.8, 2.6: 1, 3.1: 0.7, 3.5: 1, 4.0: 1, 4.6: 0.6}, ["shoulders", "glutes", "chest"], ["hams", "quads", "triceps", "core", "back"])


def man_maker(ctx):
    """A push-up on two dumbbells, a row with each arm, the feet jump in, and the weights go to the shoulders and over the head."""
    return with_bells(ctx, 8.4, {
        "hip": {0: (0.0, 1.040), 0.35: (0.0, 1.040), 0.75: (0.13, 0.88), 1.20: (0.140, 0.540), 1.30: (0.130, 0.540), 1.42: (0.060, 0.580), 1.54: (0.0, 0.435), 1.70: PLANK, 2.06: LOW, 2.14: LOW, 2.50: PLANK, 4.70: PLANK, 4.88: (0.070, 0.600), 5.06: (0.150, 0.550),
                5.50: (0.120, 0.88), 5.74: (0.010, 1.030), 5.96: (0.060, 0.93), 6.06: (0.060, 0.93), 6.40: (0.0, 1.040)},
        "pitch": {0: 0, 0.35: 0, 0.75: 40, 1.20: 70, 1.30: 74, 1.42: 93, 1.54: 74, 1.70: 73, 2.06: 88, 2.14: 88, 2.50: 73, 4.70: 73, 4.88: 92, 5.06: 74, 5.50: 40, 5.74: 2, 5.96: 10, 6.06: 10, 6.40: 0}, "flex": {0: 0, 0.50: 0, 1.20: 15, 1.30: 12, 1.54: 0, 4.72: 0, 5.06: 12, 5.50: 0}, "gaze": {0: 0, 0.35: 0, 1.20: 46, 1.7: 66, 4.70: 66, 5.1: 50, 5.8: 4, 6.4: 0},
        "sway": {0: 0, 2.52: 0, 2.72: 0.035, 3.20: 0.035, 3.52: -0.035, 4.26: -0.035, 4.56: 0},
        "wide": {0: 0.30, 1.30: 0.30, 1.54: 0.22, 4.72: 0.22, 4.98: 0.30}, "y": {0: 0, 1.30: 0, 1.54: BACK, 4.72: BACK, 4.98: 0}, "up": {0: 0, 1.30: 0, 1.42: 0.09, 1.54: 0, 4.72: 0, 4.85: 0.12, 4.98: 0}, "tip": {0: 0, 1.12: 0, 1.30: 36, 1.54: TIP, 4.72: TIP, 4.85: 60, 4.98: 22, 5.10: 0},
        "plant": {0: 0, 0.86: 0, 1.22: 1, 5.06: 1, 5.36: 0}, "row_r": {0: 0, 2.62: 0, 2.98: 1, 3.06: 1, 3.42: 0}, "row_l": {0: 0, 3.62: 0, 3.98: 1, 4.06: 1, 4.42: 0},
        "aside": {0: 0.314, 0.36: 0.316, 0.54: 0.334, 0.74: 0.250, 0.92: 0.200, 5.15: 0.200, 5.50: 0.215, 5.90: 0.225, 6.8: 0.215, 7.2: 0.215, 7.70: 0.250, 7.94: 0.330, 8.16: 0.314}, "turn": {0: 2, 0.30: 3, 0.56: 17, 0.80: 22, 1.0: 24, 1.22: 4, 5.08: 4, 5.30: 22, 5.50: 24, 5.74: 50, 5.92: 112, 6.10: 116, 6.45: 128, 6.85: 179, 7.15: 179, 7.55: 116, 7.78: 50, 8.05: 8},
        "reach": {0: 1.0, 5.55: 1.0, 5.74: 0.72, 5.92: 0.44, 6.12: 0.42, 6.42: 0.50, 6.85: 1.0, 7.15: 1.0, 7.50: 0.46, 7.60: 0.44, 7.80: 0.70, 8.05: 1.0}, "roll": {0: 0, 5.40: 0, 5.72: 80, 5.92: 170, 6.12: 180, 7.52: 180, 7.76: 86, 8.05: 0},
        "pole": {0: (0.7, 0.9, 0), 5.50: (0.7, 0.9, 0), 5.74: (0.35, 0.8, -0.8), 5.94: (0.25, -0.2, -1), 6.42: (0.3, -0.6, -0.8), 6.85: (0.4, -1, 0), 7.15: (0.4, -1, 0), 7.50: (0.25, -0.2, -1), 7.80: (0.35, 0.8, -0.8), 8.05: (0.7, 0.9, 0)},
    }, {0: 0.5, 1.3: 0.6, 2.1: 0.8, 2.5: 1, 3.0: 1, 3.5: 0.7, 4.0: 1, 4.7: 0.7, 5.5: 1, 6.8: 1, 7.6: 0.6}, ["shoulders", "chest", "back"], ["triceps", "biceps", "quads", "glutes", "core"])


def inchworm(ctx):
    """The hands to the floor in front of the feet, step by step out to a plank and the same way back. The legs lean ahead
    from the feet and the arms back from the hands; the hips are where the trunk fits in between."""
    P = kit.Poser(ctx.rig)
    wrist, wide, long = wrist_height(ctx, P), 0.110, 0.522

    def parts(v):
        """The ankles, the trunk from hips to shoulders, and the shoulders as seen from the hands: all as (y, z)."""
        P.reset()
        keys.body(P, (0, 0, 1.0), flex=v["flex"])
        for s in "lr":
            P.blade(s, v["blade"], 4)
        top, foot = (P.head("upperarm_l") + P.head("upperarm_r")) / 2 - P.hip_middle(), keys.tipped(P, "l", wide, 0.0, 0.0, v["tip"], 7)
        lean = kit.rad(v["lean"])
        r = long - 0.08 * math.sin(lean)  # the hand in front still reaches
        return Vector((foot.y, foot.z)), Vector((top.y, top.z)), Vector((r * math.sin(lean), wrist + r * math.cos(lean)))

    plank, near, beat, first = {"flex": 0, "blade": 2, "tip": 60, "leg": 0.966, "lean": 1}, -0.440, 0.21, 1.10
    a, top, c = parts(plank)
    far = a.x - c.x - math.sqrt((math.sqrt(plank["leg"] ** 2 - 0.05 ** 2) + math.sqrt(top.length ** 2 - 0.05 ** 2)) ** 2 - (c.y - a.y) ** 2)  # as good as straight
    half = (far - near) / 6
    steps = [near + half * min(i + 1, 6) for i in range(7)]  # where each step of a hand ends: right, left, right ...
    there = first + 7 * beat
    spot, lift = {s: {0: near, first: near} for s in "lr"}, {s: {0: 0, first: 0} for s in "lr"}
    for i, y in enumerate(steps):
        s, t = "rl"[i % 2], first + i * beat
        spot[s] = {**spot[s], round(t, 4): steps[i - 2] if i > 1 else near, round(t + beat, 4): y}
        lift[s] = {**lift[s], round(t, 4): 0, round(t + beat / 2, 4): 0.045, round(t + beat, 4): 0}
    mean = {0: near, first: near, **{first + i * beat: near + half * (i - 0.5) for i in range(1, 7)}, there: far}

    def meet(v):
        """`v` with the hips and the trunk's lean: the legs `leg` long, the arms `lean` degrees back from the hands."""
        a, top, c = parts(v)
        c, leg = c + Vector((v["mean"], 0)), v["leg"]
        d = (c - a).length
        u, x = (c - a) / d, (d * d + leg * leg - top.length_squared) / (2 * d)
        at = a + x * u + math.sqrt(max(0.0, leg * leg - x * x)) * Vector((u.y, -u.x))
        pitch = math.degrees(math.atan2(at.x - c.x, c.y - at.y) - math.atan2(-top.x, top.y))
        return {**v, "hip": tuple(at), "pitch": pitch, "side": 5 * (v["spot_l"] - v["spot_r"]) / half}

    table = {
        "flex": {0: 0, 0.15: 0, 0.62: 30, first: 70, first + 2 * beat: 50, first + 5 * beat: 12, there: plank["flex"]}, "blade": {0: 22, first: 22, first + 3 * beat: 16, there: plank["blade"]},
        "gaze": {0: 0, 0.15: 2, 0.62: 70, first: 118, there: 68}, "leg": {0: 0.830, first: 0.830, first + 3 * beat: 0.950, there: plank["leg"]}, "lean": {0: 24, first: 24, first + 3 * beat: 17, there: plank["lean"]},
        "tip": {0: 0, first + 2.4 * beat: 0, there: plank["tip"]}, "mean": mean, "spot_l": spot["l"], "spot_r": spot["r"], "lift_l": lift["l"], "lift_r": lift["r"], "plant": {0: 0, 0.30: 0, first - 0.06: 1},
        "out": {0: 12, first: 8}, "ahead": {0: 0, 0.60: 58, first: 42}, "bend": {0: 14, 0.6: 10},
    }
    fold = meet({n: k.get(first, 0) for n, k in table.items()})
    table = {**table, "hip": {0: (0.0, 1.042), 0.15: (0.0, 1.042), 0.62: (0.115, 0.985), first: fold["hip"]}, "pitch": {0: 1, 0.15: 1, 0.62: 62, first: fold["pitch"]}}
    middle = there + 0.22  # the clip runs back the same way from here
    total = 2 * middle
    out_and = keys.timed(total, {n: {**k, middle: k[max(k)]} if len(k) > 1 else k for n, k in table.items()})

    def moves(t):
        t = min(t, 1 - t)
        return meet(out_and(t)) if t * total > first else out_and(t)

    return play(ctx, total, moves, {0: 0.45, first: 0.7, there: 1, middle + 0.3: 1, total - first: 0.7}, ["core", "shoulders"], ["hams", "chest", "triceps"], wide=wide, out=0.245, toes=7, knees=(0.18, 0.18), P=P, wrist=wrist, flies=False)


def build(entry, ctx):
    make = {"burpee.base.none": burpee, "burpee.pushup.none": lambda c: burpee(c, push=True), "burpee.burpeebox.none": on_box,
            "ohp.devil.dumbbell": devil, "ohp.manmaker.dumbbell": man_maker}.get(entry["key"])
    if not make:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return make(ctx)
