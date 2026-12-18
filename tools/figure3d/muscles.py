"""Where each working muscle lies on the figure: per vertex, a signed distance into the muscle
(metres, negative outside) and how deep a groove between two heads it sits in. figure.work_mask
writes the strongest of the chosen muscles into the mesh."""
import math

from mathutils import Vector


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def bump(x, centre, width):
    return math.exp(-(((x - centre) / width) ** 2))


class Thigh:
    """Coordinates on one thigh: t runs 0 at the hip joint to 1 at the knee, and the angle runs
    round the thigh in degrees, 0 at the front, +90 at the outside, -90 at the inside."""

    def __init__(self, rig, side):
        bones = rig.data.bones
        self.hip = rig.matrix_world @ bones[f"thigh_{side}"].head_local
        self.knee = rig.matrix_world @ bones[f"calf_{side}"].head_local
        self.out = Vector((1 if self.hip.x > 0 else -1, 0, 0))

    def at(self, co):
        axis = self.knee - self.hip
        t = (co - self.hip).dot(axis) / axis.length_squared
        r = co - (self.hip + t * axis)
        fwd = Vector((0, -1, 0))
        return t, math.degrees(math.atan2(r.dot(self.out), r.dot(fwd)))


DEG = 0.0014  # metres of skin per degree round a thigh about 8 cm across
OUTSIDE = (-1.0, 0.0)


def quads(thigh):
    """Four-headed muscle on the front of the thigh. Its inner edge follows the sartorius, which
    runs from the outer hip diagonally to the inner knee; the vastus medialis bulges inwards as a
    teardrop just above the knee. Faint grooves split the rectus femoris from the vasti."""
    length = (thigh.knee - thigh.hip).length

    def f(co, n):
        if (co.x > 0) != (thigh.hip.x > 0):
            return OUTSIDE
        t, a = thigh.at(co)
        axis = thigh.knee - thigh.hip
        radial = (co - (thigh.hip + t * axis)).length
        if t < -0.2 or t > 1.2 or radial > 0.13:  # not the thigh: hands, the other leg, the belly
            return OUTSIDE
        inner = 35 - (t - 0.1) / 0.75 * 110
        if t > 0.68:
            inner = min(inner, -104 + 2000 * (t - 0.86) ** 2)
        top = 0.08 + 0.1 * smooth(60, -40, a)  # higher on the outside of the hip
        d = min(
            (a - inner) * DEG,
            (103 - a) * DEG,
            (t - top) * length,
            (0.97 - t) * length,
        )
        g = 0.0 if t > 0.8 else 0.28 * (bump(a, 30, 3.5) + bump(a, -22, 3.5)) * smooth(0.8, 0.65, t)
        return d, g

    return f


def glutes(left, right):
    """Two rounded buttocks behind the hip joints, from the gluteal fold to the top of the pelvis."""

    def f(co, n):
        hip = left if co.x > 0 else right
        dx = (abs(co.x) - 0.085) / 0.075
        dz = (co.z - (hip.hip.z - 0.06)) / 0.11
        if n.y < -0.2:
            return OUTSIDE
        return min((1 - math.hypot(dx, dz)) * 0.08, (n.y - 0.25) * 0.08), 0.0

    return f


def masks(rig, ids):
    """Mask functions for the muscle ids, e.g. ("quads", "glutes")."""
    left, right = Thigh(rig, "l"), Thigh(rig, "r")
    table = {
        "quads": lambda: [quads(left), quads(right)],
        "glutes": lambda: [glutes(left, right)],
    }
    out = []
    for i in ids:
        out += table[i]()
    return out
