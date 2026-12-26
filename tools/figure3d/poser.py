"""Poses the figure by exact arithmetic instead of constraints: the movement says where the hips, feet and
hands are, and which way knees and elbows point; every joint angle follows. All positions are world metres,
the figure faces -Y, its left side is +X. Nothing is evaluated by Blender until key(), so a whole clip
poses in seconds and every frame hits its targets exactly."""
import math

from mathutils import Matrix, Quaternion, Vector

import hands

FORWARD, BACK, UP, DOWN = Vector((0, -1, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))
SX = {"l": 1, "r": -1}
SPINE = (("spine_01", 0.3), ("spine_02", 0.35), ("spine_03", 0.35))
LIMBS = {"arm": ("upperarm", "lowerarm", "hand", BACK), "leg": ("thigh", "calf", "foot", FORWARD)}
BALL = 0.034  # the ball joint over the sole
HALF_RAISED = 70.0  # degrees out from the approved stance
FREE, TURNED = 40.0, 85.0
STRAIGHT = 0.9985  # a limb never locks completely: at full stretch the joint's direction is undefined
FOREARM_ROLL = 0.6  # share of a palm's turn taken by the forearm; the wrist takes the rest
# The shoulder blade follows the arm: beyond START degrees from hanging, SHARE of each degree lifts it.
BLADE_START, BLADE_SHARE, BLADE_MAX = 40.0, 0.28, 34.0


def rad(x):
    return math.radians(x)


def frame(a, b):
    """Rotation whose first axis is `a` and second is `b` made square to it."""
    a = a.normalized()
    b = (b - b.dot(a) * a).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def direction(out=0.0, forward=0.0, side="l"):
    """Unit vector `out` degrees from straight down (away from the body) then `forward` degrees to the front."""
    o, f = rad(out), rad(forward)
    v = Vector((SX[side] * math.sin(o), 0, -math.cos(o)))
    return (Quaternion((1, 0, 0), -f) @ v).normalized()


# Share of the body's mass, from bone to bone, and where along the way its middle lies (Dempster, Winter).
SEGMENTS = ((0.081, "head", None, 0.45), (0.216, "spine_03", "neck_01", 0.35), (0.281, "pelvis", "spine_03", 0.42),
            (0.028, "upperarm_", "lowerarm_", 0.436), (0.022, "lowerarm_", "hand_", 0.68),
            (0.100, "thigh_", "calf_", 0.433), (0.061, "calf_", "foot_", 0.6))


class Poser:
    def __init__(self, rig):
        self.rig, self.world = rig, rig.matrix_world.copy()
        bones = rig.data.bones
        self.order = [b.name for b in bones]  # Blender lists parents before their children
        self.parent = {b.name: b.parent.name if b.parent else None for b in bones}
        self.below = {b.name: [b.name] + [c.name for c in b.children_recursive] for b in bones}
        self.length = {b.name: b.length for b in bones}
        self.rest = {b.name: self.world @ b.matrix_local for b in bones}
        self.base = {pb.name: self.world @ pb.matrix for pb in rig.pose.bones}
        self.hinge = {}  # rest directions, in the bone's own space: along the bone, and the axis it bends about
        for upper, lower, _, pole in LIMBS.values():
            for side in "lr":
                u = (self.rest[f"{lower}_{side}"].translation - self.rest[f"{upper}_{side}"].translation).normalized()
                h = pole.cross(u).normalized()
                for part in (upper, lower):
                    n = f"{part}_{side}"
                    inv = self.rest[n].to_3x3().inverted()
                    self.hinge[n] = (Vector((0, 1, 0)), inv @ h)
        self.last = {}
        self.give = 0.0  # metres before an arm is straight where it starts to slow down; for fast lifts
        self.fingers, self.bar_in_hand = {}, {}  # finger bone -> basis; side -> the bar's matrix in the hand's space
        hands.load(self)
        self.reset()

    # reading ------------------------------------------------------------------------------------------
    def head(self, bone):
        return self.M[bone].translation.copy()

    def tail(self, bone):
        return self.M[bone] @ Vector((0, self.length[bone], 0))

    def basis(self, bone):
        p = self.parent[bone]
        if p is None:
            return self.rest[bone].inverted() @ self.M[bone]
        return (self.M[p] @ self.rest[p].inverted() @ self.rest[bone]).inverted() @ self.M[bone]

    # moving -------------------------------------------------------------------------------------------
    def reset(self):
        """Back to the approved stance."""
        self.M = {n: m.copy() for n, m in self.base.items()}

    def shift(self, bone, by):
        t = Matrix.Translation(by)
        for n in self.below[bone]:
            self.M[n] = t @ self.M[n]

    def turn(self, bone, rotation, about=None):
        """Turn a bone and everything below it about its head (or the point `about`)."""
        at = self.head(bone) if about is None else about
        t = Matrix.Translation(at) @ rotation.to_matrix().to_4x4() @ Matrix.Translation(-at)
        for n in self.below[bone]:
            self.M[n] = t @ self.M[n]

    def orient(self, bone, matrix3):
        """Give a bone the world rotation `matrix3`; what hangs below follows."""
        self.turn(bone, (matrix3 @ self.M[bone].to_3x3().inverted()).to_quaternion())

    def body_axes(self):
        """(right-to-left, up along the spine, forward) of the pelvis as posed, from the approved stance."""
        r = self.M["pelvis"].to_3x3() @ self.base["pelvis"].to_3x3().inverted()
        return r @ Vector((1, 0, 0)), r @ UP, r @ FORWARD

    def hips(self, at=None, pitch=0.0, roll=0.0, yaw=0.0):
        """Place the middle of the hip joints at `at` and lean the whole body: pitch forward, roll to its left."""
        mid = (self.head("thigh_l") + self.head("thigh_r")) / 2
        q = Quaternion((0, 0, 1), rad(yaw)) @ Quaternion((0, 1, 0), rad(roll)) @ Quaternion((1, 0, 0), rad(pitch))
        self.turn("pelvis", q, about=mid)
        if at is not None:
            self.shift("pelvis", Vector(at) - mid)

    def hip_middle(self):
        return (self.head("thigh_l") + self.head("thigh_r")) / 2

    def spine(self, flex=0.0, side=0.0, twist=0.0, neck=None, head=0.0):
        """Bend the back: `flex` forward, `side` to its right, `twist` to its left, shared by the three spine
        bones. `neck` bends neck and head forward (default: they undo 40 % of the flexion)."""
        left, up, fwd = self.body_axes()
        for bone, share in SPINE:
            q = (Quaternion(up, rad(twist * share)) @ Quaternion(fwd, rad(side * share))
                 @ Quaternion(left, rad(flex * share)))
            self.turn(bone, q)
        n = -0.4 * flex if neck is None else neck
        for bone, share in (("neck_01", 0.5), ("head", 0.5)):
            self.turn(bone, Quaternion(up, rad(head * share)) @ Quaternion(left, rad(n * share)))

    def gaze(self, pitch):
        """Tilt neck and head so the face looks `pitch` degrees down from level, whatever the back does."""
        left, _, _ = self.body_axes()
        up_now = (self.M["head"].to_3x3() @ self.base["head"].to_3x3().inverted()) @ UP
        fwd = up_now.cross(left).normalized() * -1
        now = math.degrees(math.atan2(-fwd.z, math.hypot(fwd.x, fwd.y)))
        if up_now.z < 0:
            now = 180 - now
        for bone in ("neck_01", "head"):
            self.turn(bone, Quaternion(left, rad((pitch - now) / 2)))

    def blade(self, side, up=0.0, forward=0.0):
        """Slide the shoulder: `up` degrees towards the ear, `forward` degrees round the ribs."""
        r = self.M["spine_03"].to_3x3() @ self.base["spine_03"].to_3x3().inverted()
        q = Quaternion(r @ UP, rad(-SX[side] * forward)) @ Quaternion(r @ FORWARD, rad(SX[side] * up))
        self.turn(f"clavicle_{side}", q)

    def limb(self, kind, side, target, pole):
        """Two-bone reach: the wrist or ankle to `target`, the elbow or knee towards `pole`."""
        upper, lower = (f"{n}_{side}" for n in LIMBS[kind][:2])
        a, t = self.head(upper), Vector(target)
        l1, l2 = self.length[upper], self.length[lower]
        line = t - a
        most = STRAIGHT * (l1 + l2)
        d = min(line.length, most)
        if kind == "arm" and self.give:
            d -= self.give * math.log1p(math.exp(-abs(line.length - most) / self.give))
        d = max(d, abs(l1 - l2) * 1.02)
        u = line.normalized()
        p = pole - pole.dot(u) * u
        p.normalize()
        cos = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        joint = a + l1 * (cos * u + math.sqrt(max(0.0, 1 - cos * cos)) * p)
        end = a + d * u
        u1, u2 = (joint - a).normalized(), (end - joint).normalized()
        h = p.cross(u).normalized()
        for bone, along in ((upper, u1), (lower, u2)):
            y, h0 = self.hinge[bone]
            self.orient(bone, frame(along, h) @ frame(y, h0).inverted())
        if kind == "arm":
            self.free_roll(side)
        return end

    def free_roll(self, side):
        """The roll bone at the shoulder: the upper arm's direction reached the short way, without its turn. A raised
        arm turns the shoulder with it: from FREE to TURNED degrees of lift the bone goes over to the arm's own roll.
        Measured from the arm half raised to the side, so that the way is never ambiguous."""
        arm, roll, blade = f"upperarm_{side}", f"upperarm_roll_{side}", f"clavicle_{side}"
        if roll not in self.M:
            return
        carried = self.M[blade] @ self.base[blade].inverted()
        stance = self.base[arm].to_3x3()
        aside = stance.col[1].cross(Vector((SX[side], 0, 0))).normalized()  # square to the arm: the way back is exact
        half = carried.to_3x3() @ Quaternion(aside, rad(HALF_RAISED)).to_matrix() @ stance
        way = half.col[1].rotation_difference(self.M[arm].to_3x3().col[1])
        free, own = way @ half.to_quaternion(), self.M[arm].to_quaternion()
        t = min(1.0, max(0.0, (self.lift(side) - FREE) / (TURNED - FREE)))
        self.M[roll] = Matrix.Translation(self.head(arm)) @ free.slerp(own, t * t * (3 - 2 * t)).to_matrix().to_4x4()

    def arm(self, side, wrist, pole, blade=None):
        """Reach with the arm; the shoulder blade follows the upper arm unless `blade` = (up, forward) is given."""
        saved = {n: self.M[n].copy() for n in self.below[f"clavicle_{side}"]}
        if blade is None:
            self.limb("arm", side, wrist, pole)
            blade = self.follow(side)
            self.M.update(saved)
        self.bladed = blade  # for kit.gliding
        self.blade(side, *blade)
        return self.limb("arm", side, wrist, pole)

    def unfold(self, kind, side, start, end, u, bend=0.0):
        """Where the wrist or ankle is on its way between two vectors from the shoulder or hip: the joint opens evenly,
        instead of snapping as the limb gets straight, with `bend` degrees extra halfway."""
        upper, lower = (f"{n}_{side}" for n in LIMBS[kind][:2])
        l1, l2, ways = self.length[upper], self.length[lower], (start, end)
        fold = [math.acos(max(-1.0, min(1.0, (w.length_squared - l1 * l1 - l2 * l2) / (2 * l1 * l2)))) for w in ways]
        turn = fold[0] + (fold[1] - fold[0]) * u + rad(bend) * math.sin(math.pi * u)
        reach = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(turn))
        return self.head(upper) + reach * ways[0].normalized().slerp(ways[1].normalized(), u)

    def stretch(self, side, along, pole, reach=0.985):
        """The arm long in the direction `along`, measured from where the shoulder ends up once its blade follows."""
        upper, lower = f"upperarm_{side}", f"lowerarm_{side}"
        d = reach * (self.length[upper] + self.length[lower]) * Vector(along).normalized()
        saved = {n: self.M[n].copy() for n in self.below[f"clavicle_{side}"]}
        self.limb("arm", side, self.head(upper) + d, pole)
        blade = self.bladed = self.follow(side)
        self.M.update(saved)
        self.blade(side, *blade)
        return self.limb("arm", side, self.head(upper) + d, pole)

    def follow(self, side):
        """How far (up, forward) the shoulder blade goes along with the upper arm as posed."""
        r = (self.M["spine_03"].to_3x3() @ self.base["spine_03"].to_3x3().inverted()).inverted()
        u = r @ (self.tail(f"upperarm_{side}") - self.head(f"upperarm_{side}")).normalized()
        lift = math.degrees(math.acos(max(-1.0, min(1.0, -u.z))))
        up = min(BLADE_MAX, max(0.0, lift - BLADE_START) * BLADE_SHARE)
        reach = math.degrees(math.asin(max(-1.0, min(1.0, -u.y))))
        level = math.sin(rad(min(lift, 180 - lift) if lift > 90 else lift))
        return up, max(-14.0, min(16.0, 0.2 * reach * level))

    def hold(self, side, at, thumb, pole, tilt=0.0, blade=None, along=None):
        """Grip a bar at the point `at`: `thumb` is the direction along the bar that the thumb side points.
        The wrist stays in line with the forearm (as far as the bar allows), bent back `tilt` degrees; or give
        `along`, where the knuckles should point. The skin rests on the bar as in hands.py."""
        thumb = thumb.normalized()
        saved = {n: self.M[n].copy() for n in self.below[f"clavicle_{side}"]}
        given = along
        along = given or (Vector(at) - self.head(f"upperarm_{side}")).normalized()
        for _ in range(1 if given else 5):
            along = (along - along.dot(thumb) * thumb).normalized()
            palm = along.cross(thumb) if side == "l" else thumb.cross(along)
            want = self.hand_rotation(side, along, palm)
            wrist = Vector(at) - want @ self.bar_in_hand[side].translation
            self.M.update({n: m.copy() for n, m in saved.items()})
            self.arm(side, wrist, pole, blade)
            if given:
                break
            fore = (self.head(f"hand_{side}") - self.head(f"lowerarm_{side}")).normalized()
            along = Quaternion(thumb, rad(SX[side] * tilt)) @ (fore - fore.dot(thumb) * thumb).normalized()
        self.hand(side, along, palm)
        return self.M[f"hand_{side}"] @ self.bar_in_hand[side]

    def carry(self, side, upper, fore, thumb, tilt=0.0, blade=(0.0, 0.0), pole=BACK, square=True):
        """Set the arm by its two directions, upper arm and forearm, and close the hand on a bar whose thumb end
        points along `thumb`, turned square to the forearm unless `square` is off. Returns the bar's world matrix."""
        self.blade(side, *blade)
        u, f = upper.normalized(), fore.normalized()
        a = self.head(f"upperarm_{side}")
        elbow = a + self.length[f"upperarm_{side}"] * u
        wrist = elbow + self.length[f"lowerarm_{side}"] * f
        line = (wrist - a).normalized()
        off = (elbow - a) - (elbow - a).dot(line) * line
        self.limb("arm", side, wrist, off if off.length > 0.004 else pole)
        thumb = (thumb - thumb.dot(f) * f if square else thumb).normalized()
        along = Quaternion(thumb, rad(SX[side] * tilt)) @ (f - f.dot(thumb) * thumb).normalized()
        self.hand(side, along, along.cross(thumb) if side == "l" else thumb.cross(along))
        return self.M[f"hand_{side}"] @ self.bar_in_hand[side]

    def hand_rotation(self, side, along, palm):
        import grip
        return grip.hand_rotation(grip.rest_frame(self.rig, side), along.normalized(), palm)

    def hand(self, side, along, palm, roll=FOREARM_ROLL):
        """Turn the hand: fingers along `along`, palm facing `palm`. The forearm takes `roll` of the twist."""
        fore, hand = f"lowerarm_{side}", f"hand_{side}"
        axis = (self.head(hand) - self.head(fore)).normalized()
        want = self.hand_rotation(side, along, palm)
        turn = (want @ self.M[hand].to_3x3().inverted()).to_quaternion()
        twist = 2 * math.atan2(Vector((turn.x, turn.y, turn.z)).dot(axis), turn.w)  # the part about the forearm
        twist = (twist + math.pi) % (2 * math.pi) - math.pi
        self.turn(fore, Quaternion(axis, roll * twist))
        self.orient(hand, want)
        return math.degrees(twist)

    def leg(self, side, ankle, pole):
        return self.limb("leg", side, ankle, pole)

    def foot(self, side, toes_out=8.0, pitch=0.0, ball=0.0, flat=True):
        """Turn the foot from its flat stance: toes out, `pitch` heel up, `ball` bends the toes back up."""
        bone = f"foot_{side}"
        s = SX[side]
        q = Quaternion((0, 0, 1), rad(s * toes_out)) @ Quaternion((1, 0, 0), rad(pitch))
        self.orient(bone, q.to_matrix() @ self.flat_foot(side))
        if ball:
            left = Quaternion((0, 0, 1), rad(s * toes_out)) @ Vector((1, 0, 0))
            self.turn(f"ball_{side}", Quaternion(left, rad(-ball)))

    def ankle_on_toes(self, side, ball, pitch, toes_out=0.0):
        """Where the ankle is with the ball of the foot at `ball` and the heel up `pitch` degrees."""
        flat = self.flat_foot(side)
        b, f = self.rest[f"ball_{side}"].translation, self.rest[f"foot_{side}"].translation
        from_ball = flat @ self.rest[f"foot_{side}"].to_3x3().inverted() @ (f - b)
        q = Quaternion((0, 0, 1), rad(SX[side] * toes_out)) @ Quaternion((1, 0, 0), rad(pitch))
        return Vector((ball[0], ball[1], ball[2] if len(ball) > 2 else BALL)) + q @ from_ball

    def on_toes(self, side, ball, pitch, toes_out=0.0, knee=FORWARD, bend=True):
        """Stand the foot on its ball at the floor point `ball` (x, y) with the heel up `pitch` degrees; the knee
        goes towards `knee`. The toes stay flat on the floor when `bend`."""
        self.leg(side, self.ankle_on_toes(side, ball, pitch, toes_out), knee)
        self.foot(side, toes_out, pitch, ball=pitch if bend else 0.0)

    def flat_foot(self, side):
        """World rotation of the foot standing flat, toes straight ahead."""
        m = self.rest[f"foot_{side}"].to_3x3()
        d = self.rest[f"ball_{side}"].translation - self.rest[f"foot_{side}"].translation
        yaw = math.atan2(d.x, -d.y)  # how far the rest toes point to +X
        return Quaternion((0, 0, 1), -yaw).to_matrix() @ m

    def mass(self, load=()):
        """The centre of mass of the body as posed, with `load` = [(kilos, point)] added to its 80 kg."""
        total, at = 0.0, Vector()
        for share, a, b, t in SEGMENTS:
            for side in ("l", "r") if a.endswith("_") else ("",):
                pa = self.head(a + side)
                pb = self.tail(a) if b is None else self.head(b + side)
                kilos = 80 * share
                total, at = total + kilos, at + kilos * pa.lerp(pb, t)
        for kilos, p in load:
            total, at = total + kilos, at + kilos * Vector(p)
        return at / total

    # writing ------------------------------------------------------------------------------------------
    def apply(self):
        """Write the pose to the rig."""
        for n in self.order:
            pb = self.rig.pose.bones[n]
            pb.rotation_mode = "QUATERNION"
            b = self.fingers.get(n) or self.basis(n)
            loc, q, _ = b.decompose()
            old = self.last.get(n)
            if old is not None and old.dot(q) < 0:
                q.negate()
            self.last[n] = q.copy()
            pb.location, pb.rotation_quaternion, pb.scale = loc, q, (1, 1, 1)

    def lift(self, sides="lr"):
        """The higher arm's angle from hanging along the ribs, in degrees."""
        r = (self.M["spine_03"].to_3x3() @ self.base["spine_03"].to_3x3().inverted()).inverted()
        out = []
        for side in sides:
            u = r @ (self.tail(f"upperarm_{side}") - self.head(f"upperarm_{side}")).normalized()
            out.append(math.degrees(math.acos(max(-1.0, min(1.0, -u.z)))))
        return max(out)

    def soften(self):
        """How much figure.soften_shoulders smooths in this pose: none with the arms down, all of it overhead."""
        t = min(1.0, max(0.0, (self.lift() - 40) / 60))
        return 0.5 * t * t * (3 - 2 * t)

    def key(self, f):
        self.apply()
        for ob in self.rig.children:
            if ob.type == "MESH" and "Shoulders" in ob.modifiers:
                ob.modifiers["Shoulders"].factor = self.soften()
                ob.modifiers["Shoulders"].keyframe_insert("factor", frame=f)
        for n in self.order:
            pb = self.rig.pose.bones[n]
            pb.keyframe_insert("location", frame=f)
            pb.keyframe_insert("rotation_quaternion", frame=f)
