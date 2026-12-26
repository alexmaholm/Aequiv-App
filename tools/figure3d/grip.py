"""A hand that holds a bar: the palm is turned to face the bar, the bar lies across the palm, and
each finger searches its three joint angles together for the pose that rests on the bar the way a
real grip does. Works for any cylinder (bar, dumbbell handle, cable handle) given its axis."""
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_line

import rig as rigs

FINGERS = ("index", "middle", "ring", "pinky")
# The approved figure's hand (agg84), measured on its skin; it is three quarters the size of the MPFB hand.
SKIN = 0.0095  # half the thickness of a finger
THUMB_SKIN = 0.012  # and of the thumb
PITCH = 0.022  # sideways from one finger bone to the next in a closed fist: as far apart as the knuckles
THUMB_CLEAR = SKIN + THUMB_SKIN + 0.001  # thumb bone to finger bone: closer and the skins merge
WRIST_TO_BAR = 0.078  # the bar lies across the palm this far up from the wrist: at the base of the fingers,
# so the palm and thumb show under it and the fingers close over it (closer in, the hand hooks over the top)
PALM_DEPTH = 0.021  # wrist bone to palm skin where the bar lies
last_angles = {}  # the joints the latest hold() chose, per finger, in degrees


def update():
    bpy.context.view_layer.update()


def head(rig, bone):
    return rig.matrix_world @ rig.pose.bones[bone].head


def tail(rig, bone):
    return rig.matrix_world @ rig.pose.bones[bone].tail


def rest_frame(rig, side):
    """The hand's own axes, in the hand bone's local space: along (wrist to fingers), across
    (index to pinky) and palm (out of the palm). The palm side is the one the A-pose palm faces:
    down and in, towards the thigh."""
    bones = rig.data.bones
    hand = bones[f"hand_{side}"].matrix_local.to_3x3()
    along = hand @ Vector((0, 1, 0))
    across = bones[f"pinky_01_{side}"].head_local - bones[f"index_01_{side}"].head_local
    across = (across - across.dot(along) * along).normalized()
    palm = along.cross(across).normalized()
    sx = 1 if bones[f"hand_{side}"].head_local.x > 0 else -1
    if palm.dot(Vector((-sx, 0, -0.6))) < 0:
        palm = -palm
    inv = hand.inverted()
    return inv @ along, inv @ palm


def palm_now(rig, side):
    """Out of the palm as the hand is posed right now, in world space."""
    return (rig.matrix_world @ rig.pose.bones[f"hand_{side}"].matrix).to_3x3() @ rest_frame(rig, side)[1]


def basis(a, b):
    c = a.cross(b).normalized()
    return Matrix((a, b, c)).transposed()


def hand_rotation(rest, along_w, palm_w):
    """World rotation that turns the hand's local along/palm axes onto the wanted ones."""
    along_l, palm_l = rest
    palm_w = (palm_w - palm_w.dot(along_w) * along_w).normalized()
    return basis(along_w.normalized(), palm_w) @ basis(along_l, palm_l).inverted()


def curl_axes(rig, side, palm_w):
    """Per finger: which local axis and sign bends it towards the palm."""
    axes = {}
    for finger in FINGERS + ("thumb",):
        b = rig.pose.bones[f"{finger}_02_{side}"]
        b.rotation_mode = "XYZ"
        update()
        base = tail(rig, b.name)
        best = None
        for axis in (0, 2):
            for sign in (1, -1):
                e = [0.0, 0.0, 0.0]
                e[axis] = sign * math.radians(20)
                b.rotation_euler = e
                update()
                gain = (tail(rig, b.name) - base).dot(palm_w)
                if best is None or gain > best[0]:
                    best = (gain, axis, sign)
                b.rotation_euler = (0, 0, 0)
        axes[finger] = best[1:]
    update()
    return axes


def open_hand(rig, side, palm_w, deg=16):
    """Straighten the fingers a little from the rest pose, so an empty hand hangs relaxed, not clawed."""
    for finger, (axis, sign) in curl_axes(rig, side, palm_w).items():
        if finger == "thumb":
            continue
        for i, share in zip((1, 2, 3), RATIO):
            e = [0.0, 0.0, 0.0]
            e[axis] = -sign * math.radians(deg) * share
            _set(rig, f"{finger}_0{i}_{side}", e)
    update()


def dist_to_axis(p, origin, axis):
    v = p - origin
    return (v - v.dot(axis) * axis).length


SAMPLES = (0.35, 0.7, 1.0)
RATIO = (1.0, 1.15, 0.75)  # how a relaxed hand shares a curl across its three joints


def thumb_gap(rig, side):
    """The smallest distance from the thumb's outer two segments to any finger segment, and the
    cost of coming closer than THUMB_CLEAR."""
    bones = [(head(rig, n), tail(rig, n)) for n in (f"{f}_0{i}_{side}" for f in FINGERS for i in (1, 2, 3))]
    nearest, cost = 1.0, 0.0
    for i in (2, 3):
        h, t = head(rig, f"thumb_0{i}_{side}"), tail(rig, f"thumb_0{i}_{side}")
        for k in (0.0,) + SAMPLES:
            p = h.lerp(t, k)
            d = min((p - a.lerp(b, min(1.0, max(0.0, intersect_point_line(p, a, b)[1])))).length for a, b in bones)
            nearest = min(nearest, d)
            cost += 200 * max(0.0, THUMB_CLEAR - d) ** 2
    return nearest, cost


def _set(rig, bone, rot):
    b = rig.pose.bones[bone]
    b.rotation_mode = "XYZ"
    b.rotation_euler = rot


def _cost(rig, side, finger, origin, axis, R, angles, prior, extra=None):
    """Low when every segment lies on the bar's skin, high when it sinks in or the joints share
    the bend unnaturally (the 'broken finger' look)."""
    update()
    c = 0.0
    for i in (1, 2, 3):
        name = f"{finger}_0{i}_{side}"
        h, t = head(rig, name), tail(rig, name)
        for k in SAMPLES:
            d = dist_to_axis(h.lerp(t, k), origin, axis)
            c += 40 * max(0.0, R - d) ** 2 + (max(0.0, d - R) ** 2 if i > 1 or k == 1.0 else 0.0)
    return c + prior(angles) + (extra() if extra else 0.0)


def wrap(rig, side, axes, origin, axis, radius, palm_w, along_w, back=0.0):
    """Close each finger round the bar by searching its joint angles (coordinate descent) for the
    pose where the segments rest on the bar without sinking in, with the joints bending together
    the way a real grip does. `back`: how far (radians) the knuckles may bend back, for a bar that
    lies out on the fingers; the thumb is then left as it is."""
    axis = axis.normalized()
    chosen = {}
    for finger in FINGERS + (() if back else ("thumb",)):
        R = radius + (THUMB_SKIN if finger == "thumb" else SKIN)
        ax, sign = axes[finger]
        spread = 2 - ax  # the other hinge axis of the knuckle: side to side
        if finger == "thumb":
            # thumb base swings freely (3 axes), the two outer joints hinge
            angles = [0.0, 0.0, 0.0, 0.0, 0.0]

            def apply(a):
                _set(rig, f"thumb_01_{side}", (a[0], a[1], a[2]))
                for j, v in ((2, a[3]), (3, a[4])):
                    e = [0.0, 0.0, 0.0]; e[ax] = sign * v
                    _set(rig, f"thumb_0{j}_{side}", e)

            def prior(a):
                return 0.02 * (a[0] ** 2 + a[1] ** 2 + a[2] ** 2) * 1e-3 + 2e-4 * (a[4] - 0.8 * a[3]) ** 2
            lo, hi = [-1.2] * 3 + [-1.4, -1.4], [1.2] * 3 + [1.4, 1.4]  # the thumb flexes across the palm, so either hinge sign may close it
            def meet():  # as the reference: the tip climbs the far face of the bar beside the index, closing a ring
                tip, ref = tail(rig, f"thumb_03_{side}"), tail(rig, f"index_03_{side}")
                away = (head(rig, f"index_01_{side}") - head(rig, f"pinky_01_{side}")).dot(axis)
                at = origin + axis * ((ref - origin).dot(axis) + math.copysign(0.4 * THUMB_CLEAR, away))
                target = at + R * (0.7 * palm_w + 0.7 * along_w).normalized()
                return 6 * (tip - target).length_squared + thumb_gap(rig, side)[1]
        else:
            angles = [0.0, 0.0, 0.0, 0.0]  # curl 1, 2, 3, spread

            def apply(a):
                e = [0.0, 0.0, 0.0]; e[ax] = sign * a[0]; e[spread] = a[3]
                _set(rig, f"{finger}_01_{side}", e)
                for j in (2, 3):
                    e = [0.0, 0.0, 0.0]; e[ax] = sign * a[j - 1]
                    _set(rig, f"{finger}_0{j}_{side}", e)

            def prior(a):
                # joints share the curl like RATIO; fingers stay together
                share = 0.0 if back else (a[1] - RATIO[1] * a[0]) ** 2
                return (2e-4 if prev else 2e-3) * a[3] ** 2 + 2e-4 * (share + (a[2] - RATIO[2] / RATIO[1] * a[1]) ** 2)
            lo, hi = [-back, 0.0, 0.0, -0.25], [1.6, 1.75, 1.3, 0.25]
            prev = FINGERS[FINGERS.index(finger) - 1] if finger != FINGERS[0] else None

            def meet():  # side by side with the finger before it, as in a closed fist
                if prev is None:
                    return 0.0
                return sum(2 * (abs((tail(rig, f"{finger}_0{i}_{side}") - tail(rig, f"{prev}_0{i}_{side}")).dot(axis))
                                - PITCH) ** 2 for i in (1, 2, 3))
        starts = [angles]
        if finger == "thumb":
            g = (-0.7, 0.0, 0.7)
            starts = [[a, b, c, h, h] for a in g for b in g for c in g for h in (-0.5, 0.5)]
        def cost(a):
            apply(a)
            return _cost(rig, side, finger, origin, axis, R, a, prior, meet)

        def descend(angles):
            best = cost(angles)
            for step in (math.radians(16), math.radians(8), math.radians(4), math.radians(2), math.radians(1)):
                improved = True
                while improved:
                    improved = False
                    for p in range(len(angles)):
                        for d in (step, -step):
                            trial = list(angles)
                            trial[p] = min(hi[p], max(lo[p], trial[p] + d))
                            c = cost(trial)
                            if c < best - 1e-12:
                                best, angles, improved = c, trial, True
            return best, angles

        # the thumb has several resting places, so descend from the most promising starts, not just one
        angles = min((descend(list(st)) for st in sorted(starts, key=cost)[:8]), key=lambda r: r[0])[1]
        apply(angles)
        chosen[finger] = [math.degrees(x) for x in angles]
    return chosen


def press(body, side, bar):
    """Let the hand's skin give way where it presses on `bar` (the cylinder object), as soft tissue does: the
    ball of the thumb bulges off its bone, so no pose of the bones alone keeps it out of the bar."""
    hand = {g.index for g in body.vertex_groups
            if g.name.endswith(f"_{side}") and g.name.split("_")[0] in FINGERS + ("thumb", "hand")}
    soft = body.vertex_groups.new(name=f"press_{side}")
    soft.add([v.index for v in body.data.vertices if any(g.group in hand and g.weight > 0.05 for g in v.groups)],
             1.0, "REPLACE")
    m = body.modifiers.new(f"Press_{side}", "SHRINKWRAP")
    m.target, m.vertex_group = bar, soft.name
    m.wrap_method, m.wrap_mode = "NEAREST_SURFACEPOINT", "OUTSIDE"
    body.modifiers.move(len(body.modifiers) - 1, 1)  # right after the armature
    update()


def width_centre(rig, side, origin, axis):
    """How far along `axis` from `origin` the middle of the closed hand lies, thumb included."""
    names = [f"{f}_0{i}_{side}" for f in FINGERS + ("thumb",) for i in (2, 3)]
    along = [(p - origin).dot(axis) for n in names for p in (head(rig, n), tail(rig, n))]
    return (min(along) + max(along)) / 2


def hold(rig, side, origin, axis, radius, palm_w, along_w, at, elbow_want, parent=None):
    """Put the hand on the cylinder at `at`, palm facing `palm_w`, fingers pointing `along_w`; solve
    the arm to it with the elbow towards `elbow_want`; then close the fingers. Returns the hand's
    target empty (parent it to the equipment so the hand follows it)."""
    global last_angles
    rest = rest_frame(rig, side)
    axes = curl_axes(rig, side, palm_now(rig, side))
    wrist = at - WRIST_TO_BAR * along_w - (radius + PALM_DEPTH) * palm_w
    hand = rigs.empty(f"Hand_{side}", wrist, parent=parent)
    mw = Matrix.Translation(wrist) @ hand_rotation(rest, along_w, palm_w).to_4x4()
    hand.matrix_world = mw
    pole = rigs.empty(f"ElbowPole_{side}", rigs.world(rig, f"lowerarm_{side}") + 0.6 * elbow_want.normalized(),
                      parent=parent)
    c = rigs.ik(rig, f"lowerarm_{side}", hand, pole)
    rigs.calibrate_pole(rig, c, f"lowerarm_{side}", elbow_want)
    turn = rig.pose.bones[f"hand_{side}"].constraints.new("COPY_ROTATION")
    turn.target = hand
    update()
    last_angles = wrap(rig, side, axes, origin, axis, radius, palm_w.normalized(), along_w.normalized())
    return hand
