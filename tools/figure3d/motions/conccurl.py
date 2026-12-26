"""Concentration curl: seated and bent forward, the elbow against the inside of the thigh."""
import equipment
import hands
import kit
from cables import SEAT, Seated
from kit import LEFT, Vector, direction, mix


def build(entry, ctx):
    if entry["key"] != "conccurl.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    top = 0.44
    sit = Seated(ctx, top=top, feet=-0.44, width=0.38, toes=36)
    P = sit.P
    hands.blend(P, "loose", "flat", 0.5, sides="l")  # on the thigh, with the thumb out along it
    hands.use(P, "flat", {"flat": {n: m for n, m in P.poses["flat"].items() if n.startswith("thumb")}}, sides="l")
    bench = equipment.bench(0, top, hinge=0.30, seat=0.36, back=0.70)
    bell = equipment.dumbbell()

    def pose(P, s):
        sit.pose(40, spine=14, gaze=30)
        fore = direction(-20, mix(8, 122, s), "r")
        m = P.carry("r", direction(-18, 6, "r"), fore, -LEFT + Vector((0, 0.15, 0)), blade=(0, 12))
        knee, hip = P.head("calf_l"), P.head("thigh_l")
        on = hip.lerp(knee, 0.72)  # the other hand rests on its thigh
        P.blade("l", 2, 8)
        P.arm("l", on + Vector((0.05, 0.075, 0.14)), Vector((1, 0.5, 0.1)))
        P.hand("l", (knee - hip).normalized() + Vector((-0.25, 0, -0.10)), Vector((-0.3, 0, -1)))
        return {bell: m}

    return kit.make(ctx, pose, kit.reps(), ["biceps@r"], ["forearms@r"], P=P, held=[kit.Held("r", equipment.parts(bell)[0], bell)], static=[bench], planted=(),
                    camera=Vector((-2.5, -3.2, 0.85)), soft={**SEAT, "BackPad": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso"), ("upperarm", "leg"), ("arm", "leg"), ("hand", "leg")])
