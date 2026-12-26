"""Lying on the back: the pose all floor and bench movements start from, laid down until skin meets floor."""
import math

import hands
import kit
from kit import SX, Matrix, Vector, rad

CAMERA = Vector((-3.1, -2.3, 1.35))


class Supine:
    """On the back, head towards +Y, on the floor or a bench whose back rises `angle` degrees from (y, top) = the hinge.
    Seat and shoulder blades both rest on it, `press` metres into a pad."""

    def __init__(self, ctx, top=0.0, press=0.0, finger="flat", y=0.0, angle=0.0):
        self.P = P = kit.Poser(ctx.rig)
        self.skin = skin = kit.Skin(ctx, P)
        self.top, self.angle = top, angle
        a = rad(angle)
        self.long, self.up = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
        hinge = Vector((0, y, top))
        self.hip, self.tilt = hinge + 0.10 * self.up + (0.10 if angle else 0.0) * self.long, 0.0
        hands.use(P, "flat")
        kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
        self.wrist = skin.under("hand_l", *kit.HAND) - 0.001
        for _ in range(5):  # turn and move the trunk until seat and shoulder blades both touch
            self.trunk()
            for side in "lr":  # arms away: only the back is measured
                P.limb("arm", side, P.head(f"upperarm_{side}") + Vector((SX[side] * 0.2, 0, 0)) + 0.3 * self.long + 0.35 * self.up,
                       Vector((SX[side], 0, 0)))
            if angle:  # a real seat: the thighs lie forward on it
                for side in "lr":
                    self.leg_to(side, 80, 85 - angle, out=12)
            pts = skin.points("pelvis", "spine", "clavicle", "neck", "head")
            off = [((p - hinge).dot(self.up), (p - self.hip).dot(self.long), p.z) for p in pts]
            seat = min(n for n, along, _ in off if along < 0.12)
            back = min(n for n, along, _ in off if 0.25 < along < 0.62)
            if angle > 0:
                self.hip += (top - press - min(z for _, along, z in off if along < 0.12)) / max(0.3, math.sin(a)) * 0.7 * self.long
            self.hip += (-press - seat) * self.up
            self.tilt += math.degrees(math.atan2(seat - back, 0.42))
        self.trunk()
        if finger != "flat":
            hands.use(P, finger)

    def trunk(self, curl=0.0, neck=0.0, lift=0.0, pitch=0.0):
        """Lay the body down; `curl` rolls the spine up (degrees), `lift` raises the hips."""
        P = self.P
        P.reset()
        P.hips(self.hip + Vector((0, 0, lift)), pitch=-90 + self.angle + self.tilt + pitch)
        if curl or neck:
            P.spine(curl, neck=neck)

    def leg_to(self, side, knee_bend, hip_flex, out=4.0, toes=20.0, point=None, knee_to=None):
        """The leg by its angles: `hip_flex` degrees up from lying flat, `knee_bend` back from straight. `knee_to` is where
        the knee points; give it when `out` changes, or an almost straight leg rolls with it."""
        P = self.P
        x = SX[side]
        a = P.head(f"thigh_{side}")
        f = rad(hip_flex)
        d = Vector((x * math.sin(rad(out)), -math.cos(f), math.sin(f))).normalized()
        knee = a + P.length[f"thigh_{side}"] * d
        g = rad(hip_flex - knee_bend)
        e = Vector((x * math.sin(rad(out)) * 0.6, -math.cos(g), math.sin(g))).normalized()
        ankle = knee + P.length[f"calf_{side}"] * e
        off = (knee - a) - (knee - a).project(ankle - a)
        P.leg(side, ankle, knee_to or (off if off.length > 0.005 else Vector((0, 0, 1))))
        # the foot: soles away from the head, toes pointed `toes` degrees past square
        P.foot(side, 0, math.degrees(math.atan2(-e.y, -e.z)) * -1 + (toes if point is None else point))

    def feet_flat(self, y, width=0.13, toes=8, pole=None):
        """Both feet flat on the floor, the ankles at `y`, `width` either side."""
        P = self.P
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * width, y, kit.ANKLE)), pole or Vector((x * 0.1, -0.3, 1)))
            P.foot(side, toes)

    def arms_beside(self, out=0.36, reach=0.46):
        """Arms along the body, palms on the floor."""
        P = self.P
        for side in "lr":
            x = SX[side]
            a = P.head(f"upperarm_{side}")
            kit.palm(P, side, Vector((x * out, a.y - reach, self.top + self.wrist)), Vector((x, 0, 0.15)), 0, blade=(0, 0))


class Kneeling:
    """On both knees, the shins and the backs of the feet on the floor."""

    def __init__(self, ctx, width=0.12):
        self.P = P = kit.Poser(ctx.rig)
        self.skin = skin = kit.Skin(ctx, P)
        self.width, self.knee, self.ankle = width, 0.07, 0.05
        for _ in range(3):  # drop the knee and the foot until each just touches
            self.pose()
            self.knee += -skin.low("thigh", "calf") - 0.001
            self.ankle += -skin.low("foot", "ball") - 0.001
        self.pose()

    def pose(self, back=0.0, pitch=0.0, spine=0.0, gaze=None):
        """The knees stay; the thighs lean `back` degrees from upright, the trunk `pitch` forward."""
        P = self.P
        P.reset()
        long = 0.998 * P.length["thigh_l"]
        P.hips((0, long * math.sin(rad(back)), self.knee + long * math.cos(rad(back))), pitch=pitch)
        if spine:
            P.spine(spine)
        if gaze is not None:
            P.gaze(gaze)
        rise = self.ankle - self.knee
        for side in "lr":
            knee = Vector((SX[side] * self.width, 0.0, self.knee))
            P.leg(side, knee + Vector((0, math.sqrt(P.length["calf_l"] ** 2 - rise ** 2), rise)), Vector((0, -1, -0.3)))
            P.foot(side, 0, 148)


class Prone:
    """Chest down on a bench that rises `angle` degrees towards the head (-Y), the toes on the floor behind."""

    def __init__(self, ctx, angle=45.0, height=0.44, press=0.014, up_pad=0.50, legs=None):
        """`up_pad`: how far up the pad from its foot the shoulder joints lie. `legs`: (ball y, half width) or None to find it."""
        import equipment
        self.P = P = kit.Poser(ctx.rig)
        self.skin = skin = kit.Skin(ctx, P)
        a = rad(angle)
        self.angle, self.long, self.up = angle, Vector((0, -math.cos(a), math.sin(a))), Vector((0, math.sin(a), math.cos(a)))
        foot = Vector((0, 0, height))
        self.gear = equipment.bench(angle, height, seat=0.10, back=up_pad + 0.10, width=0.27)
        self.gear.matrix_world = Matrix.Rotation(math.pi, 4, "Z")
        self.tilt, self.at, self.ball = 0.0, foot + (up_pad - 0.43) * self.long + 0.11 * self.up, None
        for _ in range(5):  # turn and move the trunk until the belly and the chest both touch
            self.trunk()
            for side in "lr":
                P.limb("arm", side, P.head(f"upperarm_{side}") + Vector((SX[side] * 0.34, 0, 0.30)), Vector((SX[side], 0, 0)))
            off = [((p - foot).dot(self.up), (p - foot).dot(self.long)) for p in skin.points("pelvis", "spine", "clavicle") if abs(p.x) < 0.13]
            low = min(n for n, along in off if 0.0 < along < 0.22)
            high = min(n for n, along in off if up_pad - 0.18 < along < up_pad + 0.08)
            self.at += (-press - low) * self.up
            self.tilt += math.degrees(math.atan2(high - low, up_pad - 0.13))
            self.at += (up_pad - (P.head("upperarm_l") - foot).dot(self.long)) * self.long
        self.legs = legs
        self.trunk()

    def trunk(self, gaze=None, neck=0.0):
        P = self.P
        P.reset()
        P.hips(self.at, pitch=90 - self.angle + self.tilt)
        if neck:
            P.spine(0, neck=neck)
        if gaze is not None:
            P.gaze(gaze)

    def toes(self, width=0.17, tip=52):
        """Straight legs back to the balls of the feet on the floor."""
        P = self.P
        for side in "lr":
            hip = P.head(f"thigh_{side}")
            far = math.sqrt(max(0.01, 0.955 ** 2 - (hip.z - 0.14) ** 2))
            ball = Vector((SX[side] * width, hip.y + far - 0.02, kit.BALL + 0.0002 * tip))  # rolling on to the toes lifts the joint a little
            P.on_toes(side, ball, tip, 6, knee=Vector((SX[side] * 0.15, -1, -0.4)))
