"""Squats: hips back and down between the feet, the knees over the toes, the mass over the middle of the feet."""
import equipment
import hands
import kit
from kit import FORWARD, LEFT, SX, UP, Vector, direction, mix, mixv

TOP, BOTTOM = kit.HIP, 0.50  # hip joints over the floor; the thighs are level at the bottom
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


def on_back(ctx, plate=0.225, width=0.185, toes=22, lean=42, bottom=BOTTOM):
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

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(60, d[bar].translation)], soft=kit.ON_BACK)


def goblet(ctx):
    """A kettlebell held by the horns against the chest."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bell = equipment.kettlebell(horn=0.13)  # room for a whole hand on each horn
    horns = {s: next(m for m in equipment.parts(bell) if m.name.startswith("Horn") and m.location.x * SX[s] > 0) for s in "lr"}
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    chest = (0, shape.front(1.33, 0.12) - 0.108, 1.495)

    def pose(P, s):
        def place(back):
            down(P, s, back, 30, width=0.205, toes=28, bottom=0.46)
            m = P.M["spine_03"] @ P.rest["spine_03"].inverted()
            turn = m.to_3x3() @ kit.Matrix.Rotation(kit.rad(-0.6 * 30 * s), 3, "X")  # the bell stays nearly upright
            root = kit.Matrix.Translation(kit.on_body(P, "spine_03", chest)) @ turn.to_4x4()
            out = {bell: root}
            for side in "lr":
                x = SX[side]
                axis = (turn @ Vector((-x * 0.014, 0, 0.13))).normalized()
                at = root @ Vector((x * 0.0615, 0, -0.050))
                P.hold(side, at, axis, Vector((x * 0.45, 0.10, -1)))
                out[grips[side]] = kit.bar_matrix(at, axis)
            return out, [(16, root.translation)]
        return kit.balanced(P, place)

    held = [kit.Held(s, horns[s], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, P=P, held=held, allow=[("upperarm", "torso"), ("leg", "torso")])


def good_morning(ctx):
    """The bar on the back, the hips travel back until the trunk is nearly level, the knees barely bend."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=0.16)
    z, half = 1.592, 0.335
    seat = (0, shape.back(z, 0.2) + equipment.BAR_RADIUS + 0.001, z)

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
            down(P, s, back, 34, width=0.125, toes=8, bottom=0.53)
            out = {gear[side]: kit.hang(P, side, out=mix(13, 16, s)) for side in "lr"}
            return out, [(12, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.3), WORK, HELP, held=kit.each_held(gear),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "squat.base.none":
        return bodyweight(ctx)
    if key == "squat.base.barbell":
        return on_back(ctx)
    if key == "squat.base.dumbbell":
        return dumbbells(ctx)
    if key == "squat.goblet.kettlebell":
        return goblet(ctx)
    raise NotImplementedError(f"{key}: not made yet")
