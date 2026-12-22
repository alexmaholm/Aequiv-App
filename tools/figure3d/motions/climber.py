"""On hands and feet: the knees driven to the chest from a plank, and the crawl."""
import keys
import kit
from kit import SX, Vector
from motions.pushup import CAMERA, Plank


def mountain(ctx):
    """One knee shoots in under the chest as the other leg goes back: they change places in the air."""
    plank = Plank(ctx, wide=0.215)
    P = plank.P
    # over the round of one leg: how far in it is, 0 stretched back on its toes, 1 at the chest
    go = keys.track({0.0: 0.0, 0.12: 0.0, 0.44: 1.0, 0.56: 1.0, 0.88: 0.0})
    # by how far in it is: the ball of the foot behind the hips and over the floor, and how far the heel is tipped up
    foot = keys.tracks({"y": {0: 0.80, 0.5: 0.17}, "z": {0: plank.ball, 0.06: 0.08, 0.17: 0.165, 0.33: 0.175, 0.5: 0.14}, "tip": {0: 62, 0.08: 84, 0.2: 98, 0.36: 94, 0.5: 82}})

    P.reset()
    P.hips((0, 0, 0.60), pitch=98)
    a, reach = P.head("upperarm_l"), 0.988 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
    hip = Vector((0, plank.y + 0.02 - a.y, 0.60 + plank.wrist + reach - a.z))  # the shoulders over the hands, the hips a little higher

    def pose(P, t):
        P.reset()
        P.hips(hip, pitch=98)
        P.gaze(62)
        plank.hands_down((0.6, 0.8, 0.2))
        for side in "lr":
            u = go(t if side == "l" else (t + 0.5) % 1.0)
            f = foot(u / 2)
            ball = (SX[side] * 0.115, hip.y + f["y"], f["z"])
            P.leg(side, P.ankle_on_toes(side, ball, f["tip"]), Vector((0, -0.6, -1)))
            P.foot(side, 0, f["tip"], ball=f["tip"] * (1 - kit.ease(u / 0.45)))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.0), ["abs", "obliques", "quads"], ["delt_front", "chest"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.012, allow=[("upperarm", "torso"), ("leg", "torso")], jerk=keys.FLING)


def build(entry, ctx):
    if entry["key"] == "climber.base.none":
        return mountain(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
