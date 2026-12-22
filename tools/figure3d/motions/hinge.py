"""Hinges: the hips travel back, the back stays flat, and the weight slides close along the legs."""
import math

import equipment
import kit
from kit import LEFT, SX, Vector, mix, rad

CAMERA = Vector((-3.1, -2.9, 0.75))  # a little more from the side: the hips' way back shows
LIFT = ["glutes", "hams", "lower_back"]
STEPS = 24
HELP = ["quads", "upper_back", "traps", "forearms"]


def reach(P, half, out):
    """How far under the shoulder joints a straight-armed grip `half` from the middle hangs."""
    r = P.length["upperarm_l"] + P.length["lowerarm_l"] + P.bar_in_hand["l"].translation.length * 0.93
    return math.sqrt(r * r - (half - out) ** 2) * 0.997


def pull(ctx, gear_radius, low, half, lean, width, toes, two=None, plate=0.225, kilos=80, knees=9.7, gap=0.016, muscles=LIFT, helping=HELP):
    """From the bar's lowest height `low` up to standing. `lean(u)` gives the trunk for the bar's way up, u 0..1;
    `knees` is the least the knees are bent on the way down, `gap` the air between bar and legs."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    if two:
        gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    else:
        gear = equipment.barbell(plate=plate)
    drop = reach(P, half, 0.205)
    top = [0.0]  # the bar's height standing: found by the first pose, legs straight

    def stance(s, y):
        """The pose at `s` with the bar at y, balanced. Without y the bar lies close to the legs; returns where."""
        pitch = lean(1 - s)
        found = [-0.19 if y is None else y]

        def place(back):
            # the arms hang straight, so the trunk's lean and the hips' height set the bar's height, and the other way round
            P.hips((0, 0, kit.HIP), pitch=pitch)
            sh = P.head("upperarm_l") - P.hip_middle()
            hang = math.sqrt(drop * drop - (back + sh.y - found[0]) ** 2) - sh.z
            high = kit.highest(P, back, width, mix(9.7, knees, kit.ease(1.6 * s)))
            if s == 0:
                top[0] = high - hang
            hip = kit.soft_min(mix(top[0], low, s) + hang, high)
            P.reset()
            P.hips((0, back, hip), pitch=pitch)
            P.gaze(0.45 * pitch)
            kit.feet(P, width, toes)
            at = Vector((0, found[0], hip - hang))
            if y is None:
                found[0] = min(shape.leg_front(P, at.z, gear_radius), -0.1 * kit.ease((s - 0.2) / 0.6)) - gear_radius - gap
            if two:
                out = {}
                for side in "lr":
                    p = at + SX[side] * half * LEFT
                    P.hold(side, p, -SX[side] * LEFT, Vector((SX[side], 0.8, 0)), blade=(0, 4 * s))
                    out[gear[side]] = kit.bar_matrix(p, -SX[side] * LEFT)
                return out, [(kilos, at)]
            return {gear: kit.on_bar(P, at, half, (1, 0.8, 0), blade=(0, 4 * s))}, [(kilos, at)]
        return kit.balanced(P, place, tries=8), found[0]

    # the bar's way along the legs, measured first and then smoothed: it glides instead of following every bump
    close = [stance(i / STEPS, None)[1] for i in range(STEPS + 1)]
    way = close
    for _ in range(8):
        way = [(way[max(0, i - 1)] + 2 * y + way[min(STEPS, i + 1)]) / 4 for i, y in enumerate(way)]
    clear = max(w - c for w, c in zip(way, close))  # never into the legs

    def pose(P, s):
        i = min(STEPS - 1, int(s * STEPS))
        return stance(s, mix(way[i], way[i + 1], s * STEPS - i) - clear)[0]

    held = kit.each_held(gear) if two else kit.bar_held(gear, half)
    return kit.make(ctx, pose, kit.reps(1.3), muscles, helping, P=P, held=held, camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")] + [("arm", "torso")] * (half < 0.2))  # hands inside the hips brush them


def smooth_lean(low):
    return lambda u: low * (math.cos(math.pi / 2 * u) ** 0.9 if u < 1 else 0)


def at_the_sides(ctx):
    """Dumbbell deadlift: the weights hang beside the legs, down past the knees."""
    P = kit.Poser(ctx.rig)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        def place(back):
            kit.lower(P, mix(kit.HIP, 0.60, s), back, 52 * s, 0.115, 8, gaze=24 * s)
            out = {gear[side]: kit.hang(P, side, out=mix(13, 15, s), blade=(0, 5 * s)) for side in "lr"}
            return out, [(20, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), LIFT, HELP, P=P, held=kit.each_held(gear), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "hinge.base.dumbbell":
        return at_the_sides(ctx)
    if key == "hinge.goodmorning.barbell":
        from motions.squat import good_morning
        return good_morning(ctx)
    if key == "hinge.base.barbell":
        return pull(ctx, equipment.BAR_RADIUS, 0.226, 0.295, smooth_lean(62), 0.13, 8, kilos=80)
    if key == "hinge.sumo.barbell":
        return pull(ctx, equipment.BAR_RADIUS, 0.226, 0.192, smooth_lean(46), 0.43, 46, kilos=80, gap=0.028)
    if key == "hinge.rdl.dumbbell":
        return pull(ctx, 0.062, 0.50, 0.215, smooth_lean(74), 0.14, 10, two=True, kilos=40, knees=26,
                    muscles=["hams", "glutes", "lower_back"], helping=["upper_back", "forearms"])
    raise NotImplementedError(f"{key}: not made yet")
