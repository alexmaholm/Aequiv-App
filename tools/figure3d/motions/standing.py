"""A plain standing figure, 3/4 front, arms relaxed. For getting the body right on its own, before any exercise."""
import math

import grip
import motion
from rig import rotate_about_head, update, world

USES = []
# degrees out from straight down (seen from the front) and forward (seen from the side)
UPPERARM, FOREARM = (12, 0), (8, 9)
THIGH_OUT, SHIN_OUT = 3, 2  # the legs stand almost straight, as in the reference, and just clear each other
FINGER_CURL = 12
FINGERS_TOGETHER = 0.7  # how far the splayed rest fingers close towards the middle one


def _point(rig, bone, want):
    """Turn a bone about its head until it points along `want`."""
    from mathutils import Matrix

    pb = rig.pose.bones[bone]
    d = world(rig, bone, tail=True) - world(rig, bone)
    head = Matrix.Translation(pb.matrix.translation)
    turn = d.rotation_difference(want).to_matrix().to_4x4()
    pb.matrix = head @ turn @ head.inverted() @ pb.matrix
    update()


def _down(sx, out_deg, forward_deg):
    from mathutils import Vector

    return Vector((sx * math.tan(math.radians(out_deg)), -math.tan(math.radians(forward_deg)), -1))


def _close_fingers(rig, side):
    mid = world(rig, f"middle_01_{side}", tail=True) - world(rig, f"middle_01_{side}")
    for finger in ("index", "ring", "pinky"):
        bone = f"{finger}_01_{side}"
        d = world(rig, bone, tail=True) - world(rig, bone)
        _point(rig, bone, d.normalized().slerp(mid.normalized(), FINGERS_TOGETHER))


def build(entry, ctx):
    from mathutils import Matrix, Vector

    rig = ctx.rig
    ankle = world(rig, "foot_l").z
    for side, sx in (("l", 1), ("r", -1)):
        _point(rig, f"upperarm_{side}", _down(sx, *UPPERARM))
        _point(rig, f"lowerarm_{side}", _down(sx, *FOREARM))
        hand = rig.pose.bones[f"hand_{side}"]  # straight wrist, palm to the thigh
        along = _down(sx, *FOREARM).normalized()
        turn = grip.hand_rotation(grip.rest_frame(rig, side), along, Vector((-sx, 0, 0)))
        hand.matrix = Matrix.Translation(hand.matrix.translation) @ turn.to_4x4()
        update()
        _close_fingers(rig, side)
        grip.open_hand(rig, side, Vector((-sx, 0, 0)), deg=-FINGER_CURL)
        d = world(rig, f"thigh_{side}", tail=True) - world(rig, f"thigh_{side}")
        turned = math.atan2(sx * d.x, -d.z) - math.radians(THIGH_OUT)
        rotate_about_head(rig.pose.bones[f"thigh_{side}"], sx * turned, "Y")
        d = world(rig, f"calf_{side}", tail=True) - world(rig, f"calf_{side}")
        bent = math.atan2(sx * d.x, -d.z) - math.radians(SHIN_OUT)
        rotate_about_head(rig.pose.bones[f"calf_{side}"], sx * bent, "Y")
        rotate_about_head(rig.pose.bones[f"foot_{side}"], -sx * (turned + bent), "Y")  # the sole stays flat
    update()
    rig.location.z += ankle - world(rig, "foot_l").z  # straighter legs reach lower: keep the soles on the floor
    update()
    return motion.Clip(frames=2, camera=(Vector((-2.2, -3.6, 0.6)), 58), contacts=[], anchors=[], muscles=[])
