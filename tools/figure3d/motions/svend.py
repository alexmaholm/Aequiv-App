"""Svend press: a weight plate squeezed between two flat palms, pushed straight ahead from the chest."""
import equipment
import hands
import kit
from kit import LEFT, SX, Vector, mix

RADIUS, THICK = 0.13, 0.04


def build(entry, ctx):
    if entry["key"] != "svend.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    off = skin.under("hand_l", *kit.HAND) - 0.0015 + THICK / 2  # the wrist from the middle of the plate, the palm against its face
    plate = equipment.group("Plate", [equipment.cylinder("Disc", RADIUS, THICK, 0, "rubber", 96), equipment.cylinder("Hub", 0.04, THICK - 0.004, 0, "iron")])

    def pose(P, s):
        kit.stand(P)
        shoulder = P.head("upperarm_l")
        along = Vector((0, -1, mix(0.55, 0.10, s))).normalized()
        wrist = Vector((0, mix(-0.245, shoulder.y - 0.490, s), mix(1.300, 1.425, s)))
        for side in "lr":
            x = SX[side]
            P.arm(side, wrist + x * off * LEFT, Vector((x, mix(0.15, 0.35, s), mix(-0.25, -0.75, s))), blade=(0, mix(2, 15, s)))
            P.hand(side, along, -x * LEFT)
        return {plate: kit.bar_matrix(wrist + 0.095 * along)}

    return kit.make(ctx, pose, kit.reps(1.1, 0.25), ["chest"], ["delt_front", "triceps"], P=P, allow=[("upperarm", "torso"), ("hand", "hand")])
