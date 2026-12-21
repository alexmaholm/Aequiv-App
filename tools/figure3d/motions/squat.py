"""Squat: the hips drop until the thigh is just below parallel, moved back every frame so the load
(the bar, or the shoulders without one) stays over mid-foot. Feet are planted with IK and the toes
turned out a little; the knees track over the toes.

Variants made here: base.barbell (high-bar back squat) and base.none (bodyweight, arms reaching
forward). The others need equipment from equipment.py that is built later."""
import math

import bpy
from mathutils import Matrix, Vector

import checks
import contact
import equipment
import grip
import motion
from rig import calibrate_pole, empty, ik, rotate_about_head, shrug, update, world

USES = ["grip", "shoulders", "barbell", "feet"]
FPS = 30
PHASES = (0.45, 1.45, 0.25, 1.15, 0.35)  # seconds: stand, descend, pause, rise, stand
SPINE = (math.radians(3), math.radians(2), 0.0)  # extra flexion per spine bone at the bottom
HEAD = math.radians(-32)  # the head comes back to a level gaze, neck visible
THIGH_AT_BOTTOM = math.radians(4)  # hip a little below the knee
SOFT_KNEES = 0.012  # standing hips this much lower, so the wider stance never pulls the feet off their marks
ELBOW_STAND = Vector((0.65, 0.3, -1.0))  # where the elbows point standing (x outwards, y back): down, a little out and
# back, as the overlay on the reference shows (pointing them forward bent the forearms back to the bar)
FAR_ELBOW = -0.2  # the far elbow stands 0.2 less out than the near one: the camera is on the near side
ELBOW_BOTTOM = Vector((0.5, 1.0, -0.4))  # and at the bottom: back, clear of the thighs
BAR_DROP = -0.03  # where the bar starts, against the base of the neck, before it settles on the skin: low on the
# traps at shoulder height as in the reference, where it was a hand's breadth too high, up at the jaw
SEAT = -0.0011  # the bar rests this far into the traps: the skin drifts away a little as the back leans
GRIP_HALF = 0.34  # a natural high-bar grip, outside the shoulders
CAMERA = (Vector((-2.2, -3.6, 0.6)), 58)  # three-quarters from the front, as in the owner's reference
LEAN = {"barbell": math.radians(30), "none": math.radians(24)}  # reference: about 35 deg all in, hips not folded onto the belly
MADE = {"squat.base.barbell", "squat.base.none"}
TORSO = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, t)))


def depth_curve():
    """(depth 0..1, effort 0..1) per frame of one loop."""
    n = [round(p * FPS) for p in PHASES]
    out = [(0.0, 0.25)] * n[0]
    out += [(ease(i / n[1]), 0.25 + 0.55 * ease(i / n[1])) for i in range(n[1])]
    out += [(1.0, 0.85)] * n[2]
    for i in range(n[3]):
        s = 1 - ease(i / n[3])
        out.append((s, 0.6 + 0.4 * s if s > 0.3 else 0.25 + 1.2 * s))
    return out + [(0.0, 0.25)] * n[4]


class Torso:
    def __init__(self, rig, lean):
        self.rig, self.lean = rig, lean
        for pb in rig.pose.bones:
            pb.rotation_mode = "XYZ"
        update()
        self.pelvis = rig.pose.bones["pelvis"]
        self.rest = self.pelvis.matrix.copy()

    def pose(self, s, drop, back):
        for name in TORSO:
            pb = self.rig.pose.bones[name]
            pb.location = (0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
        update()
        m = self.rest.copy()
        m.translation += Vector((0, back, -drop))
        self.pelvis.matrix = m
        update()
        rotate_about_head(self.pelvis, self.lean * s)
        for name, a in zip(("spine_01", "spine_02", "spine_03"), SPINE):
            rotate_about_head(self.rig.pose.bones[name], a * s)
        rotate_about_head(self.rig.pose.bones["head"], HEAD * s)

    def balanced(self, s, drop, load, mid_y):
        """Hips back by however much keeps `load` over mid-foot."""
        back = 0.0
        for _ in range(3):
            self.pose(s, drop, back)
            back -= load.matrix_world.translation.y - mid_y
        self.pose(s, drop, back)

    def thigh_angle(self):
        d = world(self.rig, "calf_l") - world(self.rig, "thigh_l")
        return math.atan2(d.z, math.hypot(d.x, d.y))

    def key(self, frame):
        for name in TORSO:
            pb = self.rig.pose.bones[name]
            pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_euler", frame=frame)


def plant_feet(rig, torso):
    """Feet about as at rest (hip width, as the reference), toes out 16°, soles flat; knees calibrated over the toes."""
    targets = {}
    for side, sx in (("l", 1), ("r", -1)):  # every target from the rest pose, before anything moves
        ankle = empty(f"Ankle_{side}", world(rig, f"foot_{side}") + Vector((-sx * 0.04, 0, 0)))  # in from rest: the reference stands narrower
        knee = empty(f"KneePole_{side}", world(rig, f"calf_{side}") + Vector((sx * 0.25, -0.8, 0)))
        at = world(rig, f"foot_{side}")
        keep = empty(f"FootRest_{side}", at)
        toe_out = Matrix.Translation(at) @ Matrix.Rotation(math.radians(sx * 16), 4, "Z") @ Matrix.Translation(-at)
        keep.matrix_world = toe_out @ rig.matrix_world @ rig.pose.bones[f"foot_{side}"].matrix
        targets[side] = (ankle, knee, keep)
    for side, sx in (("l", 1), ("r", -1)):
        ankle, knee, keep = targets[side]
        c = ik(rig, f"calf_{side}", ankle, knee)
        rig.pose.bones[f"foot_{side}"].constraints.new("COPY_ROTATION").target = keep
        torso.pose(0.6, 0.25, 0.0)
        calibrate_pole(rig, c, f"calf_{side}", Vector((sx * 0.65, -1, 0)))
    torso.pose(0, 0, 0)


def bar_on_back(rig, body):
    for side in ("l", "r"):
        shrug(rig, side, 6, -3)  # a little back, never up: lifting the shoulders hides the neck
    bar = equipment.barbell()
    bar.matrix_world = Matrix.Translation(world(rig, "neck_01") + Vector((0, 0.075, BAR_DROP)))
    contact.seat_on_skin(bar, body, equipment.BAR_RADIUS, Vector((0, 1, 0.35)), axis=Vector((1, 0, 0)), clearance=SEAT)
    mw = bar.matrix_world.copy()
    bar.parent, bar.parent_type, bar.parent_bone = rig, "BONE", "spine_03"
    bar.matrix_world = mw
    update()
    o, axis = bar.matrix_world.translation, bar.matrix_world.to_3x3() @ Vector((1, 0, 0))
    for side, sx in (("l", 1), ("r", -1)):
        grip.hold(rig, side, o, axis, equipment.BAR_RADIUS, palm_w=Vector((0, -1, 0)),
                  along_w=Vector((0, 0, 1)), at=o + sx * GRIP_HALF * axis,
                  elbow_want=elbow_dir(sx, 0.0), parent=bar)
    for side, sx in (("l", 1), ("r", -1)):  # aim_elbows keys the poles frame by frame from here on,
        pole = bpy.data.objects[f"ElbowPole_{side}"]  # so calibrate them the way it places them
        pole.parent = None
        pole.location = world(rig, f"upperarm_{side}") + 0.6 * elbow_dir(sx, 0.0)
        calibrate_pole(rig, rig.pose.bones[f"lowerarm_{side}"].constraints["IK"], f"lowerarm_{side}",
                       elbow_dir(sx, 0.0))
    update()
    for _ in range(2):  # the grip lifts the traps under the bar: seat it again; the hands ride along
        contact.seat_on_skin(bar, body, equipment.BAR_RADIUS, Vector((0, 1, 0.35)), axis=Vector((1, 0, 0)), clearance=SEAT)
    return bar


def elbow_dir(sx, depth):
    """Where the elbow points at squat depth 0..1, for the side whose outward x sign is sx."""
    d = ELBOW_STAND.lerp(ELBOW_BOTTOM, depth)
    out = FAR_ELBOW * (1 - depth) if sx > 0 else 0.0  # the far arm hides behind the ribs from this camera, so it points less out, as in the reference
    return Vector((sx * d.x + out, d.y, d.z)).normalized()


def aim_elbows(rig, depth, frame):
    """Key the elbow poles for squat depth 0..1: down and out standing, back at the bottom."""
    update()
    for side, sx in (("l", 1), ("r", -1)):
        pole = bpy.data.objects[f"ElbowPole_{side}"]
        pole.location = world(rig, f"upperarm_{side}") + 0.6 * elbow_dir(sx, depth)
        pole.keyframe_insert("location", frame=frame)


class ArmsForward:
    """Bodyweight squat: arms reach forward to shoulder height, palms down, as a counterweight."""

    def __init__(self, rig):
        self.rig, self.hands = rig, {}
        for side, sx in (("l", 1), ("r", -1)):
            shrug(rig, side, -10, 4)  # shoulder blades slide forward with the reach
            hand = empty(f"Hand_{side}", world(rig, f"hand_{side}"))
            pole = empty(f"ElbowPole_{side}", world(rig, f"lowerarm_{side}") + Vector((sx * 0.5, 0.1, -0.6)))
            self.hands[side] = (hand, pole, grip.rest_frame(rig, side))
            self.place()
            c = ik(rig, f"lowerarm_{side}", hand, pole)
            calibrate_pole(rig, c, f"lowerarm_{side}", Vector((sx * 0.6, 0, -1)))
            rig.pose.bones[f"hand_{side}"].constraints.new("COPY_ROTATION").target = hand
            grip.open_hand(rig, side, Vector((0, 0, -1)))  # the palms face down

    def place(self, raise_=1.0):
        update()
        for side, (hand, pole, rest) in self.hands.items():
            sx = 1 if side == "l" else -1
            sh = world(self.rig, f"upperarm_{side}")
            reach = Vector((sx * 0.01, -0.5, -0.06 - 0.25 * (1 - raise_)))
            along = (reach + Vector((0, 0, 0.12))).normalized()  # wrist straight, hand in line with the forearm
            rot = grip.hand_rotation(rest, along, Vector((0, 0, -1))).to_4x4()
            hand.matrix_world = Matrix.Translation(sh + reach) @ rot
            pole.matrix_world = Matrix.Translation(sh + Vector((sx * 0.3, -0.1, -0.5)))
        update()

    def key(self, frame):
        for hand, pole, _ in self.hands.values():
            hand.keyframe_insert("location", frame=frame)
            hand.keyframe_insert("rotation_euler", frame=frame)
            pole.keyframe_insert("location", frame=frame)


def build(entry, ctx):
    if entry["key"] not in MADE:
        raise NotImplementedError(f"{entry['key']}: needs equipment that is not built yet")
    rig, body = ctx.rig, ctx.body
    curve = depth_curve()
    gear = entry["gear"]
    torso = Torso(rig, LEAN[gear])
    ball = (world(rig, "ball_l") + world(rig, "ball_r")) / 2
    heel = (world(rig, "foot_l") + world(rig, "foot_r")) / 2
    mid_y = (ball.y + heel.y) / 2 + 0.02
    plant_feet(rig, torso)

    arms, contacts, show = None, [], []
    if gear == "barbell":
        load = bar_on_back(rig, body)
        contacts = [checks.Contact("bar", "cylinder", load, equipment.BAR_RADIUS, 0.22, axis=(1, 0, 0))]
        show = equipment.parts(load)
    else:
        load = empty("Load", world(rig, "neck_01"))
        mw = load.matrix_world.copy()
        load.parent, load.parent_type, load.parent_bone = rig, "BONE", "spine_03"
        load.matrix_world = mw
        arms = ArmsForward(rig)

    lo, hi = 0.15, 0.6
    for _ in range(14):
        drop = (lo + hi) / 2
        torso.balanced(1.0, drop, load, mid_y)
        lo, hi = (drop, hi) if torso.thigh_angle() < THIGH_AT_BOTTOM else (lo, drop)
    bottom = (lo + hi) / 2

    for f, (s, work) in enumerate(curve, start=1):
        torso.balanced(s, SOFT_KNEES + (bottom - SOFT_KNEES) * s, load, mid_y)
        torso.key(f)
        if gear == "barbell":
            aim_elbows(rig, s, f)
        if arms:
            arms.place(raise_=min(1.0, 0.35 + s))
            arms.key(f)
        ctx.effort.outputs[0].default_value = work
        ctx.effort.outputs[0].keyframe_insert("default_value", frame=f)

    return motion.Clip(frames=len(curve), camera=CAMERA, contacts=contacts,
                       anchors=[checks.Anchor(b) for b in ("foot_l", "foot_r", "ball_l", "ball_r")],
                       muscles=["quads", "glutes"], uses=USES, show=show,
                       allow_touch=[("leg", "torso")] + ([("arm", "torso")] if gear == "barbell" else []))
    # thigh presses on the belly at the bottom; with a bar the upper arms rest against the back's sides
