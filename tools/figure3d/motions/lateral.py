"""Lateral raises: straight, softly bent arms rise to shoulder height, a little in front of the body."""
import equipment
import kit
from kit import FORWARD, mix, swing

PLANE = 14  # degrees in front of straight out: the shoulder blade's own plane


def raise_(ctx, low=13, high=88, plane=PLANE, muscles=("shoulders",), secondary=("traps",)):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out = {}
        a = mix(low, high, s)
        for side in "lr":
            up = kit.follow_blade(a)
            out[gear[side]] = P.carry(side, swing(a, plane, side), swing(a - 2, plane + 13, side), FORWARD, blade=(up, 0))
        return out

    return kit.make(ctx, pose, kit.reps(), muscles, secondary, held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "lateral.base.dumbbell":
        return raise_(ctx)
    if entry["key"] == "lateral.ylift.dumbbell":
        return raise_(ctx, high=138, plane=38)
    raise NotImplementedError(f"{entry['key']}: not made yet")
