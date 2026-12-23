"""Seated calf raises: the knees bent at a right angle with the weight on them, only the heels move."""
import equipment
import kit
from cables import SEAT, Seated
from kit import FORWARD, SX, Vector, mix
from machines import Ride

CAMERA = Vector((-3.4, -2.3, 0.65))


def lifts(sit, x, y, block):
    """Pose the legs with the heels up `deg` degrees, the balls of the feet on a block that high."""
    P = sit.P

    def legs(deg):
        for side in "lr":
            ball = (SX[side] * x, y, block + kit.BALL + 0.008 * max(0.0, deg) / 40)
            P.leg(side, P.ankle_on_toes(side, ball, deg, 4), Vector((0, -0.5, 1)))
            P.foot(side, 4, deg, ball=deg)
    return legs


def machine(ctx):
    top, high = 0.50, 0.10
    sit = Seated(ctx, top=top)
    P, tube, block = sit.P, equipment.tube, equipment.block
    legs = lifts(sit, 0.13, -0.665, high)
    sit.pose(9, legs=False)
    legs(10)
    knee = P.head("calf_l")
    at = knee.y + 0.085
    up = max(p.z for p in sit.skin.points("thigh", "calf") if abs(p.y - at) < 0.05)
    pads, axle = {}, (-1.02, 0.60)
    for side in "lr":
        x = SX[side] * 0.13
        post = x - SX[side] * 0.07  # beside the hand, not through it
        pads[side] = Ride(P, f"thigh_{side}", [block("Pad", (0.17, 0.13, 0.065), (x, at, up + 0.030)), tube("Bracket", (post, at, up + 0.06), (post, at - 0.02, up + 0.15), 0.014),
                                               tube("Handle", (x - SX[side] * 0.09, at - 0.02, up + 0.15), (x + SX[side] * 0.09, at - 0.02, up + 0.15), equipment.BAR_RADIUS, "iron")],
                          [((post, *axle), (post, at - 0.02, up + 0.12), 0.017)], name=f"Pad_{side}")
    grip = Vector((0.145, at - 0.02, up + 0.15))
    shaft = {s: next(c for c in pads[s].root.children if c.name.startswith("Handle")) for s in "lr"}
    frame = equipment.group("Machine", [
        block("Seat", (0.36, 0.36, 0.09), (0, 0.0, top - 0.045)), tube("Leg", (0, 0.02, top - 0.09), (0, 0.02, 0.03), 0.032), tube("Beam", (0, 0.20, 0.026), (0, axle[0], 0.026), 0.028),
        tube("Foot", (-0.26, 0.20, 0.026), (0.26, 0.20, 0.026), 0.026), tube("Foot", (-0.30, axle[0], 0.026), (0.30, axle[0], 0.026), 0.026),
        block("Step", (0.46, 0.13, high), (0, -0.70, high / 2), "steel", 0.008), tube("Post", (0, axle[0], 0.03), (0, axle[0], axle[1]), 0.032),
        tube("Axle", (-0.17, *axle), (0.17, *axle), 0.024, "iron")])
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, s):
        sit.pose(9, legs=False, gaze=14)
        legs(mix(-13, 33, s))
        out = {}
        for side in "lr":
            here = pads[side].lay()
            hand = here[pads[side].root] @ Vector((SX[side] * grip.x, grip.y, grip.z))
            P.hold(side, hand, -SX[side] * kit.LEFT, Vector((SX[side] * 0.8, 0.5, -0.4)))
            out |= {**here, grips[side]: kit.bar_matrix(hand, -SX[side] * kit.LEFT)}
        return out

    held = [kit.Held(s, shaft[s], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(0.95, 0.4), ["calves"], [], P=P, held=held, static=[frame], planted=("ball_l", "ball_r"), on={"ball_l": high, "ball_r": high}, slack=0.012, camera=CAMERA,
                    soft={**SEAT, "Pad": 0.014}, allow=[("upperarm", "torso"), ("leg", "torso")])


def dumbbells(ctx):
    """On a bench with a dumbbell standing on each thigh by the knee."""
    top = 0.44
    sit = Seated(ctx, top=top)
    P = sit.P
    bench = equipment.bench(0, top, hinge=0.30, seat=0.36, back=0.70)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    legs = lifts(sit, 0.13, -0.665, 0.0)
    sit.pose(8, legs=False)
    legs(18)
    m = P.M["thigh_l"]
    along = (P.head("calf_l") - P.head("thigh_l")).normalized()
    up = (kit.UP - kit.UP.dot(along) * along).normalized()
    at, lap = P.head("thigh_l") + 0.43 * along, sit.skin.points("thigh_l", "calf_l")
    back, front = (max((p - at).dot(up) for p in lap if abs((p - at).dot(along) - a) < 0.012 and abs(p.x - at.x) < 0.03) for a in (-0.045, 0.045))
    aim, rise = (up + (back - front) / 0.09 * along).normalized(), 0.30  # square to the thigh, which tapers towards the knee
    for _ in range(12):  # it sinks until it stands on the skin
        gear["l"].matrix_world = kit.bar_matrix(at + rise * aim, aim)
        rise -= equipment.weight_gap(lap, gear["l"]) - 0.001
    at, aim = m.inverted() @ (at + rise * aim), m.to_3x3().inverted() @ aim

    def pose(P, s):
        sit.pose(8, legs=False, gaze=14)
        legs(mix(0, 36, s))
        out = {}
        for side in "lr":
            x = SX[side]
            on, d = P.M["thigh_l"] @ at, P.M["thigh_l"].to_3x3() @ aim
            on.x, d.x = on.x * x, d.x * x
            P.hold(side, on, d, Vector((x * 0.8, 0.6, -0.4)))
            out[gear[side]] = kit.bar_matrix(on, d)
        return out

    return kit.make(ctx, pose, kit.reps(0.95, 0.4), ["calves"], [], P=P, held=kit.each_held(gear), static=[bench], planted=("ball_l", "ball_r"), slack=0.012,
                    camera=CAMERA, soft={**SEAT, "Weight": 0.006, "BackPad": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "leg"), ("hand", "leg")])


def build(entry, ctx):
    how = {"seatedcalf.base.none": machine, "seatedcalf.base.dumbbell": dumbbells}.get(entry["key"])
    if not how:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return how(ctx)
