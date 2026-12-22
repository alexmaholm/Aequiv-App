"""Curls: the elbows stay at the sides while the forearms swing up."""
import equipment
import kit
from kit import DOWN, FORWARD, LEFT, SX, UP, Vector, direction, mix

UPPER = 12  # the upper arm hangs this far out from the body, degrees
CARRY = 6  # the forearm points this much further out: the natural carrying angle, palms forward
LOW, HIGH = 12, 138  # forearm, degrees forward from straight down


def bells():
    return {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}


def arms(P, s, out, gear, thumb_at, high=HIGH, carry=CARRY, low=LOW):
    for side in "lr":
        upper = direction(UPPER, mix(1, 7, s), side)
        fore = direction(UPPER + carry, mix(low, high, s), side)
        out[gear[side]] = P.carry(side, upper, fore, thumb_at(side, s, fore))
    return out


def dumbbells(ctx, thumb_at, carry=CARRY):
    gear = bells()

    def pose(P, s):
        kit.stand(P)
        return arms(P, s, {}, gear, thumb_at, carry=carry)

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], allow=[("upperarm", "torso")],
                    held=kit.each_held(gear))


def palms_up(side, s, fore):
    return SX[side] * LEFT


def palms_in(side, s, fore):  # a hammer grip: the thumb side leads the lift
    return fore.cross(LEFT).normalized()


def barbell(ctx, drag=False):
    bar = equipment.barbell(plate=0.16, half=0.42)
    half = 0.235

    def pose(P, s):
        kit.stand(P)
        shoulder = P.head("upperarm_l")
        a = kit.rad(mix(22, 132, s))  # the bar starts in front of the thighs, not between them
        if drag:  # the bar slides up the body and the elbows go back
            at = Vector((0, mix(-0.205, -0.235, s), mix(0.985, 1.32, s)))
            pole = (0.12, 1, -0.25)
        else:
            elbow = shoulder + P.length["upperarm_l"] * direction(4, mix(14, 9, s))
            reach = P.length["lowerarm_l"] + 0.078
            at = Vector((0, elbow.y - reach * kit.math.sin(a), elbow.z - reach * kit.math.cos(a)))
            at += 0.036 * Vector((0, -kit.math.cos(a), kit.math.sin(a)))
            pole = (0.1, 0.35, -1)
        return {bar: kit.on_bar(P, at, half, pole, thumbs_in=False, blade=(0, 0))}

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], allow=[("upperarm", "torso")],
                    held=kit.bar_held(bar, half))


def cable(ctx, rope=False):
    """Facing a low pulley: a straight bar, palms up, or a rope, palms in."""
    from cables import FACING, Line, Rope, two_hands
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.92), 0.16)
    gear = Rope(line) if rope else equipment.straight_bar(half=0.30)

    def pose(P, s):
        kit.stand(P)
        shoulder = P.head("upperarm_l")
        a = kit.rad(mix(41 if rope else 29, 128, s))  # the rope's tails hang below the fists: clear of the thighs
        elbow = shoulder + P.length["upperarm_l"] * direction(11, mix(16 if rope else 9, 9, s))
        fore = Vector((0, -kit.math.sin(a), -kit.math.cos(a)))
        square = Vector((0, -kit.math.cos(a), kit.math.sin(a)))  # up out of the fist
        at = elbow + (P.length["lowerarm_l"] + 0.078) * fore
        if rope:
            return gear.lay(P, Vector((0.165, at.y, at.z)) + 0.02 * square, square, (0.35, 0.35, -1), blade=(0, 0))
        return two_hands(P, line, gear, Vector((0, at.y, at.z)) + 0.036 * square, 0.215, (0.1, 0.35, -1), blade=(0, 0), thumbs_in=False)

    held = gear.held() if rope else kit.bar_held(gear, 0.215)
    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], P=P, held=held, static=line.static(), camera=FACING,
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "curl.base.cable":
        return cable(ctx)
    if key == "curl.hammer.cable":
        return cable(ctx, rope=True)
    if key == "curl.base.dumbbell":
        return dumbbells(ctx, palms_up)
    if key == "curl.hammer.dumbbell":
        return dumbbells(ctx, palms_in, carry=2)
    if key == "curl.base.barbell":
        return barbell(ctx)
    if key == "curl.dragcurl.barbell":
        return barbell(ctx, drag=True)
    raise NotImplementedError(f"{key}: not made yet")
