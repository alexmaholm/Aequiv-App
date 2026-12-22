"""Dead bug: on the back, arms up and knees over the hips; opposite arm and leg reach out, then the other pair."""
import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, ease, mix


def build(entry, ctx):
    if entry["key"] != "deadbug.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx)

    def pose(P, t):
        arm = "l" if t < 0.5 else "r"
        leg = "r" if arm == "l" else "l"
        t = (t % 0.5) * 2
        u = ease(t / 0.38) if t < 0.38 else 1 - ease((t - 0.54) / 0.38) if t > 0.54 else 1.0
        lying.trunk(curl=4, neck=4)
        for side in "lr":
            w = u if side == leg else 0
            lying.leg_to(side, mix(90, 6, w), mix(90, 13, w), out=5, toes=mix(5, 25, w))
        for side in "lr":
            w = u if side == arm else 0
            x = SX[side]
            a = kit.rad(mix(0, 78, w))  # from straight up towards the floor behind the head
            d = Vector((x * 0.06, kit.math.sin(a), kit.math.cos(a))).normalized()
            P.arm(side, P.head(f"upperarm_{side}") + 0.517 * d, Vector((x, -0.4, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, 0, 0)))
        return {}

    return kit.make(ctx, pose, kit.cycle(4.6), ["abs"], ["obliques", "quads"], P=lying.P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])
