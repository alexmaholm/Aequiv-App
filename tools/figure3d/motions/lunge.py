"""Lunges: one foot in front, one behind on its toes, the hips straight down between them."""
import equipment
import hands
import kit
from kit import FORWARD, LEFT, SX, Vector, direction, ease, mix, mixv

WORK = ["quads", "glutes"]
HELP = ["hams"]
CAMERA = Vector((-3.1, -2.9, 0.65))
FRONT, BACK = -0.42, 0.40  # the ankle in front, the ball of the foot behind
WIDE = 0.12


def split(P, drop, front="l", y_front=FRONT, y_back=BACK, lean=6, ball_z=None, bottom=0.555, top=0.90, hip_y=None):
    """The split stance; `drop` 0 is high, 1 is the back knee just over the floor."""
    s = SX[front]
    other = "r" if front == "l" else "l"
    z = mix(top, bottom, drop)
    y = mix((y_front + y_back) / 2 - 0.02, y_front + 0.38, drop) if hip_y is None else hip_y
    ball = (-s * WIDE, y_back) if ball_z is None else (-s * WIDE, y_back, ball_z)

    def place(z):
        P.reset()
        P.hips((0, y, z), pitch=lean)
        P.gaze(4)
        P.leg(front, Vector((s * WIDE, y_front, kit.ANKLE)), Vector((s * 0.05, -1, 0)))
        P.foot(front, 3)
        P.on_toes(other, ball, mix(38, 62, drop), 0, Vector((-s * 0.03, -1, -0.2)))
        return other
    return over_floor(P, place, z)


KNEE = 0.082  # a knee just over the floor: the joint sits this high


def over_floor(P, place, z):
    """Pose with the hips at z, raised as much as it takes to keep the back knee off the floor. Returns that height."""
    for _ in range(12):
        knee = P.head(f"calf_{place(z)}").z
        if knee >= KNEE - 0.0005:
            break
        z += (KNEE - knee) * 0.9
    return z


def in_reach(P, y, z, pitch, ankles):
    """The hips' height z over the point y, lowered softly before either leg would straighten and its knee snap."""
    P.reset()
    P.hips((0, y, z), pitch=pitch)
    for side, ankle in ankles.items():
        hip = P.head(f"thigh_{side}")
        z = kit.soft_min(z, z - hip.z + ankle.z + kit.leg_height(P, hip.x - ankle.x, hip.y - ankle.y))
    return z


def arms_down(P, out=11, sides="lr"):
    for side in sides:
        fore = direction(out - 4, 7, side)
        P.limb("arm", side, P.head(f"upperarm_{side}") + 0.266 * direction(out, 0, side) + 0.256 * fore, kit.BACK)
        P.hand(side, fore, -SX[side] * LEFT)


def in_place(ctx, gear=None, load=0):
    """Feet stay where they are: down and up."""
    P = kit.Poser(ctx.rig)
    if not gear:
        hands.use(P, "loose")

    bottom = split(P, 1.0)  # as low as the knee allows: the way down then slows into it instead of stopping dead

    def pose(P, s):
        split(P, s, bottom=bottom)
        if gear:
            return {gear[side]: kit.hang(P, side, out=12) for side in "lr"}
        arms_down(P)
        return {}

    return kit.make(ctx, pose, kit.reps(1.2), WORK, HELP, P=P, camera=CAMERA, held=kit.each_held(gear) if gear else (),
                    planted=("foot_l", "ball_l", "ball_r"), allow=[("upperarm", "torso"), ("leg", "torso")])


def stepping(ctx, forward=True, gear=None):
    """From standing: one foot steps out, the hips sink, and it pushes back again."""
    P = kit.Poser(ctx.rig)
    if not gear:
        hands.use(P, "loose")
    travel = 0.80
    state = {"low": 0.555}  # the hips' height at the bottom, found below

    def pose(P, s):
        walk = ease(min(1.0, s / 0.74))  # the step
        sink = ease((s - 0.26) / 0.74)  # and the way down, begun as the foot lands
        lift = 0.11 * kit.math.sin(kit.math.pi * walk) ** 1.0
        if forward:
            # the right foot stays; the left steps ahead
            y_step = -travel * walk
            hip_y = mix(-0.02, -travel + 0.38, walk ** 1.15)
            z = min(mix(kit.HIP, 0.93, walk), kit.HIP)
            z = mix(z, state["low"], sink)
            heel = 62 * walk
            ball0 = (-WIDE, -0.145)
            stepping_foot = Vector((WIDE, y_step, kit.ANKLE + lift))
            z = in_reach(P, hip_y, z, 6 * walk, {"l": stepping_foot, "r": P.ankle_on_toes("r", ball0, heel)})

            def place(z):
                P.reset()
                P.hips((0, hip_y, z), pitch=6 * walk)
                P.gaze(4 * walk)
                P.leg("l", stepping_foot, Vector((0.05, -1, 0)))
                P.foot("l", 3, -14 * kit.math.sin(kit.math.pi * walk))
                P.on_toes("r", ball0, heel, 0, Vector((-0.03, -1, -0.2 * sink)))
                return "r"
            state["z"] = over_floor(P, place, z)
        else:
            hip_y = mix(-0.02, 0.38, walk ** 1.1) * 0.9
            z = mix(mix(kit.HIP, 0.93, walk), state["low"], sink)
            front, heel = Vector((WIDE, 0, kit.ANKLE)), 62 * walk
            ball0 = (-WIDE, mix(-0.145, 0.80 - 0.02, walk), 0.034 + lift * 0.8)
            z = in_reach(P, hip_y, z, 8 * walk, {"l": front, "r": P.ankle_on_toes("r", ball0, heel)})

            def place(z):
                P.reset()
                P.hips((0, hip_y, z), pitch=8 * walk)
                P.gaze(4 * walk)
                P.leg("l", front, Vector((0.05, -1, 0)))
                P.foot("l", 3)
                P.on_toes("r", ball0, heel, 0,
                          Vector((-0.03, -1, -0.2 * sink)))
                return "r"
            state["z"] = over_floor(P, place, z)
        if gear:
            return {gear[side]: kit.hang(P, side, out=12) for side in "lr"}
        arms_down(P)
        return {}

    pose(P, 1.0)
    state["low"] = state["z"]  # as low as the knee allows: the way down then slows into it instead of stopping dead
    return kit.make(ctx, pose, kit.reps(1.55, 0.2, 0.3), WORK, HELP, P=P, camera=CAMERA,
                    held=kit.each_held(gear) if gear else (), planted=("ball_r",) if forward else ("foot_l", "ball_l"),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def bulgarian(ctx, gear=None):
    """The back foot rests on a bench, laces down; the front leg does the work."""
    P = kit.Poser(ctx.rig)
    top, back = 0.42, 0.47
    bench = equipment.group("Bench", [equipment.block("Seat", (0.9, 0.30, 0.09), (0, back + 0.10, top - 0.045)),
                                      *[equipment.tube("Leg", (x, back + 0.10, top - 0.09), (x, back + 0.10, 0.03), 0.026) for x in (-0.32, 0.32)],
                                      *[equipment.tube("Foot", (x, back - 0.06, 0.026), (x, back + 0.26, 0.026), 0.026) for x in (-0.32, 0.32)]])
    if gear == "barbell":
        shape = kit.Shape(ctx, P)
        bar, z, half = equipment.barbell(plate=0.19), 1.592, 0.335
        seat = (0, shape.back(z, 0.2) + equipment.BAR_RADIUS + 0.001, z)
    elif gear:
        bells = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    else:
        hands.use(P, "loose")

    def pose(P, s):
        z = mix(0.945, 0.585, s)
        y = mix(-0.17, -0.065, s)
        P.hips((0, y, z), pitch=mix(6, 17, s))
        P.gaze(6)
        P.leg("l", Vector((WIDE, -0.42, kit.ANKLE)), Vector((0.05, -1, 0)))
        P.foot("l", 4)
        roll = mix(140, 148, s)  # the instep on the pad: on its toes the ankle would fold double at the bottom
        P.leg("r", P.ankle_on_toes("r", (-WIDE, back + 0.05, top + 0.006), roll), Vector((-0.03, -1, -0.6)))
        P.foot("r", 0, roll, ball=roll - 180)
        if gear == "barbell":
            return {bar: kit.on_bar(P, kit.on_body(P, "spine_03", seat), half, (0.35, 0.55, -1), blade=(4, -10))}
        if gear:
            return {bells[side]: kit.hang(P, side, out=12) for side in "lr"}
        arms_down(P)
        return {}

    held = kit.bar_held(bar, half) if gear == "barbell" else kit.each_held(bells) if gear else ()
    return kit.make(ctx, pose, kit.reps(1.2), [f"{m}@l" for m in WORK], [f"{m}@l" for m in HELP], P=P, camera=CAMERA, held=held, static=[bench], soft={"Seat": 0.01, **kit.ON_BACK},
                    planted=("foot_l", "ball_l"), allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key.startswith("lunge.bulgarian."):
        gear = key.rsplit(".", 1)[1]
        return bulgarian(ctx, None if gear == "none" else gear)
    if key == "lunge.splitsquat.none":
        return in_place(ctx)
    if key == "lunge.base.none":
        return stepping(ctx)
    if key == "lunge.revlunge.none":
        return stepping(ctx, forward=False)
    if key == "lunge.base.dumbbell":
        return stepping(ctx, gear={s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"})
    from motions.stepup import build as steps
    return steps(entry, ctx)
