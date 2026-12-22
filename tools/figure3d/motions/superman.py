"""Superman: face down, arms and legs lift together."""
import math

import hands
import kit
from kit import SX, Vector, mix

CAMERA = Vector((-3.0, -2.5, 1.15))


def build(entry, ctx):
    if entry["key"] != "superman.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    state = {"hip": 0.17, "arm": 0.05, "leg": 0.06}

    def lay(s):
        P.reset()
        P.hips((0, 0, state["hip"]), pitch=90)
        P.spine(mix(3, -24, s), neck=mix(-14, -6, s))
        for side in "lr":
            x = SX[side]
            hip = P.head(f"thigh_{side}")
            reach = 0.994 * (P.length["thigh_l"] + P.length["calf_l"])
            up = mix(state["leg"] - hip.z, 0.27 - hip.z + 0.12, s)
            P.leg(side, hip + reach * Vector((x * 0.05, math.sqrt(1 - (up / reach) ** 2), up / reach)), Vector((0, 0, -1)))
            P.foot(side, 0, mix(150, 160, s))
            shoulder = P.head(f"upperarm_{side}")
            r = 0.515
            rise = mix(state["arm"] - shoulder.z, 0.16, s)
            flat = math.sqrt(r * r - rise * rise)
            P.arm(side, shoulder + Vector((x * 0.24 * flat, -0.97 * flat, rise)), Vector((x, 0.2, mix(0.3, -0.2, s))))
            P.hand(side, (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized() * 0.6 + Vector((0, -0.4, 0)), kit.DOWN)

    for _ in range(4):
        lay(0)
        state["hip"] += -skin.low("spine", "pelvis", "thigh") - 0.001
        lay(0)
        state["arm"] += -skin.low(*kit.HAND, "lowerarm") - 0.001
        state["leg"] += -skin.low("foot", "ball", "calf") - 0.001
        lay(0)

    def pose(P, s):
        lay(s)
        return {}

    return kit.make(ctx, pose, kit.reps(0.95, 0.45), ["lower_back", "glutes"], ["shoulders", "hams", "upper_back"], P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])
