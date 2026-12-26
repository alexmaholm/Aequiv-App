"""Leg curls on the back with the hips up: the heels on a big ball, or on a towel that slides on the floor."""
import math

import equipment
import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, mix, rad


def build(entry, ctx):
    ball = entry["key"] == "ballcurl.base.none"
    if not ball and entry["key"] != "ballcurl.slide.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx)
    P, skin = lying.P, lying.skin
    lying.trunk()
    ground = P.head("upperarm_l").copy()
    trunk = (ground - P.hip_middle()).length
    size, wide = 0.275, 0.085
    gear = equipment.group("Ball", [equipment.ball("Ball", size, (0, 0, 0))]) if ball else equipment.group("Towel", [equipment.block("Towel", (0.44, 0.24, 0.012), (0, 0, 0.006), "band", 0.004)])
    way = kit.reps(1.15, 0.3)

    def hips(rise):
        """The hips `rise` metres over where they lie, the shoulder blades still on the floor."""
        turn = math.degrees(math.asin(min(1, rise / trunk)))
        bend = 1.5 * max(0.0, turn - 26)  # any higher and the upper back stays down while the spine bends
        lying.trunk(pitch=-turn - bend / 2)
        P.spine(bend, neck=(turn - bend / 2) * 0.92)
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z + 0.018 * min(1, rise / 0.2))))

    def pose(P, s):
        hips(mix(0.235, 0.290, s) if ball else mix(0.075, 0.205, s))
        far = mix(-0.905, -0.500, s) if ball else mix(-0.915, -0.440, s)  # the ankles from the hip joints
        hip = P.hip_middle()
        out = {}
        for side in "lr":
            x = SX[side]
            if ball:  # the heel rolls a quarter as far round the ball as it goes along
                roll = rad(mix(-9, 14, s))
                centre = Vector((x * wide, hip.y + far - 0.02, size))
                foot = centre + (size + 0.055) * Vector((0, math.sin(roll), math.cos(roll)))
            else:
                foot = Vector((x * wide, hip.y + far, 0.0))
            tip = mix(-62, -38, s) if ball else mix(-58, -20, s)
            if ball:
                ankle = foot
            else:  # the back of the heel stays on the towel
                q = kit.Quaternion((1, 0, 0), rad(tip))
                ankle = Vector((foot.x, foot.y, 0.013)) + Vector((0, 0, max(0.0, -(q @ Vector((0, 0.052, -kit.ANKLE))).z, -(q @ Vector((0, 0.030, -kit.ANKLE))).z)))
            P.leg(side, ankle, Vector((x * 0.12, -0.25, 1)))
            P.foot(side, 5, tip)
        lying.arms_beside()
        y = hip.y + far
        out[gear] = kit.Matrix.Translation((0, y - 0.02, size)) @ kit.Matrix.Rotation((y - start[0]) / size * -1, 4, "X") if ball else kit.Matrix.Translation((0, y - 0.005, 0))
        return out

    start = [0.0]
    pose(P, 0.0)
    start[0] = P.hip_middle().y - 0.905
    return kit.make(ctx, pose, way, ["hams"], ["glutes", "calves"], P=P, planted=(), camera=CAMERA, soft={"Ball": 0.030, "Towel": 0.006}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])
