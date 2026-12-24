"""What the movement modules share: tempo, stances, and turning a pose function into a keyed clip.

A movement is pose(P, s): s runs 0 (start) to 1 (the other end) and the function places the figure with the
Poser and returns {object: world matrix} for the equipment that moves. Up and down run through the same
poses, so the way back is the way out in reverse: the loop closes exactly and only half the frames are new."""
import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Quaternion, Vector

import checks
import equipment
import figure
import grip
import motion
from poser import BALL, BLADE_MAX, BLADE_SHARE, BLADE_START, BACK, DOWN, FORWARD, SX, UP, Poser, direction, rad  # noqa: F401 (for the movement modules)

FPS = 30
FRONT = Vector((-2.2, -3.6, 0.6))  # three quarters from the front, slightly above: every standing movement
LENS = 58
ANKLE = 0.0796  # the ankle joint over the sole
HIP = 1.046  # hip joints over the floor, standing with soft knees
LEFT = Vector((1, 0, 0))
FEET = ("foot_l", "foot_r", "ball_l", "ball_r")


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(1.0, max(0.0, t)))


def mix(a, b, s):
    return a + (b - a) * s


def reps(move=1.2, top=0.3, rest=0.3, low=0.3, power=1.0):
    """(s, effort) per frame of one repetition: rest, out, hold, back. Effort follows the lift. A hold of a second or
    more takes a small breath, or it would look like a film that has stopped."""
    n = round(move * FPS)
    way = [ease(i / n) for i in range(n + 1)]
    work = [low + (1 - low) * min(1.0, ease(1.4 * s ** power)) for s in way]
    out = list(zip(way, work))
    held = round(top * FPS)
    still = [(1 - (0.02 * math.sin(math.pi * i / held) ** 2 if top >= 1 else 0), 1.0) for i in range(1, held + 1)]
    return [out[0]] * round(rest * FPS) + out[1:] + still + out[-2:0:-1]


def hold(seconds=2.4, low=0.75):
    """A static hold that breathes: s swings gently 0..1..0."""
    n = round(seconds * FPS / 2)
    way = [ease(i / n) for i in range(n + 1)]
    return [(s, low + (1 - low) * s) for s in way + way[-2:0:-1]]


def cycle(seconds=1.6, work=0.9):
    """A movement that goes round (walking, alternating): s runs 0..1 and never reaches 1."""
    n = round(seconds * FPS)
    return [(i / n, work) for i in range(n)]


def stand(P, width=0.135, toes=12.0, at=(0.0, 0.0), drop=0.0, pitch=0.0, back=0.0):
    """Feet planted `width` either side, hips over them; `drop` lowers the hips, `back` moves them behind the feet."""
    P.hips((at[0], at[1] + back, HIP - drop), pitch=pitch)
    feet(P, width, toes, at)


def feet(P, width=0.135, toes=12.0, at=(0.0, 0.0), knees=None):
    for side in "lr":
        s = SX[side]
        aim = Vector((s * math.sin(rad(toes)), -math.cos(rad(toes)), 0)) if knees is None else Vector((s * knees[0], knees[1], 0))
        P.leg(side, Vector((at[0] + s * width, at[1] + 0.0, ANKLE)), aim)
        P.foot(side, toes)


def swing(out, plane, side):
    """Unit vector for an arm raised `out` degrees from hanging in a plane turned `plane` degrees to the front."""
    o, p = rad(out), rad(plane)
    return Vector((SX[side] * math.sin(o) * math.cos(p), -math.sin(o) * math.sin(p), -math.cos(o)))


def leg_height(P, *aside, knee=9.7):
    """The hips' height over the ankles, offset `aside`, with the knees bent `knee` degrees: all but straight."""
    l1, l2 = P.length["thigh_l"], P.length["calf_l"]
    full = l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(rad(knee))
    return math.sqrt(max(0.01, full - sum(d * d for d in aside)))


def soft_min(a, b, k=0.012):
    """The smaller of two heights, rounded where they cross: a knee does not start to bend from one frame to the next."""
    return min(a, b) - k * math.log1p(math.exp(-abs(a - b) / k))


def highest(P, back, width, knee=9.7):
    """The hips' greatest height, `back` behind the ankles with the feet `width` from the middle."""
    return ANKLE + leg_height(P, back, width - 0.105, knee=knee)


def lower(P, z, back, pitch, width, toes, gaze=None, spine=0.0):
    """Hips at height z and `back` behind the ankles, the trunk leaning `pitch`, both feet flat."""
    P.hips((0, back, soft_min(z, highest(P, back, width))), pitch=pitch)
    if spine:
        P.spine(spine)
    P.gaze(0.5 * pitch if gaze is None else gaze)
    feet(P, width, toes)


def knee_bend(P, back, pitch, knee, width, toes, gaze=None):
    """As lower(), but the knees' bend is given (degrees) and the height follows from it."""
    lower(P, highest(P, back, width, knee), back, pitch, width, toes, gaze)


def hang(P, side, fore=None, thumb=None, out=5.0, blade=(0.0, 0.0)):
    """An arm hanging straight down from wherever the shoulder is, holding something; returns the bar's matrix."""
    d = direction(out, 0, side)
    return P.carry(side, d, direction(out - 2, 3, side) if fore is None else fore, FORWARD if thumb is None else thumb, blade=blade)


def follow_blade(lift):
    """How far the shoulder blade tips up when the arm is `lift` degrees from hanging."""
    return min(BLADE_MAX, max(0.0, lift - BLADE_START) * BLADE_SHARE)


MIDFOOT = -0.055  # the middle of a foot, forward of its ankle


def balanced(P, place, aim=None, tries=6):
    """Run place(back), which poses the figure with its hips `back` metres behind the ankles, until the mass is
    over the feet. `place` returns (equipment, load) with load as in Poser.mass; `aim` is the y to stand over."""
    aim = MIDFOOT if aim is None else aim
    back = 0.0
    for _ in range(tries):
        P.reset()
        placed, load = place(back)
        back += (aim - P.mass(load).y) / 0.85
    P.reset()
    placed, _ = place(back)
    return placed


class Skin:
    """Measures the posed skin while a movement is being set up: how low a hand or a back reaches."""

    def __init__(self, ctx, P):
        import contact
        self.P, self.contact, self.body = P, contact, ctx.body
        self.shorts = bpy.data.objects["AequivAthlete.shorts"]
        figure.show_skin(True)
        self.names = checks.bone_names(ctx.body)

    def points(self, *bones):
        """World points of the skin that moves with these bones, by kind ("hand") or with the side ("hand_l"); the
        shorts count as pelvis."""
        self.P.apply()
        checks.update()
        pts = [p for p, k in zip(self.contact.skin(self.body)[0], self.names)
               if not bones or checks.kind(k) in bones or checks.kind(k) + k[-2:] in bones]
        if not bones or "pelvis" in bones:
            pts += self.contact.skin(self.shorts)[0]
        return pts

    def low(self, *bones):
        return min(p.z for p in self.points(*bones))

    def under(self, bone, *kinds):
        """How far the lowest skin of these kinds, on the bone's own side, lies under the head of `bone`."""
        return self.P.head(bone).z - self.low(*(k + bone[-2:] for k in kinds))


HAND = ("hand", "thumb", "index", "middle", "ring", "pinky")


def palm(P, side, wrist, pole, out=0.0, blade=None, down=DOWN, forward=FORWARD):
    """Reach the wrist to a point and lay the hand flat, fingers forward and turned `out` degrees inward, outward when negative."""
    P.arm(side, wrist, pole, blade)
    s = SX[side]
    P.hand(side, Quaternion(down, rad(s * out)) @ forward, down)


def gliding(P, pose):
    """`pose(P, s, blade)` with the shoulder blades going evenly from where they are at the start to where they are at
    the end. Led by the arm they snap to a stop just before it is straight, when the upper arm turns fastest. `s` below 0
    is the same movement to the other side."""
    ends = []
    for s in (0.0, 1.0):
        P.reset()
        pose(P, s, None)
        ends.append(P.bladed)
    return lambda P, s: pose(P, s, tuple(mix(a, b, abs(s)) for a, b in zip(*ends)))


def on_body(P, bone, point):
    """Where a point of the approved stance goes when `bone` carries it along."""
    return P.M[bone] @ P.base[bone].inverted() @ Vector(point)


class Shape:
    """How thick the figure is, measured once on the approved stance, for laying bars against it."""

    def __init__(self, ctx, P):
        import numpy as np
        import contact
        for ob in (ctx.body, bpy.data.objects["AequivAthlete.shorts"]):
            for m in ob.modifiers:
                m.show_viewport = m.show_viewport or m.type in ("ARMATURE",)
        self.pts = np.array(contact.skin(ctx.body)[0] + contact.skin(bpy.data.objects["AequivAthlete.shorts"])[0])
        self.leg = {}
        for part, end in (("thigh_l", "calf_l"), ("calf_l", "foot_l")):
            a, b = np.array(P.base[part].translation), np.array(P.base[end].translation)
            u = (b - a) / np.linalg.norm(b - a)
            front = np.array((0, -1, 0)) + u[1] * u
            front /= np.linalg.norm(front)
            r = self.pts - a
            t = r @ u / np.linalg.norm(b - a)
            near = (np.abs(self.pts[:, 0] - (a[0] + t * (b - a)[0])) < 0.11) & (self.pts[:, 0] > 0.02)
            self.leg[part] = [max((r[near & (np.abs(t - k / 20) < 0.03)] @ front).tolist() or [0.0]) for k in range(21)]

    def back(self, z, half=0.25):
        """The furthest back the skin reaches at height z in the approved stance."""
        p = self.pts
        return p[(abs(p[:, 2] - z) < 0.016) & (abs(p[:, 0]) < half)][:, 1].max()

    def front(self, z, half=0.25):
        p = self.pts
        return p[(abs(p[:, 2] - z) < 0.016) & (abs(p[:, 0]) < half)][:, 1].min()

    def leg_front(self, P, z, reach=0.02):
        """The y of the front of the legs as posed, over the heights z - reach to z + reach."""
        out = 1.0
        for part, end in (("thigh_l", "calf_l"), ("calf_l", "foot_l")):
            a, b = P.head(part), P.head(end)
            axis = b - a
            front = (FORWARD - FORWARD.dot(axis) / axis.length_squared * axis).normalized()
            line = [a + k / 20 * axis + r * front for k, r in enumerate(self.leg[part])]
            for p, q in zip(line, line[1:]):  # cut each piece to the heights asked for: no jump as a point enters or leaves
                p, q = (p, q) if p.z < q.z else (q, p)
                lo, hi = max(p.z, z - reach - 0.014), min(q.z, z + reach + 0.014)
                if lo <= hi and q.z > p.z:
                    out = min(out, *(p.lerp(q, (h - p.z) / (q.z - p.z)).y for h in (lo, hi)))
        return out


def mixv(a, b, s):
    return Vector(a).lerp(Vector(b), s)


def on_bar(P, at, half, pole, thumbs_in=True, tilt=0.0, blade=None, axis=LEFT, along=None):
    """Both hands on a bar whose middle is `at`, `half` either side; `pole` is where the left elbow points
    (mirrored for the right). Returns the bar's matrix."""
    for side in "lr":
        s = SX[side]
        thumb = (-s if thumbs_in else s) * axis
        P.hold(side, Vector(at) + s * half * axis, thumb, Vector((s * pole[0], pole[1], pole[2])), tilt, blade,
               along=None if along is None else Vector((s * along[0], along[1], along[2])))
    return bar_matrix(at, axis)


SHELF = (0, -0.099, 1.581)  # a barbell on the front of the shoulders, in the approved stance
RACK = {"half": 0.33, "knuckles": 272.0, "pole": (0.12, -1, -1.2), "blade": (10, 18)}  # and the arms that hold it there: see front_rack()


def front_rack(P):
    """The bar on the front of the shoulders, the elbows ahead and the hands bent back under it (after hands.hook()).
    The arms go with the trunk. Returns the bar's matrix."""
    r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
    a, at = rad(RACK["knuckles"]), on_body(P, "spine_03", SHELF)
    for side in "lr":
        x, (out, ahead, up) = SX[side], RACK["pole"]
        P.hold(side, at + x * RACK["half"] * LEFT, -x * LEFT, r @ Vector((x * out, ahead, up)), blade=RACK["blade"], along=r @ Vector((0, -math.sin(a), -math.cos(a))))
    return bar_matrix(at)


def bar_held(root, half):
    """The two hands' contacts on a two-handed bar."""
    return [Held("l", equipment.parts(root)[0], root, half), Held("r", equipment.parts(root)[0], root, -half)]


def each_held(bells):
    return [Held(s, equipment.parts(b)[0], b) for s, b in bells.items()]


def bar_matrix(at, axis=LEFT, roll=0.0):
    """World matrix of a bar whose own X axis lies along `axis` at `at`."""
    return Matrix.Translation(at) @ (Vector((1, 0, 0)).rotation_difference(axis).to_matrix()
                                     @ Matrix.Rotation(rad(roll), 3, "X")).to_4x4()


def stretch(a, b):
    """World matrix that lays a unit cylinder (along its own Z, 1 m, centred) from a to b: cables and bands."""
    d = b - a
    return (Matrix.Translation((a + b) / 2) @ UP.rotation_difference(d).to_matrix().to_4x4()
            @ Matrix.Diagonal((1, 1, d.length, 1)))


@dataclass
class Held:
    """A cylinder a hand closes round: the skin gives way on it and its contact is checked."""
    side: str
    bar: object  # the cylinder mesh
    root: object  # the equipment whose X axis is the bar's
    offset: float = 0.0  # where along that axis the hand sits


ON_BACK = {"Shaft": 0.013}  # a bar on the back lies in the rear shoulders


JERK = 6.0  # degrees a joint's speed may change from one frame to the next


def steady(turns, jerk=JERK):
    """Stop at a joint that flips or snaps. `turns` is {bone: rotation} per frame of a clip that loops."""
    for bone in turns[0]:
        q = [t[bone] for t in (*turns, *turns[:2])]
        step = [math.degrees(a.rotation_difference(b).angle) for a, b in zip(q, q[1:])]
        step = [min(d, 360 - d) for d in step]
        for f, (a, b) in enumerate(zip(step, step[1:]), start=2):
            if abs(b - a) > jerk:
                raise ValueError(f"jerk: {bone} turns {a:.1f} and then {b:.1f} degrees at frame {f}")


def make(ctx, pose, curve, muscles, secondary=(), held=(), static=(), camera=FRONT, lens=LENS, planted=FEET,
         allow=(), contacts=(), slack=0.004, on=0.0, soft=None, load=None, P=None, jerk=JERK, flies=False):
    """Key `pose` through `curve` and hand the renderer a Clip. `jerk` is what steady() lets pass, `flies` says that the figure leaves the floor."""
    rig, body = ctx.rig, ctx.body
    figure.show_skin(False)
    P = P or Poser(rig)
    sc = bpy.context.scene
    done, over, turns = {}, [], []
    for f, (s, work) in enumerate(curve, start=1):
        P.reset()
        placed = pose(P, s) or {}
        P.key(f)
        turns.append({n: P.M[n].to_quaternion() for n in P.order if not n.startswith(grip.FINGERS + ("thumb",))})
        over.append(P.mass(load(placed) if load else ()))
        for ob, m in placed.items():
            ob.rotation_mode = "QUATERNION"
            loc, q, scale = m.decompose()
            if ob in done and done[ob].dot(q) < 0:
                q.negate()
            done[ob] = q.copy()
            ob.location, ob.rotation_quaternion, ob.scale = loc, q, scale
            for path in ("location", "rotation_quaternion", "scale"):
                ob.keyframe_insert(path, frame=f)
        for node in ctx.effort:
            node.outputs[0].default_value = work
            node.outputs[0].keyframe_insert("default_value", frame=f)
    steady(turns, jerk)
    sc.frame_set(1)
    figure.show_skin(True)
    for h in held:
        grip.press(body, h.side, h.bar)
    show = [p for ob in [*done, *static] for p in equipment.parts(ob)]
    return motion.Clip(
        frames=len(curve), camera=(Vector(camera), lens), muscles=list(muscles), secondary=list(secondary),
        curve=list(curve), flies=flies, show=show, allow_touch=list(allow), soft=dict(soft or {}),
        balance=tuple(round(f(v[i] for v in over), 2) for i in (0, 1) for f in (min, max)),
        contacts=[checks.Contact(f"{h.root.name}_{h.side}", "cylinder", h.root, equipment.BAR_RADIUS, 0.045,
                                 axis=(1, 0, 0), offset=h.offset) for h in held] + list(contacts),
        anchors=[checks.Anchor(b, slack, on.get(b, 0.0) if isinstance(on, dict) else on) for b in planted])
