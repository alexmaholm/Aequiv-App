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
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(60, d[bar].translation)])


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
    raise NotImplementedError(f"{key}: not made yet")
