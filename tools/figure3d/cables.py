"""Cable machines: a pulley, the line from it, and what the hands hold; and sitting on a seat."""
import math

import equipment
import kit
from kit import LEFT, SX, Matrix, Vector, rad

FACING = Vector((-3.1, -2.6, 0.55))  # the camera when the machine stands in front of the figure: more from the side
SEAT = {"Seat": 0.045}
HOOK = 0.05  # a straight cable bar's eye, over the bar


class Line:
    """One cable: from the pulley of a tower at (x, y), or from the bare point `exit_`, to a bar or a handle."""

    def __init__(self, at=None, pulley=2.0, exit_=None, name="Tower", height=2.1):
        self.tower = equipment.tower(at, height=max(height, pulley + 0.08), pulley=pulley, name=name) if at else None
        self.exit = Vector(self.tower["exit"]) if at else Vector(exit_)
        self.cable = equipment.cable()

    def static(self):
        return [self.tower] if self.tower else []

    def frame(self, at, axis=LEFT):
        """World matrix for a bar or handle at `at`: its X along `axis`, its hook turned to the pulley."""
        z = (self.exit - at)
        x = axis.normalized()
        z = (z - z.dot(x) * x).normalized()
        return Matrix.Translation(at) @ Matrix((x, z.cross(x), z)).transposed().to_4x4()

    def lay(self, m, hook=HOOK):
        """The cable from the pulley to the hook of what lies at the matrix `m`."""
        return {self.cable: kit.stretch(self.exit, m @ Vector((0, 0, hook)))}


def two_hands(P, line, gear, at, half, pole, tilt=0.0, blade=None, thumbs_in=True):
    """Both hands on a straight cable bar at `at`, the cable to its eye. Returns what to place."""
    kit.on_bar(P, at, half, pole, thumbs_in=thumbs_in, tilt=tilt, blade=blade)
    m = line.frame(at)
    return {gear: m, **line.lay(m)}


class Rope:
    """A rope with a knob at each end, held one end in each hand: the thumb side towards the knob, or, with
    `thumb_in`, towards the middle where the two ends meet on the cable."""

    def __init__(self, line, thumb_in=False, slack=0.13):
        self.line, self.sign, self.slack = line, -1 if thumb_in else 1, slack
        self.end = {s: equipment.group(f"Rope_{s}", [equipment.cylinder("Shaft", equipment.BAR_RADIUS, 0.15, 0, "rope"),
                                                    equipment.ball("Knob", 0.025, (0.08, 0, 0), "rope")]) for s in "lr"}
        self.tail = {s: equipment.cable(f"Tail_{s}", 0.013, "rope") for s in "lr"}
        self.knot = equipment.group("Knot", [equipment.ball("KnotBall", 0.019, (0, 0, 0), "rope")])

    def lay(self, P, at, thumb, pole, tilt=0.0, blade=None):
        """Grip at `at` with the thumb along `thumb` and the elbow towards `pole` (the left side's; the right mirrors)."""
        out, inner = {}, {}
        for side in "lr":
            x = SX[side]
            m = lambda v: Vector((x * v[0], v[1], v[2]))
            t = m(thumb).normalized()
            P.hold(side, m(at), t, m(pole), tilt=tilt, blade=blade)
            out[self.end[side]] = kit.bar_matrix(m(at), self.sign * t)
            inner[side] = m(at) - 0.07 * self.sign * t
        mid = (inner["l"] + inner["r"]) / 2
        knot = mid + self.slack * (self.line.exit - mid).normalized()
        for side in "lr":
            out[self.tail[side]] = kit.stretch(inner[side], knot)
        out[self.knot] = Matrix.Translation(knot)
        out[self.line.cable] = kit.stretch(self.line.exit, knot)
        return out

    def held(self):
        return [kit.Held(s, equipment.parts(self.end[s])[0], self.end[s]) for s in "lr"]


def front(deg, length=1.0):
    """A vector `deg` degrees forward from hanging straight down."""
    return length * Vector((0, -math.sin(rad(deg)), -math.cos(rad(deg))))


class Seated:
    """Sitting on a flat seat whose top is at `top`, the feet flat on the floor."""

    def __init__(self, ctx, top=0.46, press=0.012, feet=-0.44, width=0.17, toes=12):
        self.P = P = kit.Poser(ctx.rig)
        self.skin = skin = kit.Skin(ctx, P)
        self.feet, self.width, self.toes, self.hip = feet, width, toes, top + 0.10
        for _ in range(4):
            self.pose()
            self.hip += top - press - min(p.z for p in skin.points("pelvis", "thigh") if p.y > -0.12)
        self.pose()

    def pose(self, pitch=0.0, spine=0.0, gaze=None, legs=True):
        P = self.P
        P.reset()
        P.hips((0, 0, self.hip), pitch=pitch)
        if spine:
            P.spine(spine)
        if gaze is not None:
            P.gaze(gaze)
        if legs:
            for side in "lr":
                x = SX[side]
                P.leg(side, Vector((x * self.width, self.feet, kit.ANKLE)), Vector((x * 0.15, -1, 0.6)))
                P.foot(side, self.toes)

    def chest(self, z, half=0.15):
        """How far forward the skin of the trunk reaches at height `z` in the pose now."""
        return min(p.y for p in self.skin.points("spine", "clavicle", "pelvis") if abs(p.z - z) < 0.03 and abs(p.x) < half)
