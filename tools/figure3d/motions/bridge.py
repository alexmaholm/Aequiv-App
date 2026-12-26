"""Glute bridge: on the back with the feet flat, the hips rise until shoulders, hips and knees are in line."""
import math

import kit
from floorwork import CAMERA, Supine
from kit import SX, Matrix, Vector, mix, rad

TIP = -48  # on its heel, the toes up: as the shin lies almost flat, a flat foot would break the ankle


def bridge(ctx, how="both", top=0.45):
    """`how`: both feet, "band" round the knees, "frog" with the soles together, or "oneleg". `top`: seconds held up."""
    from bands import Loop
    lying = Supine(ctx)
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l")
    trunk = (P.head("upperarm_l") - P.hip_middle()).length
    height = {"frog": 0.165}.get(how, 0.205)
    edge = [0.045]  # how high the ankles lie with the soles together

    def legs(s):
        if how == "frog":
            for side in "lr":
                x = SX[side]
                P.leg(side, Vector((x * 0.083, -0.375, edge[0])), Vector((x, -0.25, mix(0.40, 0.75, s))))
                P.orient(f"foot_{side}", Matrix.Rotation(rad(x * 78), 3, "Y") @ P.flat_foot(side))
            return
        if how == "band":  # the knees press out against it as the hips come up
            for side in "lr":
                x = SX[side]
                P.leg(side, Vector((x * 0.145, -0.44, kit.ANKLE)), Vector((x * mix(0.02, 0.16, s), -0.3, 1)))
                P.foot(side, 8)
            return
        lying.feet_flat(-0.44, 0.13 if how == "both" else 0.10, 6)
        if how == "oneleg":  # the free leg straight, its thigh beside the other
            d = P.head("calf_r") - P.head("thigh_r")
            lying.leg_to("l", 7, math.degrees(math.atan2(d.z, -d.y)), out=2, toes=6)

    def pose(P, s):
        lift = mix(0, height, s)
        turn = math.degrees(math.asin(min(1, lift / trunk)))
        lying.trunk(pitch=-turn)
        # the shoulders stay where they lie; the hips swing up about them
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z + 0.021 * s)))
        P.spine(0, neck=turn * 0.92)
        legs(s)
        lying.arms_beside()
        return loop.lay() if loop else {}

    loop = None
    if how == "frog":
        for _ in range(3):
            pose(P, 0.0)
            edge[0] -= lying.skin.low("foot", "ball") - 0.001
    if how == "band":
        pose(P, 0.0)
        loop = Loop(P, lying.skin, "thigh", 0.335, kinds=("thigh",))  # not the shins, which stand in the same plane
    work, helping = ["glutes"], ["hams", "lower_back"]
    if how == "oneleg":
        work, helping = ["glutes@r"], ["hams@r", "lower_back"]
    if how == "band":
        work = ["glutes", "glute_side"]
    return kit.make(ctx, pose, kit.reps(0.7, 0.2) if how == "frog" else kit.reps(1.0, top), work, helping, P=P, camera=CAMERA,
                    planted=kit.FEET if how != "oneleg" else ("foot_r", "ball_r"), slack=0.006, soft={"Wrap": 0.008, "Band": 0.008},
                    allow=[("upperarm", "torso"), ("leg", "torso")] + ([("foot", "foot"), ("ball", "ball"), ("foot", "ball")] if how == "frog" else []))


def raised(ctx):
    """The heels on a bench, the shoulders on the floor: the hips rise until the body is one line."""
    import equipment
    high = 0.36
    lying = Supine(ctx, press=0.010)
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l").copy()
    trunk = (P.head("upperarm_l") - P.hip_middle()).length
    foot = P.hip_middle().y - 0.66
    step = equipment.group("Bench", [equipment.block("Seat", (0.62, 0.36, 0.08), (0, foot - 0.06, high - 0.04)),
                                     *[equipment.tube("Leg", (x, foot - 0.06, high - 0.08), (x, foot - 0.06, 0.03), 0.026) for x in (-0.24, 0.24)],
                                     *[equipment.tube("Foot", (x, foot - 0.22, 0.024), (x, foot + 0.10, 0.024), 0.024) for x in (-0.24, 0.24)]])
    P.foot("l", 6, TIP)
    heel = P.head("foot_l").z - lying.skin.low("foot_l", "ball_l") - 0.003

    def pose(P, s):
        lift = mix(0, 0.27, s)
        turn = math.degrees(math.asin(lift / trunk))
        lying.trunk(pitch=-turn)
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z + 0.035 * s)))
        P.spine(0, neck=turn * 0.92)
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * 0.125, foot, high + heel)), Vector((x * 0.1, -0.35, 1)))
            P.foot(side, 6, TIP)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.0, 0.45), ["glutes"], ["hams", "lower_back"], P=P, camera=CAMERA, static=[step], slack=0.006,
                    planted=("foot_l", "foot_r"), on={"foot_l": high, "foot_r": high},
                    soft={"Seat": 0.012}, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] in ("bridge.base.none", "bridge.hold.none"):
        return bridge(ctx, top=2.5 if "hold" in entry["key"] else 1.0)
    how = {"bridge.base.band": "band", "bridge.frog.none": "frog", "bridge.oneleg.none": "oneleg"}.get(entry["key"])
    if not how:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return bridge(ctx, how)
