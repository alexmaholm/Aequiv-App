"""Seated cable row: the back upright, the bar comes in to the belly, the elbows close past the sides."""
import equipment
import kit
from cables import FACING, SEAT, Line, Seated, front, two_hands
from kit import SX, Vector, mix


def build(entry, ctx):
    if entry["key"] != "seatedrow.base.cable":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    top = 0.38
    sit = Seated(ctx, top=top)
    P = sit.P
    line = Line((0, -1.42), 0.62, height=1.15)
    bar = equipment.straight_bar(half=0.25)
    ankle = Vector((0.12, -0.905, 0.33))

    def legs():
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * ankle.x, ankle.y, ankle.z)), Vector((x * 0.2, -0.2, 1)))
            P.foot(side, 6, -76)

    def foot_rest():
        """The plate's middle, its face against the soles."""
        sit.pose(legs=False)
        legs()
        out = Vector((0, -kit.math.cos(kit.rad(14)), -kit.math.sin(kit.rad(14))))  # square to the plate, away from the feet
        far = max(p.dot(out) for p in sit.skin.points("foot", "ball"))
        return Vector((0, (far + 0.0155 - 0.36 * out.z) / out.y, 0.36))
    rest = equipment.group("Bench", [
        equipment.block("Seat", (0.34, 0.86, 0.08), (0, 0.10, top - 0.04)),
        equipment.tube("Beam", (0, 0.45, 0.10), (0, -1.40, 0.10), 0.03), equipment.tube("Leg", (0, 0.42, top - 0.08), (0, 0.42, 0.03), 0.028),
        equipment.tube("Leg", (0, -0.25, top - 0.08), (0, -0.25, 0.10), 0.028), equipment.tube("Foot", (-0.24, 0.42, 0.026), (0.24, 0.42, 0.026), 0.026),
        equipment.block("FootPlate", (0.46, 0.03, 0.32), foot_rest(), "steel", 0.008, turn=14),
        equipment.tube("Leg", (0, -1.075, 0.26), (0, -1.075, 0.10), 0.028)])

    def pose(P, s):
        sit.pose(mix(16, -5, s), gaze=mix(6, 2, s), legs=False)
        legs()
        a = P.head("upperarm_l")
        far = Vector((0, a.y, a.z)) + front(66, 0.585)
        at = far.lerp(near, s) if near else far
        return two_hands(P, line, bar, at, 0.19, (mix(0.8, 0.45, s), mix(0.3, 1, s), -0.6), blade=(0, mix(12, -13, s)))

    near = None
    sit.pose(-5, legs=False)
    near = Vector((0, 0, 0.735))
    near.y = sit.chest(near.z, 0.2) - equipment.BAR_RADIUS - 0.004
    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["back"], ["biceps", "forearms"], P=P, held=kit.bar_held(bar, 0.19),
                    static=[*line.static(), rest], camera=FACING, planted=(), soft=SEAT, allow=[("upperarm", "torso"), ("leg", "torso")])
