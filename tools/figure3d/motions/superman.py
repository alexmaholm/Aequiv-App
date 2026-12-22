"""Superman: face down, arms and legs lift together."""
import math

import hands
import kit
from kit import SX, Vector, mix

CAMERA = Vector((-3.0, -2.5, 1.15))


def build(entry, ctx):
    how = entry["key"].split(".")[1]
    if how not in ("base", "armpull", "backraise"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    state = {"hip": 0.17, "arm": 0.05, "leg": 0.06}

    def lay(s, measure=False):
        P.reset()
        P.hips((0, 0, state["hip"]), pitch=90)
        up = s if how != "armpull" else min(1.0, 0.62 + 0.38 * s)  # the chest is up the whole time while the arms pull
        P.spine(mix(3, -24, up), neck=mix(-14, -6, up))
        for side in "lr":
            x = SX[side]
            hip = P.head(f"thigh_{side}")
            reach = 0.994 * (P.length["thigh_l"] + P.length["calf_l"])
            up = mix(state["leg"] - hip.z, 0.27 - hip.z + 0.12, s if how == "base" else 0)
            P.leg(side, hip + reach * Vector((x * 0.05, math.sqrt(1 - (up / reach) ** 2), up / reach)), Vector((0, 0, -1)))
            P.foot(side, 0, mix(150, 160, s) if how == "base" else 150)
            if how == "backraise" and not measure:
                r = P.M["head"].to_3x3() @ P.base["head"].to_3x3().inverted()
                P.arm(side, kit.on_body(P, "head", (x * 0.158, 0.035, 1.755)), P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted() @ Vector((x, 0.15, 0.1)), blade=(16, 4))
                P.hand(side, r @ Vector((-x * 0.28, 0.12, 0.95)), r @ Vector((-x, 0, -0.25)))
                continue
            if how == "armpull" and not measure:
                shoulder = P.head(f"upperarm_{side}")
                far = shoulder + Vector((x * 0.10, -0.485, 0.115))
                near = shoulder + Vector((x * 0.135, -0.055, -0.005))
                at = far.lerp(near, s) + Vector((x * 0.05, 0, 0.02)) * math.sin(math.pi * s)
                P.arm(side, at, kit.mixv((x, 0.2, 0.1), (x * 0.55, 1, 0.35), s), blade=(mix(18, 0, s), mix(4, -14, s)))
                P.hand(side, Vector((x * 0.05, -1, mix(0.12, 0.22, s))), kit.DOWN)
                continue
            shoulder = P.head(f"upperarm_{side}")
            r = 0.515
            rise = mix(state["arm"] - shoulder.z, 0.16, s)
            flat = math.sqrt(r * r - rise * rise)
            P.stretch(side, Vector((x * 0.24 * flat, -0.97 * flat, rise)), Vector((x, 0.2, mix(0.3, -0.2, s))))
            P.hand(side, (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized() * 0.6 + Vector((0, -0.4, 0)), kit.DOWN)

    for _ in range(4):
        lay(0, True)
        state["hip"] += -skin.low("spine", "pelvis", "thigh") - 0.001
        lay(0, True)
        state["arm"] += -skin.low(*kit.HAND, "lowerarm") - 0.001
        state["leg"] += -skin.low("foot", "ball", "calf") - 0.001
        lay(0, True)

    def pose(P, s):
        lay(s)
        return {}

    work = {"base": (["lower_back", "glutes"], ["shoulders", "hams", "upper_back"]), "armpull": (["upper_back", "lower_back"], ["lats", "delt_rear"]), "backraise": (["lower_back"], ["glutes", "upper_back"])}[how]
    return kit.make(ctx, pose, kit.reps(0.95, 0.45), *work, P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("hand", "torso")])
