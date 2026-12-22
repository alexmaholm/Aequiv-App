"""Glute bridge: on the back with the feet flat, the hips rise until shoulders, hips and knees are in line."""
import math

import kit
from floorwork import CAMERA, Supine
from kit import Vector, mix


def build(entry, ctx):
    if entry["key"] != "bridge.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx)
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l")
    trunk = (P.head("upperarm_l") - P.hip_middle()).length

    def pose(P, s):
        lift = mix(0, 0.205, s)
        turn = math.degrees(math.asin(min(1, lift / trunk)))
        lying.trunk(pitch=-turn)
        # the shoulders stay where they lie; the hips swing up about them
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z + 0.021 * s)))
        P.spine(0, neck=turn * 0.92)
        lying.feet_flat(-0.44, 0.13, 6)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.0, 0.45), ["glutes"], ["hams", "lower_back"], P=P, camera=CAMERA, planted=kit.FEET,
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])
