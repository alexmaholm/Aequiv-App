"""Russian twist: seated and leaning back, the hands together, the trunk turns from side to side."""
import math

import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, mix


def build(entry, ctx):
    if entry["key"] == "twist.rotarytorso.none-machine":
        from motions.rotary import rotary
        return rotary(ctx)
    if entry["key"] != "twist.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx, finger="loose")
    P = lying.P
    drop = [0.0]

    def pose(P, t):
        w = math.sin(2 * math.pi * t)
        lying.trunk(pitch=46, lift=drop[0])
        P.spine(18, twist=44 * w, neck=-4, head=10 * w)
        lying.feet_flat(-0.66, 0.11, 4)
        r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        mid = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
        goal = mid + r @ Vector((0, -0.42, -0.10))
        for side in "lr":
            x = SX[side]
            out = r @ Vector((x, 0, 0))
            P.arm(side, goal + 0.045 * out - r @ Vector((0, -0.06, 0)), r @ Vector((x, 0.35, -0.6)))
            P.hand(side, r @ Vector((-x * 0.10, -0.9, -0.25)), -out)
        return {}

    skin = lying.skin
    for _ in range(3):  # leaning back on the seat: down until it touches
        pose(P, 0)
        drop[0] += -skin.low("pelvis", "spine") - 0.001

    return kit.make(ctx, pose, kit.cycle(2.4), ["obliques"], ["abs"], P=P, camera=Vector((-2.6, -3.0, 1.2)), planted=kit.FEET, slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "hand"), ("arm", "arm")])
