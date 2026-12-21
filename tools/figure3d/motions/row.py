"""Bent-over rows: the trunk is still, the elbows drive back past the ribs."""
import equipment
import kit
from kit import LEFT, SX, UP, Vector, mix, mixv

CAMERA = Vector((-3.2, -2.5, 1.35))  # higher and more from the side: the back shows
WORK = ["lats", "upper_back"]
HELP = ["biceps", "delt_rear", "lower_back"]


def stance(P, back, lean, knee, width=0.15, toes=12):
    kit.knee_bend(P, back, lean, knee, width, toes, gaze=0.55 * lean)


def barbell(ctx, lean=56, under=False, half=0.29, top=(-0.215, 1.115)):
    """`top` is where on the approved stance's front (y, z) the bar meets the belly."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=0.2)
    touch = (0, shape.front(top[1], 0.2) - equipment.BAR_RADIUS - 0.012, top[1])

    def pose(P, s):
        def place(back):
            stance(P, back, lean, 28)
            sh = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            low = Vector((0, sh.y - 0.02, sh.z - kit.math.sqrt(0.585 ** 2 - (half - 0.205) ** 2)))
            high = kit.on_body(P, "spine_01", touch)
            at = low.lerp(high, s)
            at.y = min(at.y, shape.leg_front(P, at.z, 0.03) - equipment.BAR_RADIUS - 0.012)
            shrugged = (mix(-2, 0, s), mix(12, -13, s))
            m = kit.on_bar(P, at, half, mixv((0.8, 0.9, 0.1), (0.42, 0.5, 1), s), thumbs_in=not under, blade=shrugged)
            return {bar: m}, [(50, at)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.0, 0.35), WORK, HELP, P=P, held=kit.bar_held(bar, half), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(50, d[bar].translation)])


def build(entry, ctx):
    key = entry["key"]
    if key == "row.base.barbell":
        return barbell(ctx)
    raise NotImplementedError(f"{key}: not made yet")
