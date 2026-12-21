"""Side bends: one weight at the side, the trunk bends straight sideways and comes back up."""
import equipment
import hands
import kit
from kit import SX, FORWARD, Vector, direction, mix


def build(entry, ctx):
    key = entry["key"]
    if key != "sidebend.base.dumbbell":
        raise NotImplementedError(f"{key}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat", sides="r")
    gear = equipment.dumbbell("Dumbbell_l")

    def pose(P, s):
        bend = mix(-3, 27, s)
        P.hips((mix(0, -0.035, s), 0, kit.HIP - 0.002), roll=0)
        P.spine(side=bend, neck=0)
        kit.feet(P, 0.15, 10)
        # the free hand rests on the hip bone, the elbow out
        x = SX["r"]
        P.arm("r", kit.on_body(P, "pelvis", (x * 0.247, 0.035, 1.135)), Vector((x, 0.7, 0.1)), blade=(0, 0))
        P.hand("r", Vector((0.12, -0.85, -0.5)).normalized(), Vector((1, 0.12, 0)).normalized())
        return {gear: P.carry("l", direction(mix(14, 9, s), 0, "l"), direction(mix(11, 7, s), 3, "l"), FORWARD)}

    return kit.make(ctx, pose, kit.reps(1.2), ["obliques"], ["abs"], P=P, held=[kit.Held("l", equipment.parts(gear)[0], gear)],
                    allow=[("upperarm", "torso"), ("hand", "torso")])
