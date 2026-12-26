"""Rubber bands: a tube with a handle in each hand, or a flat loop laid round the body."""
import math

import numpy as np

import equipment
import kit
from cables import Line
from kit import SX, Matrix, Vector

THICK = 0.006  # the tube's radius
STRAP = 0.11  # from the grip to where the band hooks on to the handle


class Band:
    """One rubber tube to each hand. `ends` is where the left one leaves the floor, a foot or a post; the right mirrors.
    `longer`: straps that reach past the wrist, for a band that runs along the forearm."""

    def __init__(self, ends, longer=0.0):
        self.hook = STRAP + longer
        self.lines = {s: Line(exit_=(SX[s] * ends[0], ends[1], ends[2]), cable=equipment.cable(f"Band_{s}", THICK, "band")) for s in "lr"}
        self.grips = {s: equipment.handle(f"Handle_{s}", longer=longer) for s in "lr"}

    def lay(self, P, at, thumb, pole, tilt=0.0, blade=None, sides="lr"):
        """Both hands on the handles: `at`, `thumb` and `pole` are the left side's."""
        out = {}
        for s in sides:
            m = lambda v: Vector((SX[s] * v[0], v[1], v[2]))
            P.hold(s, m(at), m(thumb), m(pole), tilt=tilt, blade=blade)
            root = self.lines[s].frame(m(at), m(thumb))
            out |= {self.grips[s]: root, **self.lines[s].lay(root, self.hook)}
        return out

    def held(self):
        return [kit.Held(s, equipment.parts(self.grips[s])[0], self.grips[s]) for s in "lr"]


def piece(name, *points):
    """A still length of the tube through these points."""
    pts = [Vector(p) for p in points]
    return equipment.group(name, [equipment.tube(name, a, b, THICK, "band") for a, b in zip(pts, pts[1:])]
                           + [equipment.ball(name, THICK, p, "band") for p in pts[1:-1]])


def frame(half, y, height, reach=0.24, far=False):
    """What a band is fastened to: two uprights `half` either side at `y` with a bar across the top, or one if 0. `far`: only
    the one away from the camera, its bar reaching in over the figure."""
    tube = equipment.tube
    xs = (half,) if far else (-half, half) if half else (0,)
    end = -0.30 if far else -half - 0.03
    meshes = [tube("Post", (x, y, 0.03), (x, y, height), 0.026) for x in xs]
    meshes += [tube("Foot", (x, y - reach, 0.026), (x, y + reach, 0.026), 0.026) for x in xs]
    if half:
        meshes += [tube("Bar", (end, y, height), (half + 0.03, y, height), 0.024),
                   tube("Foot", (end if far else -half, y, 0.026), (half, y, 0.026), 0.022)]
    else:
        meshes += [tube("Foot", (-reach, y, 0.026), (reach, y, 0.026), 0.026), equipment.ball("Cap", 0.03, (0, y, height), "steel")]
    return equipment.group("Frame", meshes)


FLAT, THIN = 0.045, 0.0025  # a flat band's width and thickness


def outline(points, e1, e2, gap=0.001, n=96):
    """The rounded outline of the points in the plane (e1, e2), as tight as a band pulled round them: for `n` directions
    how far it reaches, and where it lies."""
    turn = np.linspace(0, 2 * math.pi, n, endpoint=False)
    xy = np.array([(p.dot(e1), p.dot(e2)) for p in points])
    way = np.stack([np.cos(turn), np.sin(turn)], 1)
    far = (xy @ way.T).max(0)
    for _ in range(3):  # round off the corners between the points
        far = np.maximum((np.roll(far, 1) + 2 * far + np.roll(far, -1)) / 4, far)
    far = far + gap
    step = 2 * math.pi / n
    side = (np.roll(far, -1) - np.roll(far, 1)) / (2 * step)
    return far, (far[:, None] * way + side[:, None] * np.stack([-np.sin(turn), np.cos(turn)], 1)).tolist()


def sleeve(name, line, axis, high=FLAT):
    """The part of a flat band that lies round something: along the points `line`, its width along `axis`."""
    n = len(line)
    out = []
    for i, p in enumerate(line):
        t = (line[min(i + 1, n - 1)] - line[max(i - 1, 0)]).normalized()
        out.append(t.cross(axis).normalized())
    mid = sum(line, Vector()) / n
    if sum((p - mid).dot(o) for p, o in zip(line, out)) < 0:
        out = [-o for o in out]
    corners = [(0, -1), (1, -1), (1, 1), (0, 1)]
    verts = [p + THIN * a * o + high / 2 * b * axis for p, o in zip(line, out) for a, b in corners]
    faces = [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for i in range(n - 1) for k in range(4)]
    return equipment.mesh(name, verts, [*faces, (3, 2, 1, 0), tuple(4 * n - 4 + k for k in range(4))], "band")


def strip(a, b, axis):
    """World matrix that lays a unit strip (along X, its width along Z) flat from a to b."""
    x = (b - a).normalized()
    z = (axis - axis.dot(x) * x).normalized()
    m = Matrix((x * (b - a).length, z.cross(x), z)).transposed().to_4x4()
    return Matrix.Translation((a + b) / 2) @ m


def unit_strip(name="Band", high=FLAT):
    return equipment.block(name, (1.0, THIN, high), (0, 0, 0), "band", bevel=0)


class Wrap:
    """A flat band's part round one piece of the body, square to `axis` at the height of the point `centre`; it moves
    with `bone`. `arc` is from and to which direction it lies on the skin, in degrees from `e1` towards `axis` x `e1`:
    all round without it."""

    def __init__(self, P, skin, bone, centre, axis, kinds, arc=None, e1=kit.LEFT, high=FLAT, name="Wrap"):
        self.P, self.bone = P, bone
        m = P.M[bone]
        self.axis = axis.normalized()
        e1 = (e1 - e1.dot(self.axis) * self.axis).normalized()
        e2 = self.axis.cross(e1)
        pts = [p for p in skin.points(*kinds) if abs((p - centre).dot(self.axis)) < high / 2 + 0.004]
        _, xy = outline(pts, e1, e2)
        n, base = len(xy), centre.dot(self.axis) * self.axis
        a, b = arc or (0, 360)
        self.line = [base + xy[i % n][0] * e1 + xy[i % n][1] * e2 for i in range(round(a / 360 * n), round(b / 360 * n) + 1)]
        self.root = equipment.group(name, [sleeve(name, self.line, self.axis, high)])
        self.start = m.inverted()

    def lay(self):
        """What to place, and where the two ends are now."""
        m = self.P.M[self.bone] @ self.start
        return {self.root: m}, m @ self.line[0], m @ self.line[-1]


def down(P, bone, at):
    """The point `at` metres along the bone from its head."""
    m = P.M[bone]
    return m.translation + at * m.to_3x3().col[1].normalized()


class Sling:
    """A flat band laid behind both legs, `at` metres down `bone`, whose two ends run on to the points `ends` (the left
    one; the right mirrors) that pull at them. Laid on the skin in the pose as it is now."""

    def __init__(self, P, skin, bone, at, ends, kinds=("thigh", "calf"), high=FLAT):
        self.ends = {s: Vector((SX[s] * ends[0], ends[1], ends[2])) for s in "lr"}
        mid = (down(P, f"{bone}_l", at) + down(P, f"{bone}_r", at)) / 2
        pull = ((self.ends["l"] + self.ends["r"]) / 2 - mid).normalized()
        axis = kit.LEFT.cross(pull)  # so that 90 degrees is where it is pulled to
        self.axis = axis
        self.wraps = {s: Wrap(P, skin, f"{bone}_{s}", down(P, f"{bone}_{s}", at), axis, [f"{k}_{s}" for k in kinds],
                              (-90, 6) if s == "l" else (174, 270), high=high, name=f"Wrap_{s}") for s in "lr"}
        self.strips = {n: unit_strip("Band", high) for n in "lrm"}

    def lay(self):
        left, l_mid, l_out = self.wraps["l"].lay()
        right, r_out, r_mid = self.wraps["r"].lay()
        return {**left, **right, self.strips["m"]: strip(l_mid, r_mid, self.axis), self.strips["l"]: strip(l_out, self.ends["l"], self.axis),
                self.strips["r"]: strip(r_out, self.ends["r"], self.axis)}


class Loop:
    """A flat band round both legs, laid on the skin `at` metres down `bone` in the pose as it is now."""

    def __init__(self, P, skin, bone, at, kinds=("thigh", "calf"), high=FLAT):
        self.P = P
        axis = sum((P.M[f"{bone}_{s}"].to_3x3().col[1].normalized() for s in "lr"), Vector()).normalized()
        self.axis = axis
        both = {s: Wrap(P, skin, f"{bone}_{s}", down(P, f"{bone}_{s}", at), axis, [f"{k}_{s}" for k in kinds], high=high, name=f"Wrap_{s}") for s in "lr"}
        # where the straight parts leave each leg: the direction in which both legs reach as far
        e1 = (kit.LEFT - kit.LEFT.dot(axis) * axis).normalized()
        e2 = axis.cross(e1)
        n = len(both["l"].line) - 1
        far = {s: [w.line[i].dot(e1) * math.cos(2 * math.pi * i / n) + w.line[i].dot(e2) * math.sin(2 * math.pi * i / n) for i in range(n)]
               for s, w in both.items()}
        ahead = [far["l"][i] - far["r"][i] for i in range(n)]
        first = next(i for i in range(n) if ahead[i] >= 0 > ahead[(i + 1) % n])  # counterclockwise off the left leg
        last = next(i for i in range(n) if ahead[i] < 0 <= ahead[(i + 1) % n])
        self.legs = {}
        for s, (a, b) in {"l": (last - n, first), "r": (first, last)}.items():
            w = both[s]
            w.line = [w.line[i % n] for i in range(a, b + 1)]
            for p in equipment.parts(w.root):
                equipment.bpy.data.objects.remove(p)
            w.root["parts"] = []
            w.root = equipment.group(f"Wrap_{s}", [sleeve("Wrap", w.line, axis, high)])
            self.legs[s] = w
        self.strips = [unit_strip("Band", high), unit_strip("Band", high)]

    def lay(self):
        left, l0, l1 = self.legs["l"].lay()
        right, r0, r1 = self.legs["r"].lay()
        axis = sum((self.P.M[w.bone].to_3x3().col[1].normalized() for w in self.legs.values()), Vector()).normalized()
        return {**left, **right, self.strips[0]: strip(l1, r0, axis), self.strips[1]: strip(r1, l0, axis)}
