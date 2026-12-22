"""Shrugs: straight arms, the shoulders lift towards the ears."""
import equipment
import kit
from kit import FORWARD, Vector, direction, mix

UP = 27  # degrees the shoulder blades lift: about 7 cm at the shoulder


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        return {gear[side]: P.carry(side, direction(14, 1, side), direction(11, 4, side), FORWARD, blade=(UP * s, 0))
                for side in "lr"}

    return kit.make(ctx, pose, kit.reps(0.8, 0.5), ["traps"], ["forearms"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def barbell(ctx, smith=False):
    """`smith`: the bar runs in rails."""
    half, still = 0.27, []
    if smith:
        from machines import Smith
        rails = Smith(-0.205)
        bar, still = rails.bar, [rails.frame]
    else:
        bar = equipment.barbell(plate=0.2)

    def pose(P, s):
        kit.stand(P)
        rest = P.head("upperarm_l").z
        P.blade("l", UP * s)
        lifted = P.head("upperarm_l").z - rest
        P.blade("l", -UP * s)
        at = Vector((0, -0.205, 0.955 + lifted))
        return {bar: kit.on_bar(P, at, half, (0.7, 0.7, -0.2), blade=(UP * s, 0))}

    return kit.make(ctx, pose, kit.reps(0.8, 0.5), ["traps"], ["forearms"], held=kit.bar_held(bar, half), static=still,
                    allow=[("upperarm", "torso")])


def walk(ctx, sides):
    """Walking with a weight in each hand, or in the right one only: tall, level shoulders, short steps."""
    import dataclasses
    import gait
    import keys
    P = kit.Poser(ctx.rig)
    if sides == "r":
        import hands
        hands.use(P, "loose", sides="l")
    style = dataclasses.replace(gait.WALK, seconds=1.13, front=-0.33, back=0.35, lean=3, turn=5, swing=((0.28, 0.25, 0.05, 48), (0.55, -0.06, 0.035, 14), (0.82, -0.35, 0.035, -12)), strike=-17, push=44)
    stride = gait.Stride(ctx, P, style)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in sides}

    def pose(P, t):
        stride.pose(t, twist=0.7)
        out = {}
        for side in "lr":
            ahead, bend = stride.swing(side, t)
            if side in sides:  # the weights all but still
                d = direction(13, 0.12 * ahead, side)
                out[gear[side]] = P.carry(side, d, direction(11, 0.12 * ahead + 4, side), FORWARD, blade=(-2, -3))
            else:
                keys.arm(P, side, 14, 0.7 * ahead, 0.5 * bend, 10)
        return out

    work = ["forearms", "traps"] if len(sides) > 1 else ["obliques", "forearms@r"]
    return kit.make(ctx, pose, kit.cycle(style.seconds), work, ["core"] if len(sides) > 1 else ["traps@r"], P=P, held=kit.each_held(gear), camera=gait.CAMERA, planted=(), allow=gait.TOUCH, jerk=keys.FLING, flies=True)


def build(entry, ctx):
    if entry["key"] == "shrug.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "shrug.base.barbell":
        return barbell(ctx)
    if entry["key"] == "shrug.base.barbell-machine":
        return barbell(ctx, smith=True)
    if entry["key"] in ("shrug.carry.dumbbell", "shrug.suitcase.dumbbell"):
        return walk(ctx, "lr" if ".carry." in entry["key"] else "r")
    raise NotImplementedError(f"{entry['key']}: not made yet")
