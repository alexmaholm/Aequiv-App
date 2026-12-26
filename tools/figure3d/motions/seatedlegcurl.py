"""Seated leg curl: the thighs held down by a roller, the heels pull another roller down and back."""
import equipment
import kit
from kit import SX, Vector, mix
from machines import SIDE, SOFT, Chair, grips, leg_by, lever, sagittal, turned

TOP, LOW, HIGH = 0.62, 74.0, -4.0


def build(entry, ctx):
    if entry["key"] != "seatedlegcurl.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    chair = Chair(ctx, top=TOP, lean=13, edge=-0.36)
    P, tube = chair.P, equipment.tube

    def legs(s):
        for side in "lr":
            knee = leg_by(P, side, Vector((SX[side] * 0.05, -1, 0.0)), sagittal(mix(LOW, HIGH, s)), point=mix(4, 0, s))
        return Vector((0, knee.y, knee.z))

    chair.pose(legs=False)
    knee = legs(0)
    along, square, reach = sagittal(LOW), sagittal(LOW + 90), 0.36
    calf = max((knee - p).dot(square) for p in chair.skin.points("calf", "foot") if abs((p - knee).dot(along) - reach) < 0.05)
    swing = lever(reach, -(calf + 0.0485))  # behind the shin
    on = knee.y + 0.15
    thigh = max(p.z for p in chair.skin.points("thigh", "calf") if abs(p.y - on) < 0.05)
    meshes, held, hold = grips(P, (0.235, -0.03, TOP - 0.01), (0, -1, 0), (0.5, 1, 0))
    front = -0.26
    frame = equipment.group("Machine", [*chair.meshes, *meshes, tube("Roller", (-0.24, on, thigh + 0.049), (0.24, on, thigh + 0.049), 0.05, "pad"),
                                        *[tube("Bracket", (x, on, thigh + 0.049), (x, front, TOP - 0.12), 0.016) for x in (-0.255, 0.255)],
                                        *[tube("Bracket", (x, knee.y, knee.z), (x, front, TOP - 0.12), 0.017) for x in (-0.255, 0.255)],
                                        tube("Axle", (-0.265, on, thigh + 0.049), (0.265, on, thigh + 0.049), 0.014, "iron"),
                                        tube("Cross", (-0.255, front, TOP - 0.12), (0.255, front, TOP - 0.12), 0.02)])

    def pose(P, s):
        chair.pose(legs=False)
        at = legs(s)
        hold()
        return {swing: turned(at, mix(LOW, HIGH, s))}

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["hams"], ["calves"], P=P, held=held, static=[frame], planted=(), camera=SIDE,
                    soft={**SOFT, "Roller": 0.01}, allow=[("upperarm", "torso"), ("leg", "torso")])
