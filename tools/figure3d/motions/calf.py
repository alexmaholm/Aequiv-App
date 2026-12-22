"""Calf raises: straight legs, the heels rise and the body goes straight up over the balls of the feet."""
import hands
import kit
from kit import FORWARD, SX, Vector, direction, mix

CAMERA = Vector((-3.5, -2.3, 0.4))
WIDTH = 0.135


def build(entry, ctx):
    if entry["key"] != "calf.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    ball = {s: None for s in "lr"}
    kit.stand(P, WIDTH, 6)
    for side in "lr":
        ball[side] = P.head(f"ball_{side}")
    ground = ball["l"].z

    def pose(P, s):
        pitch = mix(0, 40, s)
        for side in "lr":
            ball[side].z = ground + 0.008 * s  # rolling on to the toes lifts the joint a little

        def place(back):
            P.hips((0, back, kit.HIP))
            ankle = P.ankle_on_toes("l", ball["l"], pitch, 6)  # where the heels' lift takes it; the hips ride on it
            up = kit.leg_height(P, back - ankle.y, ankle.x - 0.105)
            lean = kit.math.degrees(kit.math.atan2(ankle.y - back, up))  # the body stays one straight line
            P.hips((0, back, ankle.z + up - mix(0.005, 0, s)), pitch=max(0.0, lean) * s)
            for side in "lr":
                P.on_toes(side, ball[side], pitch, 6)
                fore = direction(7, 6, side)
                P.limb("arm", side, P.head(f"upperarm_{side}") + 0.266 * direction(11, 0, side)
                       + 0.256 * fore, kit.BACK)
                P.hand(side, fore, -SX[side] * kit.LEFT)
            return {}, ()
        aim = mix(mix(kit.MIDFOOT, ball["l"].y, 0.5), ball["l"].y, kit.ease(s * 1.5))
        return kit.balanced(P, place, aim)

    return kit.make(ctx, pose, kit.reps(0.9, 0.45), ["calves"], ["shins"], P=P, camera=CAMERA,
                    planted=("ball_l", "ball_r"), slack=0.012, allow=[("upperarm", "torso")])
