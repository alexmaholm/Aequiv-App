"""Triceps pushdowns: the elbows stay at the sides, the forearms go down until the arms are straight."""
import equipment
import hands
import keys
import kit
from cables import FACING, Line, Rope, front, two_hands
from kit import Vector, direction, mix


def rope(ctx):
    """Two rope ends: together in front of the chest, spread beside the thighs."""
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.80), 2.02)
    ends = Rope(line, thumb_in=True, slack=0.11)

    def pose(P, s):
        kit.stand(P, width=0.13, pitch=9, back=0.03)
        a, turn = P.head("upperarm_l"), mix(110, 25, s)
        fore = direction(mix(-26, 13, s), turn)
        elbow = a + P.length["upperarm_l"] * direction(3, 19)
        wrist = elbow + P.length["lowerarm_l"] * fore
        bend = (elbow - a) - (elbow - a).project(wrist - a)
        back = Vector((0.4 * bend.yz.length, bend.y, bend.z))  # the elbows point back also when the ends of the rope go apart
        return ends.lay(P, wrist + 0.078 * fore, direction(0, turn + 90) + Vector((-0.35 * s, 0, 0)), back, blade=(0, 0))

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["triceps"], ["forearms"], P=P, held=ends.held(), static=line.static(), camera=FACING, allow=[("upperarm", "torso")])


def one_arm(ctx):
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="l")
    line = Line((-0.17, -0.82), 2.02)
    grip = equipment.handle()

    def pose(P, s):
        kit.stand(P, width=0.13, pitch=9, back=0.03)
        keys.arm(P, "l", 13, 4, 18, 6, lean=9)
        a = P.head("upperarm_r")
        fore = direction(mix(-6, 3, s), mix(112, 23, s), "r")
        elbow = a + P.length["upperarm_r"] * direction(3, 19, "r")
        wrist = elbow + P.length["lowerarm_r"] * fore
        at = wrist + 0.078 * fore
        P.hold("r", at, kit.LEFT, (elbow - a) - (elbow - a).project(wrist - a), blade=(0, 0))
        m = line.frame(at)
        return {grip: m, **line.lay(m, 0.11)}

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["triceps@r"], ["forearms@r"], P=P, held=[kit.Held("r", equipment.parts(grip)[0], grip)], static=line.static(), camera=FACING, allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "triceps.rope.cable":
        return rope(ctx)
    if entry["key"] == "triceps.onearm.cable":
        return one_arm(ctx)
    under = entry["key"] == "triceps.underhand.cable"  # the palms up
    if entry["key"] == "triceps.base.none-machine":
        from motions.machinepress import build as machine
        return machine(entry, ctx)
    if entry["key"] != "triceps.base.cable" and not under:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.80), 2.02)
    bar = equipment.straight_bar(half=0.25)

    def pose(P, s):
        kit.stand(P, width=0.13, pitch=9, back=0.03)
        a = P.head("upperarm_l")
        elbow = Vector((0, a.y, a.z)) + front(26 if under else 19, 0.262)  # underhand the forearms turn in and need more room
        at = elbow + front(mix(112, 29 if under else 23, s), 0.257 + 0.080)
        return two_hands(P, line, bar, at, 0.19, (0.50 if under else 0.75, 0.8, mix(-0.5, 0.1, s)), blade=(0, 0), thumbs_in=not under)

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["triceps"], ["forearms"], P=P, held=kit.bar_held(bar, 0.19), static=line.static(),
                    camera=FACING, allow=[("upperarm", "torso")])
