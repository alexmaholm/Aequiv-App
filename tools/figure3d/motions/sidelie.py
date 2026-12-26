"""Lying on the right side: the upper leg works, the head rests on the lower arm."""
import math

import checks
import hands
import kit
from kit import Quaternion, SX, Vector, mix, rad

CAMERA = Vector((-1.3, -3.2, 2.3))  # the figure faces the camera, head to the left
NOD = 20  # degrees the neck gives way to rest the head in the hand
PRESSED = 0.004  # how far the thighs give way where one leg lies on the other


class OnSide:
    """The approved stance tipped on to its right side: head towards -X, the front towards the camera. The hip, the ribs, the
    lower leg, the lower elbow and the upper hand rest on the floor, the head in the lower hand."""

    def __init__(self, ctx):
        self.P = P = kit.Poser(ctx.rig)
        hands.use(P, "flat")
        thumb = {n: m for n, m in P.fingers.items() if n.startswith("thumb") and n.endswith("_r")}
        hands.blend(P, "loose", "flat", 0.85, sides="r")
        P.fingers.update(thumb)
        self.skin = kit.Skin(ctx, P)
        self.z, self.rise = 0.20, 21.0  # the hips' height, the climb from the hip to the broader ribs in degrees
        self.knee, self.ankle = 0.06, 0.045  # the joints of the lower leg over the floor
        self.knees, self.feet = 0.11, 0.08  # from the lower leg's joints up to the upper leg's when they rest on each other
        self.elbow, self.palm, self.wrist, self.cheek = 0.045, 0.035, 0.03, Vector((0, 0.1, 0))

    def trunk(self):
        P = self.P
        P.reset()
        P.turn("pelvis", Quaternion((0, 1, 0), rad(-90 + 0.3 * self.rise)), P.hip_middle())
        P.shift("pelvis", Vector((0, 0, self.z)) - P.hip_middle())
        P.spine(0, side=-0.7 * self.rise, neck=0)
        for bone in ("neck_01", "head"):
            P.turn(bone, Quaternion((0, 1, 0), rad(-NOD / 2)))

    def leg(self, side, hip_flex, knee, open_):
        """In the air: `hip_flex` brings the thigh forward (to -Y), `knee` bends, `open_` lifts the leg towards the ceiling."""
        P = self.P
        f, o, g = rad(hip_flex), rad(open_), rad(hip_flex - knee)
        at = P.head(f"thigh_{side}") + P.length[f"thigh_{side}"] * Vector((math.cos(f) * math.cos(o), -math.sin(f) * math.cos(o), math.sin(o)))
        self._shin(side, at, at + P.length[f"calf_{side}"] * Vector((math.cos(g), -math.sin(g), math.sin(o))).normalized())

    def lay(self, side, hip_flex, knee):
        """Along the floor, the upper leg on top of the lower one: the same angles, with the knee and the ankle where they rest."""
        P = self.P
        at, up = P.head(f"thigh_{side}"), side == "l"
        for bone, turn, z in (("thigh", hip_flex, self.knee + up * self.knees), ("calf", hip_flex - knee, self.ankle + up * self.feet)):
            long, fall = P.length[f"{bone}_{side}"], z - at.z
            flat = math.sqrt(long * long - fall * fall)
            last, at = at, at + Vector((math.cos(rad(turn)) * flat, -math.sin(rad(turn)) * flat, fall))
        self._shin(side, last, at)

    def _shin(self, side, knee, ankle):
        P = self.P
        hip = P.head(f"thigh_{side}")
        off = (knee - hip) - (knee - hip).project(ankle - hip)
        P.leg(side, ankle, off if off.length > 0.004 else Vector((0, -1, 0)))
        # the foot square to the shin
        P.orient(f"foot_{side}", P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted() @ P.flat_foot(side))

    def arms(self):
        """The lower hand under the cheek, its elbow on the floor in front; the upper hand on the floor before the chest."""
        P = self.P
        P.blade("r", 20, 12)
        flat = lambda v: Vector((v.x, v.y, 0))
        a, back, palm = P.head("upperarm_r"), Vector((-0.45, 0.82, 0.30)).normalized(), Vector((0.14, -0.26, 0.95)).normalized()
        wrist = P.M["head"] @ self.cheek - 0.085 * back - self.palm * palm
        near, far = (math.sqrt(max(0.001, P.length[bone] ** 2 - (z - self.elbow) ** 2)) for bone, z in (("upperarm_r", a.z), ("lowerarm_r", wrist.z)))
        way = flat(wrist - a)
        on = (near ** 2 - far ** 2 + way.length ** 2) / (2 * way.length)
        way.normalize()
        elbow = flat(a) + on * way + math.sqrt(max(0.0, near ** 2 - on ** 2)) * Vector((-way.y, way.x, 0)) + Vector((0, 0, self.elbow))
        P.limb("arm", "r", wrist, elbow - a)
        P.hand("r", back, palm)
        l = P.head("upperarm_l")
        kit.palm(P, "l", Vector((l.x - 0.02, l.y - 0.225, self.wrist)), Vector((0, -1, 0.3)), 0, blade=(0, 34), forward=Vector((-0.35, -1, 0)).normalized())


def settle(lying, pose):
    """Lower each part until its own skin meets what it rests on."""
    skin, P = lying.skin, lying.P
    for _ in range(7):
        pose(P, 0)
        P.apply()
        checks.update()
        pts = [(p, checks.kind(k), k[-1]) for p, k in zip(skin.contact.skin(skin.body)[0], skin.names)] + [(p, "pelvis", "") for p in skin.contact.skin(skin.shorts)[0]]

        def low(kinds, side="", near=None, reach=0.13):
            return min(p.z for p, k, s in pts if k in kinds and side in s and (near is None or (p - near).length < reach)) - 0.001

        hip, knee = P.head("thigh_r"), P.head("calf_r")
        lying.z -= low(("pelvis", "thigh"), near=hip, reach=0.4) - 0.002
        shoulder, elbow = P.head("upperarm_r"), P.head("lowerarm_r")
        lying.rise -= math.degrees(min(low(("spine",)), low(("upperarm", "clavicle"), "r", shoulder, 0.12)) / 0.5)
        lying.knee -= low(("thigh", "calf"), "r", knee)
        lying.ankle -= low(("foot", "ball"), "r")
        lying.elbow -= low(("upperarm", "lowerarm"), "r", elbow, 0.08)
        lying.wrist -= low(kit.HAND, "l")
        lying.palm -= gap(pts, ("head",), "", kit.HAND, "r") - 0.001
        skull = [p for p, k, _ in pts if k == "head" and p.x < P.head("head").x - 0.04]
        middle = [(min(p[i] for p in skull) + max(p[i] for p in skull)) / 2 for i in (0, 1)]
        lying.cheek = P.M["head"].inverted() @ Vector((*middle, min(p.z for p in skull)))
        if P.head("foot_l").x > P.head("foot_r").x + 0.05:
            continue  # the upper leg is held in the air
        lying.feet -= gap(pts, ("foot", "ball"), "l", ("foot", "ball"), "r") - 0.001
        lying.knees -= gap([q for q in pts if q[0].x > hip.x + 0.25], ("thigh", "calf"), "l", ("thigh", "calf"), "r") + PRESSED


def gap(pts, over, over_side, under, under_side, cell=0.012):
    """How far one part of the skin lies over another, measured straight down; negative where they are in each other."""
    low, high = {}, {}
    for p, kind, side in pts:
        at = (round(p.x / cell), round(p.y / cell))
        if kind in over and over_side in side:
            low[at] = min(low.get(at, 9), p.z)
        if kind in under and side == under_side:
            high[at] = max(high.get(at, -9), p.z)
    return min((low[at] - high[at] for at in low.keys() & high.keys()), default=0.0)


def build(entry, ctx):
    key = entry["key"]
    lying = OnSide(ctx)
    if key == "sidelie.base.none":
        def pose(P, s):
            lying.trunk()
            lying.lay("r", 24, 42)
            lying.leg("l", -2, 3, mix(-6, 36, s))
            lying.arms()
            return {}
    elif key == "sidelie.clamshell.none":
        def pose(P, s):
            lying.trunk()
            lying.lay("r", 48, 88)
            lying.lay("l", 48, 88)
            hip, ankle = P.head("thigh_l"), P.head("foot_l")
            along = (ankle - hip).normalized()
            pole = Quaternion(along, rad(-mix(0, 46, s))) @ (P.head("calf_l") - hip)
            foot = P.M["foot_l"].to_3x3()
            P.leg("l", ankle, pole - pole.project(along))
            P.orient("foot_l", foot)
            lying.arms()
            return {}
    else:
        raise NotImplementedError(f"{key}: not made yet")
    settle(lying, pose)
    return kit.make(ctx, pose, kit.reps(0.95, 0.35), ["glutes", "glute_side"], ["obliques"], P=lying.P, camera=CAMERA, planted=("hand_l",), slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), *([("leg", "leg")] if "clamshell" in key else [])])
