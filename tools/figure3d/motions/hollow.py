"""Hollow hold: a shallow dish, arms and legs long and just off the floor."""
import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, mix


def build(entry, ctx):
    if entry["key"] != "hollow.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx)

    def pose(P, s):
        lying.trunk(curl=mix(27, 30, s), neck=7)
        for side in "lr":
            lying.leg_to(side, 3, mix(18, 20, s), out=3.5, toes=42)
            x = SX[side]
            a = kit.rad(mix(66, 64, s))
            d = Vector((x * 0.12, kit.math.sin(a), kit.math.cos(a))).normalized()
            P.arm(side, P.head(f"upperarm_{side}") + 0.517 * d, Vector((x, -0.4, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, 0, 0)))
        return {}

    return kit.make(ctx, pose, kit.hold(3.0), ["abs"], ["obliques", "quads"], P=lying.P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso")])
