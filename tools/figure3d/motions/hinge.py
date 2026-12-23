"""Hinges: the hips travel back, the back stays flat, and the weight slides close along the legs."""
import math

import equipment
import hands
import kit
from kit import LEFT, SX, Vector, direction, mix, mixv, rad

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


def swing(ctx, gear="kettlebell", one=False):
    """The weight swings back between the thighs as the hips fold, and the hips throw it up to the chest."""
    P = kit.Poser(ctx.rig)
    if gear == "kettlebell":
        bell = equipment.kettlebell(wide=0.115 if one else 0.172)
    else:  # a dumbbell across, both hands on its handle
        bell = equipment.dumbbell("Dumbbell", longer=0.038)
    half = 0.0 if one else 0.043
    sides = "r" if one else "lr"
    width = 0.275

    def pose(P, s):
        hinge = 1 - kit.ease(min(1.0, s / 0.72))  # the hips have opened before the arms are up
        arm = mix(-24 if gear == "kettlebell" else -6, 88, s)  # the arms from hanging, ahead: they stay long

        def place(back):
            kit.knee_bend(P, back, 62 * hinge, mix(9.7, 40 if gear == "kettlebell" else 52, hinge), width, 24, gaze=26 * hinge)
            sh = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            long = 0.985 * (P.length["upperarm_l"] + P.length["lowerarm_l"]) + 0.075
            d = Vector((0, -math.sin(rad(arm)), -math.cos(rad(arm))))
            side = 0.205 - half if not one else 0.205
            at = sh + math.sqrt(long * long - side * side) * d + (Vector((-0.02, 0, 0)) if one else Vector())
            for a in sides:
                x = SX[a]
                P.hold(a, at + x * half * LEFT, -x * LEFT, Vector((x, 0.4, -0.6)), blade=(0, mix(4, 14, s)))
            if one:
                go, out = mix(-34, 24, s), mix(46, 14, s)  # the free arm swings along, out past the thigh
                f = direction(out, go, "l")
                P.blade("l", 0, 0)
                a = P.head("upperarm_l")
                P.limb("arm", "l", a + 0.262 * f + 0.252 * direction(out - 5, go + 14, "l"), kit.BACK)
                P.hand("l", direction(out - 5, go + 14, "l"), -LEFT)
            up = -d  # the bell flies out along the arms
            m = kit.Matrix.Translation(at) @ kit.Matrix((LEFT, up.cross(LEFT), up)).transposed().to_4x4()
            return {bell: m}, [(16, at + 0.16 * d)]
        return kit.balanced(P, place)

    held = [kit.Held(a, equipment.parts(bell)[0], bell, SX[a] * half) for a in sides]
    return kit.make(ctx, pose, kit.reps(0.62, 0.05, 0.03), LIFT, ["quads", "shoulders", "core"], P=P, held=held, camera=CAMERA, jerk=14,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("hand", "arm"), ("arm", "arm")])


def sumo_kettlebell(ctx):
    """A wide stance, both hands on the kettlebell between the legs, lowered until it nearly stands on the floor."""
    P = kit.Poser(ctx.rig)
    bell, half, low = equipment.kettlebell(wide=0.172), 0.043, 0.262
    drop, bottom = reach(P, half, 0.205), [0.55]

    def pose(P, s):
        def place(back):
            kit.lower(P, mix(kit.HIP, bottom[0], s), back, 44 * s, 0.36, 38, gaze=18 * s)
            a = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            # the arms go round the belly, and hang as the trunk leans
            away, long = math.radians(mix(36, 9, s)), drop * (1 - 0.055 * (1 - s))
            at = Vector((0, a.y - long * math.sin(away), a.z - long * math.cos(away)))
            for side in "lr":
                x = SX[side]
                P.hold(side, at + x * half * LEFT, -x * LEFT, Vector((x, mix(0.2, 1.2, s), -0.1)), blade=(0, 14))
            bottom.append(at.z)
            return {bell: kit.Matrix.Translation(at)}, [(20, at)]
        return kit.balanced(P, place)

    for _ in range(4):
        pose(P, 1.0)
        bottom[0] += low - bottom[-1]
    held = [kit.Held(s, equipment.parts(bell)[0], bell, SX[s] * half) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.3), ["glutes", "hams", "lower_back"], ["quads", "adductors", "forearms"], P=P, held=held, camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("hand", "arm"), ("arm", "arm"), ("hand", "hand")])


def trap(ctx):
    """Standing inside a hexagonal bar, a handle beside each leg."""
    P = kit.Poser(ctx.rig)
    half, y, low = 0.315, -0.045, 0.226
    bar = equipment.trap_bar(half=half, deep=0.385)  # room for the knees
    drop, hip = reach(P, half, 0.205), [0.62]
    roots = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, s):
        def place(back):
            kit.lower(P, mix(kit.HIP, hip[0], s), back, 47 * s, 0.115, 8, gaze=20 * s)
            a = P.head("upperarm_l")
            at = Vector((0, y, a.z - math.sqrt(drop ** 2 - (a.y - y) ** 2)))
            out = {bar: kit.Matrix.Translation(at)}
            for side in "lr":
                x = SX[side]
                P.hold(side, at + x * half * LEFT, kit.FORWARD, Vector((x * 0.5, 1, 0)), blade=(0, 4 * s))
                out[roots[side]] = kit.bar_matrix(at + x * half * LEFT, kit.FORWARD)
            hip.append(at.z)
            return out, [(80, at)]
        return kit.balanced(P, place)

    for _ in range(4):
        pose(P, 1.0)
        hip[0] += low - hip[-1]
    held = [kit.Held(s, equipment.parts(bar)[0 if s == "l" else 1], roots[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.3), ["glutes", "quads", "lower_back"], ["hams", "traps", "forearms"], P=P, held=held, camera=CAMERA, allow=[("upperarm", "torso"), ("leg", "torso")])


def one_leg(ctx, side="r"):
    """On one leg, the trunk and the free leg one line that tips forward until it is almost level."""
    from machines import leg_by
    P = kit.Poser(ctx.rig)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    x, other = SX[side], "l" if side == "r" else "r"
    foot = 0.075  # the standing foot nearly under the middle

    def pose(P, s):
        tip = 78 * s
        spot = [0.03, 0.0]
        for _ in range(7):
            P.reset()
            P.hips((spot[0] * -x, spot[1], 1.0), pitch=tip, roll=0)
            hip = P.head(f"thigh_{side}")
            ankle = Vector((x * foot, 0.0, kit.ANKLE))
            long, bend = P.length["thigh_l"], kit.rad(mix(8, 21, s))
            far = math.sqrt(long ** 2 + P.length["calf_l"] ** 2 + 2 * long * P.length["calf_l"] * math.cos(bend))
            up = math.sqrt(far ** 2 - (hip.x - ankle.x) ** 2 - (hip.y - ankle.y) ** 2)
            P.shift("pelvis", Vector((0, 0, ankle.z + up - hip.z)))
            P.leg(side, ankle, Vector((x * 0.12, -1, 0)))
            P.foot(side, 5)
            free = kit.rad(-(tip * 0.98) - 2)
            wide = -x * mix(0.12, 0.05, s)
            line = Vector((wide, -math.sin(free), -math.cos(free)))
            low = kit.rad(-(tip * 0.98) - mix(54, 6, s))  # the free foot starts clear of the floor
            leg_by(P, other, line, Vector((wide, -math.sin(low), -math.cos(low))), 26)
            out, load = {}, []
            for a in "lr":
                out[gear[a]] = P.carry(a, direction(mix(12, 4, s), 2, a), direction(mix(9, 3, s), 5, a), kit.FORWARD.lerp(-SX[a] * LEFT, kit.ease(s)).normalized(), blade=(0, 5 * s))
                load.append((10, out[gear[a]].translation))
            m = P.mass(load)
            spot[0] += (m.x - x * foot) * x * 0.9
            spot[1] += (-0.045 - m.y) * 0.9
        P.gaze(0.55 * tip)
        return out

    return kit.make(ctx, pose, kit.reps(1.5, 0.2), [f"hams@{side}", f"glutes@{side}"], ["lower_back", "upper_back"], P=P, held=kit.each_held(gear), camera=CAMERA, planted=(f"foot_{side}",), slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("thigh", "thigh")])


def windmill(ctx):
    """The kettlebell locked out over the right shoulder, the eyes on it: the hips go out to that side and the left hand slides down to the foot."""
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="l")
    bell = equipment.kettlebell(horn=0.12)
    width = 0.33

    def pose(P, s):
        spot = [0.0, 0.0]
        for _ in range(6):
            P.reset()
            P.hips((spot[0], spot[1], mix(kit.HIP - 0.030, 0.955, s)), pitch=mix(0, 30, s), roll=mix(0, 57, s), yaw=mix(0, -22, s))
            P.spine(0, side=mix(0, -10, s), twist=mix(0, -20, s), neck=0)
            for side, turn in (("r", 34), ("l", -4)):
                x = SX[side]
                hip = P.head(f"thigh_{side}")
                goal = Vector((x * width, 0.02 if side == "r" else -0.02, kit.ANKLE))
                P.leg(side, goal, Vector((x * 0.3, -1, 0)))
                P.foot(side, turn)
            a = P.head("upperarm_r")
            P.blade("r", 24, 0)
            a = P.head("upperarm_r")
            at = a + Vector((-0.012, 0.0, 0.592))
            P.hold("r", at, LEFT, Vector((-0.5, 0.6, 0)), blade=(24, 0))
            along = (P.head("hand_r") - P.head("lowerarm_r")).normalized()
            m = equipment.on_the_back(at, LEFT, along, kit.FORWARD)
            here = P.mass([(12, m @ Vector((0, 0, -0.19)))])
            spot[0] -= here.x * 0.8
            spot[1] += (-0.045 - here.y) * 0.8
        a = P.head("upperarm_l")
        foot = P.head("foot_l")
        rest, down = a + 0.515 * direction(20, 5, "l"), foot + Vector((0.055, -0.115, 0.10))
        want = mixv(rest, down, kit.ease(s))
        d = want - a
        P.arm("l", a + min(d.length, 0.520) * d.normalized(), Vector((0.8, 0.8, 0)), blade=(0, 6))
        fore = (P.head("hand_l") - P.head("lowerarm_l")).normalized()
        P.hand("l", fore, Vector((-0.8, 0.5, 0.1)))
        # the eyes follow the bell
        P.turn("neck_01", kit.Quaternion((0, 0, 1), kit.rad(-22 * s)))
        P.turn("head", kit.Quaternion((0, 0, 1), kit.rad(-26 * s)))
        return {bell: m}

    return kit.make(ctx, pose, kit.reps(1.9, 0.2), ["obliques", "glutes"], ["shoulders@r", "hams"], P=P, held=[kit.Held("r", equipment.parts(bell)[0], bell)], camera=Vector((-1.9, -3.7, 0.7)),
                    slack=0.008, soft={"Bell": 0.012}, allow=[("upperarm", "torso"), ("leg", "torso"), ("upperarm", "head")])


def rack(height):
    """Two uprights with a safety arm each, just under a bar that lies `height` metres up."""
    tube = equipment.tube
    return equipment.group("Rack", [m for x in (-0.50, 0.50) for m in (
        tube("Post", (x, 0.30, 0.03), (x, 0.30, 1.25), 0.03), tube("Pin", (x, 0.30, height - 0.038), (x, -0.46, height - 0.038), 0.022, "steel"),
        tube("Post", (x, -0.46, 0.03), (x, -0.46, height + 0.02), 0.026), tube("Foot", (x, -0.52, 0.026), (x, 0.50, 0.026), 0.026))] + [tube("Cross", (-0.50, 0.30, 1.22), (0.50, 0.30, 1.22), 0.024)])


def build(entry, ctx):
    key = entry["key"]
    lift = {"hinge.hangclean.barbell": "hang_clean", "hinge.kbclean.kettlebell": "kettlebell_clean", "hinge.sandbag.none": "sandbag", "hinge.slam.medball": "slam"}.get(key)
    if lift:
        from motions import lifts
        return getattr(lifts, lift)(ctx)
    if key == "hinge.sumo.kettlebell":
        return sumo_kettlebell(ctx)
    if key == "hinge.trapbar.barbell":
        return trap(ctx)
    if key == "hinge.slrdl.dumbbell":
        return one_leg(ctx)
    if key == "hinge.windmill.kettlebell":
        return windmill(ctx)
    if key == "hinge.rackpull.barbell":
        clip = pull(ctx, equipment.BAR_RADIUS, 0.505, 0.295, smooth_lean(41), 0.13, 8, kilos=80, muscles=["lower_back", "glutes", "traps"], helping=["hams", "upper_back", "forearms"])
        clip.show.extend(equipment.parts(rack(0.505)))
        return clip
    if key == "hinge.stiffleg.barbell":
        return pull(ctx, equipment.BAR_RADIUS, 0.300, 0.295, smooth_lean(86), 0.115, 8, kilos=50, knees=13, muscles=["hams", "glutes"], helping=["lower_back", "upper_back", "forearms"])
    if key.startswith("hinge.swing"):
        return swing(ctx, key.rsplit(".", 1)[1], one="swingone" in key)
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
