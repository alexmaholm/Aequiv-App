"""Rows with the chest on a pad: lying on a high bench, or seated in a machine."""
import equipment
import kit
from cables import SEAT, Seated
from kit import Vector, mix, mixv
from machines import Arms


def machine(ctx):
    top = 0.48
    sit = Seated(ctx, top=top, feet=-0.33, width=0.17, toes=12)
    P, tube, block = sit.P, equipment.tube, equipment.block
    still = lambda: sit.pose(6, gaze=2)
    still()
    a = P.head("upperarm_l").copy()
    front = sit.chest(a.z - 0.20, 0.12) + 0.014
    at = Vector((0.185, a.y - 0.555, a.z - 0.20))
    pivot = (at.y + 0.20, 0.10)
    arms = Arms(pivot, at, (0.12, -0.35, 1), aside=0.19, end=-1, gap=0.33)
    post = front - 0.20
    frame = equipment.group("Machine", [
        block("Seat", (0.32, 0.34, 0.09), (0, 0.03, top - 0.045)), tube("Leg", (0, 0.05, top - 0.09), (0, 0.05, 0.03), 0.032), block("ChestPad", (0.21, 0.08, 0.34), (0, front - 0.04, a.z - 0.24), turn=6),
        tube("Post", (0, post, 0.03), (0, post, a.z - 0.05), 0.034), tube("Strut", (0, post, a.z - 0.24), (0, front - 0.06, a.z - 0.24), 0.024), tube("Beam", (0, post - 0.15, 0.026), (0, 0.32, 0.026), 0.028),
        tube("Foot", (-0.28, 0.32, 0.026), (0.28, 0.32, 0.026), 0.026), *arms.stand(pivot[0] - 0.42, pivot[0] + 0.30)])

    def pose(P, s):
        still()
        return arms.hold(P, mix(0, 25.5, s), mixv((0.6, 0.5, -0.8), (0.55, 1, -0.45), s), tilt=0, blade=(mix(0, -2, s), mix(13, -13, s)))

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["back"], ["biceps", "delt_rear"], P=P, held=arms.held(), static=[frame], camera=Vector((-3.1, -2.7, 0.8)),
                    soft={**SEAT, "ChestPad": 0.03}, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] == "sealrow.base.none":
        return machine(ctx)
    if entry["key"] == "sealrow.base.dumbbell":
        from motions.row import on_chest
        return on_chest(ctx, 0.0)
    raise NotImplementedError(f"{entry['key']}: not made yet")
