"""Leg extension machine: seated, the shins push a padded roller up until the knees are straight."""
import equipment
import kit
from cables import SEAT, Seated
from kit import SX, Vector, mix
from machines import SIDE, grips, leg_by, lever, sagittal, turned

TOP = 0.56


def build(entry, ctx):
    one = entry["key"] == "legext.oneleg.none"  # the other leg rests
    if not one and entry["key"] != "legext.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    sit = Seated(ctx, top=TOP, feet=-0.45)
    P = sit.P
    low, high = 2.0, 80.0
    works = {"l": 0 if one else 1, "r": 1}

    def legs(s):
        for side in "lr":
            thigh = Vector((SX[side] * 0.05, -1, -0.02))
            knee = leg_by(P, side, thigh, sagittal(mix(low, high, s * works[side])), point=mix(4, 14, s * works[side]))
        return Vector((0, knee.y, knee.z))

    sit.pose(-7, legs=False)
    knee = legs(0)
    along, square = sagittal(low), sagittal(low + 90)
    reach = 0.355
    shin = max((p - knee).dot(square) for p in sit.skin.points("calf") if abs((p - knee).dot(along) - reach) < 0.05)
    swing = lever(reach, shin + 0.0485)
    behind = max(p.y - 0.123 * (p.z - TOP) for p in sit.skin.points("spine", "clavicle") if p.z < TOP + 0.55)
    edge = knee.y + 0.075
    meshes, held, hold = grips(P, (0.235, -0.045, TOP - 0.015), (0, -1, 0), (0.5, 1, 0))
    frame = equipment.group("Machine", [
        equipment.block("Seat", (0.36, behind - 0.03 - edge, 0.09), (0, (behind - 0.03 + edge) / 2, TOP - 0.045)),
        equipment.block("BackPad", (0.32, 0.68, 0.08), Vector((0, behind - 0.006, TOP + 0.03)) + 0.35 * Vector((0, 0.122, 0.9925)) + 0.04 * Vector((0, 0.9925, -0.122)), turn=83),
        equipment.tube("Beam", (0, edge + 0.06, TOP - 0.12), (0, behind + 0.12, TOP - 0.12), 0.03),
        equipment.tube("Strut", (0, behind + 0.12, 0.05), (0, behind + 0.12, TOP + 0.30), 0.03),
        equipment.tube("Leg", (0, edge + 0.10, TOP - 0.12), (0, edge + 0.10, 0.03), 0.03),
        equipment.tube("Foot", (-0.27, edge + 0.10, 0.026), (0.27, edge + 0.10, 0.026), 0.026),
        equipment.tube("Foot", (-0.27, behind + 0.12, 0.026), (0.27, behind + 0.12, 0.026), 0.026),
        equipment.tube("Beam", (0, edge + 0.10, 0.026), (0, behind + 0.12, 0.026), 0.024),
        *[equipment.tube("Bracket", (x, knee.y, knee.z), (x, edge + 0.10, TOP - 0.12), 0.017) for x in (-0.25, 0.25)],
        equipment.tube("Cross", (-0.25, edge + 0.10, TOP - 0.12), (0.25, edge + 0.10, TOP - 0.12), 0.02),
        *[equipment.tube("Bracket", (x, -0.045, TOP - 0.10), (x, -0.045, TOP - 0.03), 0.012) for x in ()], *meshes])

    def pose(P, s):
        sit.pose(-7, legs=False, gaze=2)
        at = legs(s)
        hold()
        return {swing: turned(at, mix(0, high - low, s))}

    return kit.make(ctx, pose, kit.reps(1.05, 0.4), ["quads@r" if one else "quads"], [], P=P, held=held, static=[frame], planted=(), camera=SIDE,
                    soft={**SEAT, "BackPad": 0.03, "Roller": 0.008}, allow=[("upperarm", "torso"), ("leg", "torso")])
