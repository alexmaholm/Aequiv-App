"""Standing dumbbell curl: the elbows stay at the sides while the forearms swing up, palms forward.
Both arms together.

Only the plain two-arm curl is made here. The manifest key curl.base.dumbbell also holds the
alternating, Zottman and reverse curls, which move differently: it must be split before shipping."""
import math

from mathutils import Matrix, Vector

import checks
import contact
import equipment
import figure
import grip
import motion
from motions import standing
from rig import rotate_about_head, update, world

USES = ["grip", "dumbbell", "feet"]
MADE = {"curl.base.dumbbell"}
FPS = 30
PHASES = (0.3, 1.2, 0.3, 1.4, 0.2)  # seconds: hang, curl up, squeeze, lower, hang
UPPERARM = (12, 1)  # degrees out from straight down, and forward
CARRY = 6  # degrees the forearm points further out than the upper arm: the natural carrying angle, palms forward
LOW, HIGH = 12, 140  # forearm, degrees forward from straight down
FOREARM_ROLL = 0.6  # share of the palm's turn taken by the forearm; the wrist takes the rest
CLEAR = 0.005  # metres between the weights and the skin
CAMERA = (Vector((-2.2, -3.6, 0.6)), 58)  # three-quarters from the front, as for the squat


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, t)))


def curl_curve():
    """(lift 0..1, effort 0..1) per frame of one loop."""
    n = [round(p * FPS) for p in PHASES]
    out = [(0.0, 0.25)] * n[0]
    out += [(ease(i / n[1]), 0.25 + 0.75 * ease(2 * i / n[1])) for i in range(n[1])]
    out += [(1.0, 1.0)] * n[2]
    out += [(1 - ease(i / n[3]), 1.0 - 0.75 * ease(i / n[3])) for i in range(n[3])]
    return out + [(0.0, 0.25)] * n[4]


def arm(rig, side, sx, axes):
    """Set one arm at the bottom of the curl with a dumbbell in the hand. Returns the dumbbell."""
    standing._point(rig, f"upperarm_{side}", standing._down(sx, *UPPERARM))
    standing._point(rig, f"lowerarm_{side}", standing._down(sx, UPPERARM[0] + CARRY, LOW))
    fore = rig.pose.bones[f"lowerarm_{side}"]
    hand = rig.pose.bones[f"hand_{side}"]
    rest = grip.rest_frame(rig, side)
    along = (world(rig, f"lowerarm_{side}", tail=True) - world(rig, f"lowerarm_{side}")).normalized()
    palm = Vector((0, -1, 0))
    palm = (palm - palm.dot(along) * along).normalized()
    now = (rig.matrix_world @ hand.matrix).to_3x3() @ rest[1]
    now = (now - now.dot(along) * along).normalized()
    turn = math.atan2(now.cross(palm).dot(along), now.dot(palm))
    at = Matrix.Translation(fore.matrix.translation)
    fore.matrix = at @ Matrix.Rotation(FOREARM_ROLL * turn, 4, along) @ at.inverted() @ fore.matrix
    update()
    hand.matrix = Matrix.Translation(hand.matrix.translation) @ grip.hand_rotation(rest, along, palm).to_4x4()
    update()
    axis = along.cross(palm).normalized()
    wrist = world(rig, f"hand_{side}")
    middle = wrist + grip.WRIST_TO_BAR * along + (equipment.BAR_RADIUS + grip.PALM_DEPTH) * palm
    grip.wrap(rig, side, axes, middle, axis, equipment.BAR_RADIUS, palm, along)
    middle += grip.width_centre(rig, side, middle, axis) * axis  # the hand midway between the weights
    bell = equipment.dumbbell(f"Dumbbell_{side}")
    bell.matrix_world = Matrix.Translation(middle) @ Vector((1, 0, 0)).rotation_difference(axis).to_matrix().to_4x4()
    update()
    mw = bell.matrix_world.copy()
    bell.parent, bell.parent_type, bell.parent_bone = rig, "BONE", f"hand_{side}"
    bell.matrix_world = mw
    update()
    return bell


def build(entry, ctx):
    if entry["key"] not in MADE:
        raise NotImplementedError(f"{entry['key']}: not made yet")
    rig, body = ctx.rig, ctx.body
    axes = {}
    for side in ("l", "r"):  # which way each finger bends
        axes[side] = grip.curl_axes(rig, side, grip.palm_now(rig, side))
    standing.build(entry, ctx)  # planted legs and straight back

    bells = [arm(rig, side, sx, axes[side]) for side, sx in (("l", 1), ("r", -1))]
    for side, bell in zip(("l", "r"), bells):
        grip.press(body, side, equipment.parts(bell)[0])
    forearms = [rig.pose.bones[f"lowerarm_{side}"] for side in ("l", "r")]
    low = []
    for pb in forearms:
        pb.rotation_mode = "QUATERNION"
        update()
        low.append(pb.matrix.copy())

    curve = curl_curve()
    figure.show_skin(False)  # every update would deform 257 000 points
    for f, (s, work) in enumerate(curve, start=1):
        for pb, start in zip(forearms, low):
            pb.matrix = start.copy()
            update()
            rotate_about_head(pb, -math.radians((HIGH - LOW) * s))  # negative X swings a hanging bone forward
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
        ctx.effort.outputs[0].default_value = work
        ctx.effort.outputs[0].keyframe_insert("default_value", frame=f)
    figure.show_skin(True)

    # The shared checks only measure declared contacts, so the weights are checked against the skin here.
    import bpy
    for f in range(1, len(curve) + 1, 4):
        bpy.context.scene.frame_set(f)
        update()
        skin = contact.skin(body)[0]
        for bell in bells:
            gap = equipment.weight_gap(skin, bell)
            assert gap > CLEAR, f"{bell.name}: {gap * 1000:.1f} mm from the skin at frame {f}"
    bpy.context.scene.frame_set(1)

    return motion.Clip(
        frames=len(curve), camera=CAMERA, muscles=["biceps"], uses=USES,
        contacts=[checks.Contact(b.name, "cylinder", b, equipment.BAR_RADIUS, 0.04, axis=(1, 0, 0)) for b in bells],
        anchors=[checks.Anchor(b) for b in ("foot_l", "foot_r", "ball_l", "ball_r", "lowerarm_l", "lowerarm_r")],
        show=[p for b in bells for p in equipment.parts(b)],
        allow_touch=[("upperarm", "torso")])  # hanging, it rests on the lat: the approved picture has the same fold
