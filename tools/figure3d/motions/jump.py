"""Jumps from both feet: on the spot, up on a box, forward, with the knees to the chest, and over a rope."""
import math

import equipment
import hands
import keys
import kit
from gait import CAMERA, TOUCH
from kit import SX, Vector, mix
from motions.burpee import soles

LEGS, HELP = ["quads", "glutes", "calves"], ["hams", "core"]


def leap(ctx, table, seconds, muscles=LEGS, helping=HELP, still=(), camera=CAMERA, wide=0.125, touch=(), ground=lambda y: 0.0):
    """A table of keys played on the figure, its weight kept over the feet by `hip`'s own keys."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    way, sole = keys.tracks(table), soles(ctx, P, wide)

    def pose(P, t):
        v = way(t)
        y, z = v["hip"]
        P.reset()
        keys.body(P, (0, y, z), v["pitch"], flex=v.get("flex", 0.0), gaze=v.get("gaze", 0.0))
        for side in "lr":
            one = lambda n: v.get(f"{n}_{side}", v.get(n, 0.0))
            under = ground(one("y"))  # the height of what the foot is over: its toes lie flat there
            keys.step(P, side, wide, one("y"), max(0.0, one("up")) + sole(one("tip")) - under, one("tip"), 9, knee=(0.16, -1, 0.05), ground=under)
            keys.arm(P, side, one("out"), one("ahead"), one("bend"), one("across"), lean=v["pitch"] * 0.5)
        return {}

    return kit.make(ctx, pose, kit.cycle(seconds), muscles, helping, P=P, static=still, camera=camera, planted=(), allow=[*TOUCH, *touch], jerk=keys.FLING, flies=True)


def squat_jump(ctx):
    up, down, high = 0.475, 0.675, 0.27
    return leap(ctx, {
        "hip": {0: (0.0, 1.040), 0.10: (0.02, 0.985), 0.27: (0.125, 0.585), 0.33: (0.128, 0.580), 0.40: (0.07, 0.80), **{t: (-0.01, z) for t, z in keys.flight(up, down, high, 1.095).items()}, 0.735: (0.055, 0.90), 0.80: (0.085, 0.80), 0.92: (0.01, 1.030)},
        "pitch": {0: 1, 0.27: 40, 0.33: 41, 0.42: 22, up: 4, 0.575: 0, down: 6, 0.80: 27, 0.94: 2}, "gaze": {0: 0, 0.30: 14, 0.5: -6, 0.80: 8},
        "up": {0: 0, up: 0, **{t: max(0.0, z) for t, z in keys.flight(up, down, high).items()}, 0.70: 0}, "tip": {0: 0, 0.37: 0, up: 44, 0.53: 60, 0.62: 54, down: 36, 0.735: 0},
        "ahead": {0: 4, 0.27: -52, 0.33: -54, 0.44: 40, 0.53: 142, 0.60: 146, down: 100, 0.80: 18, 0.92: 6}, "out": {0: 12, 0.30: 14, 0.55: 12}, "bend": {0: 14, 0.30: 18, 0.42: 44, 0.56: 12, 0.80: 34}, "across": {0: 4},
    }, 2.4)


def tuck_jump(ctx):
    up, down, high = 0.30, 0.70, 0.34
    fly = keys.flight(up, down, high)
    return leap(ctx, {
        "hip": {0: (0.045, 0.865), 0.10: (0.07, 0.800), 0.20: (0.035, 0.93), **{t: (0.0, 1.095 + z) for t, z in fly.items()}, 0.85: (0.02, 0.965)},
        "pitch": {0: 20, 0.10: 26, up: 5, 0.50: 12, down: 7}, "flex": {0: 4, up: 0, 0.50: 20, down: 2}, "gaze": {0: 6, up: 0, 0.50: 10, down: 6},
        "up": {0: 0, up: 0, 0.36: 0.20, 0.42: 0.46, 0.50: 0.62, 0.58: 0.46, 0.64: 0.20, down: 0}, "y": {0: 0, up: 0, 0.42: -0.05, 0.50: -0.08, 0.58: -0.05, down: 0}, "tip": {0: 0, 0.18: 0, up: 44, 0.40: 52, 0.50: 34, 0.62: 42, down: 34, 0.80: 0},
        "ahead": {0: 6, 0.10: -18, up: 38, 0.44: 66, 0.54: 66, down: 40}, "out": {0: 16, 0.5: 20}, "bend": {0: 54, 0.10: 46, up: 66, 0.50: 40, down: 62}, "across": {0: 10},
    }, 1.45, muscles=["quads", "calves", "abs"], helping=["glutes", "hams"], touch=[("arm", "leg"), ("hand", "leg")])


def box_jump(ctx):
    """Up with both feet, stand tall, and step down again one foot at a time."""
    top, far = 0.42, -0.70
    box = equipment.group("Box", [equipment.block("BoxBody", (0.74, 0.52, top), (0, far - 0.045, top / 2), "wood", 0.012)])
    clip = leap(ctx, {
        "hip": {0: (0.0, 1.040), 0.09: (0.11, 0.74), 0.125: (0.112, 0.725), 0.16: (0.03, 0.93), 0.185: (-0.05, 1.10), 0.235: (-0.34, 1.33), 0.285: (-0.58, 1.34), 0.325: (-0.63, 1.17), 0.36: (-0.625, 1.08), 0.40: (-0.625, 1.09), 0.50: (far, top + 1.040), 0.60: (far, top + 1.040),
                0.68: (far + 0.12, top + 0.90), 0.755: (-0.30, 1.13), 0.82: (-0.10, 1.03), 0.90: (-0.02, 1.02), 0.96: (0.0, 1.040)},
        "pitch": {0: 1, 0.10: 36, 0.125: 36, 0.185: 8, 0.25: 14, 0.33: 34, 0.40: 34, 0.50: 2, 0.60: 1, 0.70: 16, 0.80: 10, 0.92: 2}, "gaze": {0: 0, 0.10: 8, 0.20: 12, 0.36: 14, 0.50: 0, 0.60: 6, 0.70: 22, 0.80: 16, 0.92: 0},
        "y": {0: 0, 0.185: 0, 0.24: -0.22, 0.285: -0.55, 0.325: far, 0.62: far}, "up": {0: 0, 0.185: 0, 0.235: 0.38, 0.27: top + 0.14, 0.325: top, 0.62: top}, "tip": {0: 0, 0.15: 0, 0.185: 44, 0.24: 40, 0.29: 6, 0.325: 0, 0.62: 0},
        "y_r": {0: 0, 0.185: 0, 0.24: -0.22, 0.285: -0.55, 0.325: far, 0.61: far, 0.67: -0.32, 0.73: 0.02, 0.76: 0.02}, "up_r": {0: 0, 0.185: 0, 0.235: 0.38, 0.27: top + 0.14, 0.325: top, 0.61: top, 0.66: top + 0.05, 0.705: 0.20, 0.755: 0.0}, "tip_r": {0: 0, 0.15: 0, 0.185: 44, 0.24: 40, 0.29: 6, 0.325: 0, 0.60: 0, 0.66: 30, 0.72: 36, 0.775: 24, 0.83: 0},
        "y_l": {0: 0, 0.185: 0, 0.24: -0.22, 0.285: -0.55, 0.325: far, 0.775: far, 0.83: -0.32, 0.89: 0.0}, "up_l": {0: 0, 0.185: 0, 0.235: 0.38, 0.27: top + 0.14, 0.325: top, 0.775: top, 0.82: top + 0.05, 0.865: 0.16, 0.905: 0.0}, "tip_l": {0: 0, 0.15: 0, 0.185: 44, 0.24: 40, 0.29: 6, 0.325: 0, 0.70: 0, 0.755: 26, 0.82: 30, 0.90: 6, 0.93: 0},
        "ahead": {0: 4, 0.09: -50, 0.125: -52, 0.19: 60, 0.25: 104, 0.33: 62, 0.40: 48, 0.50: 4, 0.62: 6, 0.74: 24, 0.90: 6}, "out": {0: 12, 0.25: 14, 0.72: 18, 0.92: 12}, "bend": {0: 14, 0.12: 18, 0.19: 50, 0.26: 26, 0.36: 40, 0.50: 14, 0.72: 26, 0.92: 14}, "across": {0: 4},
    }, 4.6, still=[box], ground=lambda y: top * kit.ease((far + 0.40 - y) / 0.25))
    return clip


def broad_jump(ctx):
    """A long jump ahead from both feet, then a few easy steps back to where it began."""
    a, b = 0.50, -0.62  # the ankles where it begins and where it lands
    return leap(ctx, {
        "hip": {0: (a, 1.040), 0.10: (a + 0.13, 0.75), 0.135: (a + 0.13, 0.735), 0.17: (a - 0.02, 0.90), 0.20: (a - 0.26, 1.03), 0.245: (0.02, 1.20), 0.29: (-0.24, 1.11), 0.325: (b + 0.20, 0.86), 0.365: (b + 0.09, 0.735), 0.41: (b + 0.07, 0.76), 0.49: (b, 1.035), 0.56: (b, 1.040),
                0.62: (b + 0.10, 1.025), 0.70: (b + 0.42, 1.030), 0.78: (b + 0.76, 1.030), 0.86: (a - 0.10, 1.030), 0.93: (a, 1.035)},
        "pitch": {0: 1, 0.10: 42, 0.135: 44, 0.20: 34, 0.25: 16, 0.30: 26, 0.37: 42, 0.42: 38, 0.50: 2, 0.62: -1, 0.86: -1}, "gaze": {0: 0, 0.12: 6, 0.25: 6, 0.37: 8, 0.50: 0},
        "y_l": {0: a, 0.20: a, 0.25: 0.10, 0.295: -0.44, 0.325: b, 0.58: b, 0.66: b + 0.60, 0.755: b + 0.60, 0.835: a}, "y_r": {0: a, 0.20: a, 0.25: 0.10, 0.295: -0.44, 0.325: b, 0.665: b, 0.745: b + 0.94, 0.845: b + 0.94, 0.915: a},
        "up_l": {0: 0, 0.20: 0, 0.25: 0.34, 0.295: 0.14, 0.325: 0, 0.58: 0, 0.62: 0.05, 0.66: 0, 0.755: 0, 0.795: 0.05, 0.835: 0}, "up_r": {0: 0, 0.20: 0, 0.25: 0.34, 0.295: 0.14, 0.325: 0, 0.665: 0, 0.705: 0.05, 0.745: 0, 0.845: 0, 0.88: 0.03, 0.915: 0},
        "tip_l": {0: 0, 0.155: 0, 0.20: 46, 0.25: 44, 0.295: -8, 0.325: -12, 0.35: 0, 0.56: 0, 0.60: -10, 0.655: 28, 0.70: 0, 0.74: 0, 0.775: -10, 0.83: 22, 0.87: 0}, "tip_r": {0: 0, 0.155: 0, 0.20: 46, 0.25: 44, 0.295: -8, 0.325: -12, 0.35: 0, 0.645: 0, 0.685: -10, 0.74: 28, 0.785: 0, 0.83: 0, 0.865: -6, 0.91: 14, 0.945: 0},
        "ahead": {0: 4, 0.10: -58, 0.135: -60, 0.20: 96, 0.25: 118, 0.31: 84, 0.37: 34, 0.42: 26, 0.50: 4}, "ahead_l": {0: 4, 0.10: -58, 0.135: -60, 0.20: 96, 0.25: 118, 0.31: 84, 0.37: 34, 0.42: 26, 0.50: 4, 0.62: 14, 0.705: -12, 0.795: 14, 0.88: 0}, "ahead_r": {0: 4, 0.10: -58, 0.135: -60, 0.20: 96, 0.25: 118, 0.31: 84, 0.37: 34, 0.42: 26, 0.50: 4, 0.62: -10, 0.705: 14, 0.795: -12, 0.88: 6},
        "out": {0: 12, 0.12: 15, 0.25: 11}, "bend": {0: 14, 0.12: 16, 0.20: 34, 0.26: 16, 0.37: 34, 0.50: 14}, "across": {0: 4},
    }, 4.8)


def rope_line(half, deep, n=40):
    """Points of a turning rope from hand to hand, in its own plane: along X, and `deep` out from the line between the hands."""
    pts = []
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append(Vector((half * math.cos(a) * (0.80 + 0.20 * abs(math.cos(a))), 0, -deep * math.sin(a) ** 0.72)))
    return pts


def skipping(ctx, turns=1):
    """Small hops on the toes, the elbows at the sides; the rope goes round `turns` times a hop."""
    P = kit.Poser(ctx.rig)
    seconds, hop = (0.60, 0.075) if turns == 1 else (0.87, 0.200)
    half, tube, r, high, thumb = 0.420, equipment.tube, 0.0065, 1.060, Vector((0.906, -0.423, 0))
    end = 0.075 * thumb  # where the rope leaves the handle
    grips = {s: equipment.group(f"Handle_{s}", [equipment.cylinder("Shaft", equipment.BAR_RADIUS, 0.15, 0.02, "iron")]) for s in "lr"}
    a, b = (0.20, 0.80) if turns == 1 else (0.17, 0.83)
    low = 1.012
    way = keys.tracks({"z": {0: low, 0.10 if turns == 1 else 0.07: low - 0.012 * turns, **{t: 1.085 + z for t, z in keys.flight(a, b, hop).items()}}, "up": {0: 0, **{t: max(0, z) for t, z in keys.flight(a, b, hop).items()}},
                       "tip": {0: 17, 0.10: 14, a: 37, 0.5: 46, b: 33}})
    under = 0.5 if turns == 1 else 0.25  # when the rope goes under the feet; twice in one hop it is as far from either end
    pts = rope_line(half + end.x, high + way(under)["z"] - low - 0.020)
    rope = equipment.group("JumpRope", [m for a, b in zip(pts, pts[1:]) for m in (tube("Rope", a, b, r, "rubber", 12),)] + [equipment.ball("Rope", r * 1.01, p, "rubber") for p in pts[1:-1]])

    def pose(P, t):
        v, gear = way(t), {}
        P.reset()
        keys.body(P, (0, 0.012, v["z"]), pitch=3, gaze=2)
        for side in "lr":
            x = SX[side]
            keys.step(P, side, 0.085, 0.0, max(0.0, v["up"]), v["tip"], 6, knee=(0.08, -1, 0))
            out = Vector((x * thumb.x, thumb.y, 0))
            at = Vector((x * half, -0.115, high + v["z"] - low))  # the hands go up and down with the body
            P.hold(side, at, out, Vector((x * 0.10, 1, -0.45)), blade=(0, 0))
            gear[grips[side]] = kit.bar_matrix(at, out)
        # straight up as the feet touch the floor, under them as they are highest: forward and down ahead of the figure
        gear[rope] = kit.Matrix.Translation((0, at.y + end.y, at.z)) @ kit.Matrix.Rotation(2 * math.pi * turns * (t - under), 4, "X")
        return gear

    held = kit.each_held(grips)
    return kit.make(ctx, pose, kit.cycle(seconds), ["calves"], ["quads", "forearms", "shoulders"], P=P, held=held, planted=(), camera=CAMERA, allow=TOUCH, jerk=keys.FLING, flies=True)


def build(entry, ctx):
    make = {"jump.base.none": squat_jump, "jump.tuck.none": tuck_jump, "jump.boxjump.none": box_jump, "jump.broad.none": broad_jump, "jump.jumprope.none": skipping,
            "jump.doubleunder.none": lambda c: skipping(c, turns=2)}.get(entry["key"])
    if not make:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return make(ctx)
