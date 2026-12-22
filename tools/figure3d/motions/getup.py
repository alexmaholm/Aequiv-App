"""The Turkish get-up: from the back to standing with a weight held over the head, and the same way down again."""
import math

import numpy as np

import equipment
import hands
import keys
import kit
from gait import CAMERA, TOUCH
from kit import SX, Matrix, Quaternion, Vector, rad
from motions.burpee import WALK, wrist_height

SPOT, FOOT = (0.600, 0.420), (0.170, -0.420)  # the right hand on the floor and the left foot, which never leaves it
UPRIGHT = ((0, 0, 1), (1, 0, 0))
# seconds: the way up; the clip runs back the same way
FLAT, ELBOW, HAND, BRIDGE, KNEE, TALL, STOOD, TURN = 0.20, 0.95, 1.50, 2.00, 2.70, 3.35, 4.30, 4.55


def frame(up, left):
    """The rotation that takes the upright body to one whose spine points `up` and whose left side is at `left`."""
    u, l = Vector(up).normalized(), Vector(left)
    l = (l - l.dot(u) * u).normalized()
    return Matrix((l, u.cross(l), u)).transposed()


def place(P, hip, pelvis, chest):
    """Pelvis and chest by their own directions, the back bent evenly between them."""
    P.reset()
    a, b = frame(*pelvis), frame(*chest)
    P.hips(hip)
    P.turn("pelvis", a.to_quaternion(), about=P.hip_middle())
    third = Quaternion().slerp((b @ a.inverted()).to_quaternion(), 1 / 3)
    for bone in ("spine_01", "spine_02", "spine_03"):
        P.turn(bone, third)


def look(P, way, most=48.0):
    """Turn neck and head towards `way`, no further than a neck does."""
    face = P.M["head"].to_3x3() @ P.base["head"].to_3x3().inverted() @ kit.FORWARD
    q = face.rotation_difference(Vector(way).normalized())
    axis, turn = q.to_axis_angle()
    for bone in ("neck_01", "head"):
        P.turn(bone, Quaternion(axis, min(turn, rad(most)) / 2))


def getup(ctx):
    P = kit.Poser(ctx.rig)
    wrist = wrist_height(ctx, P)
    skin = kit.Skin(ctx, P)
    bell = equipment.kettlebell(horn=0.12)
    hands.use(P, "grip", sides="l")
    hands.use(P, "flat", sides="r")
    body = {
        "hip": {0: (0.0, 0.130, 0.10), FLAT: (0.0, 0.130, 0.10), ELBOW: (-0.010, 0.120, 0.11), HAND: (-0.020, 0.090, 0.11), BRIDGE: (-0.050, 0.060, 0.390), 2.32: (-0.075, 0.150, 0.520), KNEE: (-0.055, 0.230, 0.600), TALL: (-0.020, 0.150, 0.640), 3.75: (-0.005, -0.09, 0.800), STOOD: (0.010, -0.400, 1.043)},
        "pelvis_up": {0: (0, 1, 0), FLAT: (0, 1, 0), ELBOW: (-0.22, 0.80, 0.55), HAND: (-0.20, 0.42, 0.88), BRIDGE: (-0.50, 0.62, 0.60), KNEE: (-0.62, 0.28, 0.73), TALL: (0, 0.02, 1), 3.75: (0, -0.16, 1), STOOD: (0, 0, 1)},
        "pelvis_left": {0: (1, 0, 0), FLAT: (1, 0, 0), ELBOW: (0.94, 0.12, 0.30), HAND: (0.96, 0.05, 0.22), BRIDGE: (0.76, 0.05, 0.62), KNEE: (0.74, 0.0, 0.66), TALL: (1, 0, 0), STOOD: (1, 0, 0)},
        "chest_up": {0: (0, 1, 0), FLAT: (0, 1, 0), ELBOW: (-0.46, 0.60, 0.66), HAND: (-0.34, 0.30, 0.88), BRIDGE: (-0.62, 0.50, 0.60), KNEE: (-0.86, 0.36, 0.36), TALL: (0, 0.03, 1), 3.75: (0, -0.08, 1), STOOD: (0, 0.02, 1)},
        "chest_left": {0: (1, 0, 0), FLAT: (0.98, 0, 0.12), ELBOW: (0.72, -0.05, 0.68), HAND: (0.80, 0.05, 0.60), BRIDGE: (0.56, 0.0, 0.83), KNEE: (0.34, 0.0, 0.94), TALL: (1, 0, 0), STOOD: (1, 0, 0)},
        "look": {0: (0, 0.12, 1), FLAT: (0, 0.0, 1), ELBOW: (0.12, -0.50, 0.85), HAND: (0.12, -0.65, 0.75), BRIDGE: (0.05, -0.75, 0.65), KNEE: (0.05, -0.85, 0.50), TALL: (0, -1, 0.05), STOOD: (0, -1, 0)},
        # the right leg: long on the floor, drawn back under the hips to its knee, and forward beside the other foot
        "out": {0: 0.610, BRIDGE: 0.590, 2.34: 0.340, KNEE: 0.165, 3.30: 0.165, STOOD - 0.12: 0.150}, "y": {0: -0.800, BRIDGE: -0.780, 2.34: 0.060, KNEE: 0.690, 3.42: 0.690, STOOD - 0.12: -0.420},
        "up": {0: 0, BRIDGE: 0, 2.20: 0.10, 2.42: 0.12, KNEE: 0, 3.42: 0, 3.80: 0.075, STOOD - 0.12: 0}, "tip": {0: -75, BRIDGE: -70, 2.34: 14, KNEE: 68, 3.36: 68, 3.62: 62, STOOD - 0.12: 0}, "toes": {0: 28, BRIDGE: 26, KNEE: 4, STOOD: 9},
        "knee": {0: (0, 0, 1), 1.6: (0, -0.1, 1), BRIDGE: (0.3, -0.3, 0.9), 2.34: (0.8, -0.6, 0.1), KNEE: (0.03, -0.76, -0.65), 3.36: (0.03, -0.80, -0.60), 3.75: (0.05, -1, -0.2), STOOD: (0.12, -1, 0)},
        "plant": {0: 1, KNEE + 0.08: 1, KNEE + 0.42: 0}, "elbow": {0: (0.62, 0.78, 0.05), FLAT: (0.62, 0.78, 0.0), ELBOW: (0.35, 0.62, -0.70), HAND: (0.35, 1, -0.3), BRIDGE: (0.4, 1, 0.0), KNEE: (0.3, 1, 0.1)},
        "free": {0: (20, 0), KNEE: (34, -6), TALL: (28, 0), STOOD: (17, 0)},
    }
    def trunk(v, lift=0.0):
        place(P, Vector(v["hip"]) + Vector((0, 0, lift)), (v["pelvis_up"], v["pelvis_left"]), (v["chest_up"], v["chest_left"]))

    total = 2 * TURN
    up = keys.timed(total, {n: {**k, TURN: k[max(k)]} for n, k in body.items()})
    # while the figure lies and sits its skin rests on the floor, whatever way it leans
    when = [HAND * i / 8 for i in range(9)] + [HAND + 0.12]
    rest = []
    for t in when:
        trunk(up(t / total))
        rest.append(-0.002 - skin.low("pelvis", "spine", "clavicle", "neck", "head"))
    fade = lambda t: 1 - kit.ease((t - HAND) / 0.30)

    def pose(P, t):
        t = min(t, 1 - t) * total
        v = up(t / total)
        trunk(v, float(np.interp(t, when, rest)) * fade(t))
        look(P, v["look"])
        keys.step(P, "l", *FOOT, toes=9, knee=(0.16, -0.7, 0.7))
        keys.step(P, "r", v["out"], v["y"], max(0.0, v["up"]), v["tip"], v["toes"], knee=v["knee"])
        keys.arm(P, "r", *v["free"], 14)
        keys.plant(P, "r", v["plant"], (*SPOT, wrist), out=96, pole=v["elbow"])
        a = P.head("upperarm_l")
        thumb = kit.BACK
        at = P.hold("l", a + Vector((0, 0, 0.9)), thumb, Vector((0.6, 0.8, 0.0))).translation
        along = (P.head("hand_l") - P.head("lowerarm_l")).normalized()
        return {bell: equipment.on_the_back(at, thumb, along, along.cross(thumb))}

    return kit.make(ctx, pose, keys.pulse(total, keys.track({0: 0.5, 0.10: 0.9, 0.3: 1, 0.42: 0.8, 0.5: 0.6, 0.6: 0.8, 0.9: 0.8})), ["core", "shoulders", "glutes"], ["quads", "triceps", "back"], P=P,
                    held=[kit.Held("l", equipment.parts(bell)[0], bell)], planted=("foot_l", "ball_l"), slack=0.006, camera=CAMERA, jerk=keys.FLING, soft={"Bell": 0.014}, allow=[*TOUCH, *WALK, ("arm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] != "getup.base.kettlebell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    return getup(ctx)
