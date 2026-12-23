"""Seated machines that are pushed: chest press, incline press, shoulder press and triceps press."""
import equipment
import kit
from kit import Vector, mix, mixv
from machines import SOFT, Arms, Chair, swing

CAMERA = Vector((-3.0, -2.9, 0.75))


def push(ctx, chair, arms, deg, poles, curve, muscles, helping, tilt=10, blades=((0, -6), (0, 8)), still=(), camera=CAMERA, gaze=2):
    """The handles go from 0 to `deg` degrees; `poles` and `blades` are the elbows and shoulder blades at the start and the end."""
    P = chair.P
    frame = equipment.group("Machine", [*chair.meshes, *still])

    def pose(P, s):
        chair.pose(gaze)
        return arms.hold(P, mix(0, deg, s), mixv(*poles, s), tilt=tilt, blade=tuple(mixv(*blades, s)))

    return kit.make(ctx, pose, curve, muscles, helping, P=P, held=arms.held(), static=[frame], camera=camera, soft=SOFT,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def chest(ctx):
    """The levers stand on the floor beside the seat: the handles go straight ahead from beside the chest."""
    chair = Chair(ctx)
    a = chair.shoulder
    at = Vector((a.x + 0.145, a.y - 0.135, a.z - 0.155))
    pivot = (at.y - 0.215, 0.085)
    arms = Arms(pivot, at, (-1, 0, 0.12))
    return push(ctx, chair, arms, -31, ((0.8, 0.75, -0.55), (0.8, 0.2, -0.6)), kit.reps(1.1, 0.3), ["chest"], ["triceps", "delt_front"],
                still=arms.stand(-0.75, 0.40))


def incline(ctx):
    """Leaning back, the levers hang from behind the head: the handles go up and ahead."""
    chair = Chair(ctx, lean=24, tall=0.74)
    a = chair.shoulder
    at = Vector((a.x + 0.145, a.y - 0.19, a.z - 0.045))
    pivot = (a.y + 0.42, a.z + 0.60)
    arms = Arms(pivot, at, (-1, 0, 0.1))
    return push(ctx, chair, arms, 27, ((0.8, 0.35, -0.9), (0.8, -0.1, -0.8)), kit.reps(1.1, 0.3), ["chest"], ["delt_front", "triceps"],
                still=arms.stand(-0.55, pivot[0] + 0.25))


def shoulders(ctx):
    """The axle is behind the back, so the handles go all but straight up."""
    chair = Chair(ctx, tall=0.66)
    a = chair.shoulder
    at = Vector((a.x + 0.150, a.y - 0.115, a.z + 0.095))
    pivot = (a.y + 0.95, a.z + 0.32)
    arms = Arms(pivot, at, (-1, -0.12, 0))
    return push(ctx, chair, arms, swing(pivot, at, 0.445), ((0.5, -0.35, -1), (0.6, -1, -0.1)), kit.reps(1.1, 0.25), ["shoulders"], ["triceps"],
                blades=((2, 0), (22, 4)), still=arms.stand(0.30, pivot[0] + 0.25), gaze=-2)


def triceps(ctx):
    """The handles are pressed down beside the hips; the elbows point straight back."""
    chair = Chair(ctx, lean=3, tall=0.62)
    a = chair.shoulder
    at = Vector((a.x + 0.100, a.y - 0.060, a.z - 0.330))
    pivot = (a.y + 0.80, a.z - 0.44)
    arms = Arms(pivot, at, (0, -1, 0.5), aside=0.0, end=-1)  # the front end up, so the wrists stay straight
    return push(ctx, chair, arms, swing(pivot, at, -0.240), ((0.2, 1, 0.25), (0.2, 1, 0.1)), kit.reps(1.0, 0.35), ["triceps"], ["chest", "delt_front"],
                tilt=0, blades=((8, 0), (-4, 0)), still=arms.stand(0.25, pivot[0] + 0.25))


def build(entry, ctx):
    how = {"machinepress.base.none": chest, "machinepress.incline.none": incline, "ohp.seatedpress.none-machine": shoulders,
           "triceps.base.none-machine": triceps}.get(entry["key"])
    if not how:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return how(ctx)
