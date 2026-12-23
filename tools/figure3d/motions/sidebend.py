"""Side bends: one weight at the side, the trunk bends straight sideways and comes back up."""
import equipment
import hands
import kit
from kit import SX, FORWARD, Vector, direction, mix


def build(entry, ctx):
    key = entry["key"]
    if key not in ("sidebend.base.dumbbell", "sidebend.base.kettlebell"):
        raise NotImplementedError(f"{key}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat", sides="l")
    bell = key.endswith("kettlebell")
    gear = equipment.kettlebell() if bell else equipment.dumbbell("Dumbbell_r")
    clear = 4 if bell else 0  # a bell is wider than a dumbbell: the arm hangs further out from the thigh

    def pose(P, s):
        bend = mix(-2, 25, s)
        P.hips((mix(0, 0.035, s), 0, kit.HIP - 0.002), roll=0)
        P.spine(side=bend, neck=0)
        kit.feet(P, 0.15, 10)
        # the free hand rests on the hip bone, the elbow out
        x = SX["l"]
        P.arm("l", kit.on_body(P, "pelvis", (x * 0.255, 0.035, 1.12)), Vector((x, 0.7, 0.1)), blade=(0, 0))
        P.hand("l", Vector((-0.12, -0.85, -0.5)).normalized(), Vector((-1, 0.12, 0)).normalized())
        m = P.carry("r", direction(mix(14, 12, s) + clear, 0, "r"), direction(mix(11, 9, s) + clear, 3, "r"), FORWARD)
        if bell:  # the bell hangs straight under the handle
            along = m.to_3x3().col[0].normalized()
            up = (kit.UP - kit.UP.dot(along) * along).normalized()
            m = kit.Matrix.Translation(m.translation) @ kit.Matrix((along, up.cross(along), up)).transposed().to_4x4()
        return {gear: m}

    return kit.make(ctx, pose, kit.reps(1.2), ["obliques"], ["abs"], P=P, held=[kit.Held("r", equipment.parts(gear)[0], gear)],
                    allow=[("upperarm", "torso"), ("hand", "torso")])
