"""What the leg machines share: legs set by their angles, and a padded lever that turns with the shins."""
import math

import equipment
import kit
from kit import Matrix, SX, Vector, rad

SIDE = Vector((-3.1, -2.7, 0.8))


def leg_by(P, side, thigh, shin, point=0.0):
    """The leg by the directions of thigh and shin; the foot square to the shin, or pointed `point` degrees."""
    a = P.head(f"thigh_{side}")
    knee = a + P.length[f"thigh_{side}"] * thigh.normalized()
    ankle = knee + P.length[f"calf_{side}"] * shin.normalized()
    off = (knee - a) - (knee - a).project(ankle - a)
    P.leg(side, ankle, off if off.length > 0.004 else Vector((0, thigh.z, -thigh.y)))  # straight: the front of the knee, whichever way the leg points
    turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
    P.orient(f"foot_{side}", turn @ Matrix.Rotation(rad(point), 3, "X") @ P.flat_foot(side))
    return knee


def sagittal(deg):
    """Straight down is 0, straight ahead 90, straight up 180."""
    return Vector((0, -math.sin(rad(deg)), -math.cos(rad(deg))))


def lever(length, depth, half=0.25, roll=0.05, arms=None):
    """Two arms from the knee axis (the root, along X) down to a padded roller `length` below and `depth` in front."""
    at = (-depth, -length)
    meshes = [equipment.tube("Roller", (-half + 0.03, *at), (half - 0.03, *at), roll, "pad"),
              equipment.tube("Axle", (-half - 0.01, *at), (half + 0.01, *at), 0.014, "iron")]
    for x in arms or (-half, half):
        meshes += [equipment.tube("Lever", (x, 0, 0), (x, *at), 0.017), equipment.tube("Hub", (x - 0.022, 0, 0), (x + 0.022, 0, 0), 0.036, "iron")]
    return equipment.group("Lever", meshes)


def turned(at, deg):
    """World matrix of a lever at the knee axis `at`, swung `deg` degrees forward and up."""
    return Matrix.Translation(at) @ Matrix.Rotation(rad(-deg), 4, "X")


def grips(P, points, thumb, pole, tilt=0.0):
    """Hands on two fixed handles: `points` is the left one, mirrored. Returns (meshes, Held)."""
    held, meshes = [], []
    for side in "lr":
        x = SX[side]
        at = Vector((x * points[0], points[1], points[2]))
        t = Vector((x * thumb[0], thumb[1], thumb[2])).normalized()
        bar = equipment.tube("Shaft", at - 0.07 * t, at + 0.07 * t, equipment.BAR_RADIUS, "iron")
        root = equipment.group(f"Grip_{side}", [])
        root.matrix_world = kit.bar_matrix(at, t)
        meshes.append(bar)
        held.append(kit.Held(side, bar, root))

    def hold(blade=(0, 0)):
        for side in "lr":
            x = SX[side]
            P.hold(side, Vector((x * points[0], points[1], points[2])), Vector((x * thumb[0], thumb[1], thumb[2])),
                   Vector((x * pole[0], pole[1], pole[2])), tilt=tilt, blade=blade)
    return meshes, held, hold


SOFT = {"Seat": 0.045, "BackPad": 0.03, "ChestPad": 0.03}  # how far the pads give under the body


class Chair:
    """A machine's seat with a back rest and the figure against it, leaning `lean` degrees back; `meshes` is the seat,
    its post and its feet, for the machine to build on."""

    def __init__(self, ctx, top=0.46, feet=-0.44, lean=7, width=0.17, toes=12, tall=0.68, half=0.16, edge=-0.33):
        from cables import Seated
        tube = equipment.tube
        self.sit = Seated(ctx, top=top, feet=feet, width=width, toes=toes)
        self.P, self.skin, self.top, self.lean = self.sit.P, self.sit.skin, top, lean
        self.pose()
        t = math.tan(rad(lean))
        self.behind = behind = max(p.y - t * (p.z - top) for p in self.skin.points("spine", "clavicle") if p.z < top + 0.55)
        along, out = Vector((0, math.sin(rad(lean)), math.cos(rad(lean)))), Vector((0, math.cos(rad(lean)), -math.sin(rad(lean))))
        back = behind - 0.03
        self.post = behind + 0.14 + t * 0.4
        self.meshes = [
            equipment.block("Seat", (0.36, back - edge, 0.09), (0, (back + edge) / 2, top - 0.045)),
            equipment.block("BackPad", (2 * half, tall, 0.08), Vector((0, behind - 0.006, top + 0.03)) + (tall / 2 + 0.01) * along + 0.04 * out, turn=90 - lean),
            tube("Beam", (0, edge + 0.08, top - 0.12), (0, self.post, top - 0.12), 0.03), tube("Post", (0, self.post, 0.03), (0, self.post, top + 0.42), 0.032),
            tube("Strut", (0, self.post, top + 0.36), Vector((0, behind, top + 0.03)) + 0.40 * along + 0.08 * out, 0.022),
            tube("Leg", (0, edge + 0.10, top - 0.12), (0, edge + 0.10, 0.03), 0.03), tube("Foot", (-0.26, edge + 0.10, 0.026), (0.26, edge + 0.10, 0.026), 0.026),
            tube("Beam", (0, edge + 0.10, 0.026), (0, self.post, 0.026), 0.024)]
        self.shoulder = self.P.head("upperarm_l").copy()

    def pose(self, gaze=2, legs=True):
        self.sit.pose(-self.lean, gaze=gaze, legs=legs)


class Arms:
    """Two lever arms that swing together about an axle at `pivot` (y, z), a handle on each: the left hand's grip is at
    `at`, its thumb along `thumb`, when the arms stand at 0 degrees. Positive degrees swing what hangs below the axle
    forward, and lift what lies ahead of it."""

    def __init__(self, pivot, at, thumb, aside=0.09, end=None, thick=0.02, gap=0.0):
        """`aside`: how far outside the grip the arm runs. `end`: which end of the handle meets it, +1 the thumb's.
        `gap`: the axle is two stubs that leave this much free on each side of the middle, for elbows level with it."""
        self.pivot = Vector((0, *pivot))
        self.at, self.thumb = Vector(at), Vector(thumb).normalized()
        self.out = self.at.x + aside
        end = end if end is not None else (1 if self.thumb.x > 0.3 else -1)
        tube = equipment.tube
        meshes = [tube("Axle", (s * gap, *pivot), (s * (self.out + 0.03), *pivot), 0.024, "iron") for s in (-1, 1)]
        self.shafts, self.roots = {}, {}
        for side in "lr":
            x = SX[side]
            m = lambda v: Vector((x * v[0], v[1], v[2]))
            self.shafts[side] = tube("Shaft", m(self.at - 0.072 * self.thumb), m(self.at + 0.072 * self.thumb), equipment.BAR_RADIUS, "iron")
            tip = self.at + (0.085 if end > 0 else -0.097) * self.thumb  # the little finger's end needs more room
            corner = Vector((self.out, tip.y, tip.z))
            meshes += [self.shafts[side], tube("Shaft", m(self.at + end * 0.07 * self.thumb), m(tip), 0.0145), equipment.ball("Joint", 0.0148, m(tip), "steel"),
                       tube("Arm", m(tip), m(corner), 0.0145), equipment.ball("Joint", thick, m(corner), "steel"),
                       tube("Arm", m(corner), m((self.out, *pivot)), thick), tube("Hub", m((self.out - 0.028, *pivot)), m((self.out + 0.028, *pivot)), 0.04, "iron")]
            self.roots[side] = equipment.group(f"Grip_{side}", [])
        self.lever = equipment.group("Lever", meshes, at=self.pivot)

    def spot(self, deg):
        """The left grip and its thumb's direction with the arms at `deg`."""
        m = turned(self.pivot, deg)
        return m @ (self.at - self.pivot), m.to_3x3() @ self.thumb

    def hold(self, P, deg, pole, tilt=0.0, blade=None, sides="lr"):
        at, thumb = self.spot(deg)
        out = {self.lever: turned(self.pivot, deg)}
        for side in sides:
            m = lambda v: Vector((SX[side] * v[0], v[1], v[2]))
            P.hold(side, m(at), m(thumb), m(pole), tilt=tilt, blade=blade)
            out[self.roots[side]] = kit.bar_matrix(m(at), m(thumb))
        return out

    def held(self, sides="lr"):
        return [kit.Held(s, self.shafts[s], self.roots[s]) for s in sides]

    def stand(self, y0=None, y1=None):
        """Two posts that carry the axle, on feet from y0 to y1."""
        tube, x, (_, y, z) = equipment.tube, self.out + 0.055, self.pivot
        y0, y1 = y - 0.25 if y0 is None else y0, y + 0.25 if y1 is None else y1
        meshes = [tube("Post", (s * x, y, 0.03), (s * x, y, z + 0.02), 0.028) for s in (-1, 1)]
        meshes += [tube("Foot", (s * x, y0, 0.026), (s * x, y1, 0.026), 0.026) for s in (-1, 1)]
        return meshes + [tube("Foot", (-x, y1 - 0.03, 0.026), (x, y1 - 0.03, 0.026), 0.024)]


def swing(pivot, at, rise):
    """The degrees that take the grip `at` (x, y, z) up (+) or down by `rise` metres on its circle about `pivot`, for an
    axle well behind or ahead of it."""
    dy, dz = at[1] - pivot[0], at[2] - pivot[1]
    r = math.hypot(dy, dz)
    a = math.asin(max(-1, min(1, (dz + rise) / r))) - math.asin(dz / r)
    return math.degrees(a) * (1 if dy < 0 else -1)


class Ride:
    """A pad or plate that goes with a body part, hung on links from fixed axles. Build it with the body in a pose where it
    lies right; `links` are (axle, point on the pad there, radius)."""

    def __init__(self, P, bone, meshes, links=(), name="Pad"):
        self.P, self.bone, self.back = P, bone, P.M[bone].inverted()
        self.root = equipment.group(name, meshes)
        self.links = [(equipment.cable(f"Arm_{name}_{i}", r, "steel"), Vector(a), Vector(b)) for i, (a, b, r) in enumerate(links)]

    def lay(self):
        m = self.P.M[self.bone] @ self.back
        return {self.root: m, **{t: kit.stretch(a, m @ b) for t, a, b in self.links}}


class Smith:
    """A bar that runs up and down two rails at `y`, the plates outside them."""

    def __init__(self, y, half=0.50, height=2.06, foot=0.45):
        from equipment import cylinder, tube
        out = half + 0.13
        meshes = [cylinder("Shaft", equipment.BAR_RADIUS, 2 * half + 0.05, 0, "iron")]
        for s in (-1, 1):
            meshes += [cylinder("Carriage", 0.036, 0.075, s * half, "iron"), cylinder("Sleeve", 0.024, 0.20, s * (half + 0.12), "iron"),
                       cylinder("PlateA", 0.17, 0.05, s * out, "rubber", 96), cylinder("Hub", 0.055, 0.075, s * out, "iron")]
        self.bar, self.y = equipment.group("Bar", meshes), y
        self.frame = equipment.group("Rails", [
            *[tube("Rail", (s * half, y, 0.03), (s * half, y, height), 0.0165) for s in (-1, 1)],
            *[tube("Post", (s * half, y + 0.17, 0.03), (s * half, y + 0.17, height), 0.03) for s in (-1, 1)],
            *[tube("Foot", (s * half, y - foot, 0.026), (s * half, y + 0.42, 0.026), 0.026) for s in (-1, 1)],
            *[tube("Link", (s * half, y, z), (s * half, y + 0.17, z), 0.02) for s in (-1, 1) for z in (0.07, height - 0.02)],
            tube("Cross", (-half, y + 0.17, height - 0.02), (half, y + 0.17, height - 0.02), 0.03), tube("Cross", (-half, y + 0.42, 0.026), (half, y + 0.42, 0.026), 0.024)])


class Platform:
    """A padded plate under both shins that rides up and down a post behind the figure: the weight that helps."""

    def __init__(self, P, skin, y, post, height):
        self.P, self.y = P, y
        self.level()
        low = min(p.z for p in skin.points("calf", "thigh") if abs(p.y - y - 0.115) < 0.14) + 0.004
        self.start = P.head("calf_l").z
        tube = equipment.tube
        self.root = equipment.group("Platform", [
            equipment.block("RidePad", (0.44, 0.30, 0.07), (0, y + 0.115, low - 0.035)), tube("Arm", (0, y + 0.10, low - 0.095), (0, post, low - 0.095), 0.028),
            tube("Sleeve", (0, post, low - 0.17), (0, post, low - 0.02), 0.044, "iron")])
        self.still = equipment.group("Guide", [tube("Post", (0, post, 0.03), (0, post, height), 0.03), tube("Foot", (-0.30, post, 0.026), (0.30, post, 0.026), 0.026)])

    def level(self):
        """The knees stay at `y` as the hips swing over them, the shins level behind."""
        P = self.P
        for side in "lr":
            x, a, long = SX[side], P.head(f"thigh_{side}"), P.length[f"thigh_{side}"]
            swing = math.asin((self.y - a.y) / long)
            knee = a + long * Vector((x * 0.02, math.sin(swing), -math.cos(swing))).normalized()
            ankle = knee + P.length[f"calf_{side}"] * Vector((0, 1, 0.01)).normalized()
            P.leg(side, ankle, (knee - a) - (knee - a).project(ankle - a))
            P.foot(side, 4, 128)

    def lay(self):
        return {self.root: kit.Matrix.Translation((0, 0, self.P.head("calf_l").z - self.start))}


def middle(a, b, c):
    """The centre of the circle through three points, seen from the side."""
    (ay, az), (by, bz), (cy, cz) = ((p.y, p.z) for p in (a, b, c))
    d = 2 * (ay * (bz - cz) + by * (cz - az) + cy * (az - bz))
    A, B, C = ay * ay + az * az, by * by + bz * bz, cy * cy + cz * cz
    return Vector((0, (A * (bz - cz) + B * (cz - az) + C * (az - bz)) / d, (A * (cy - by) + B * (ay - cy) + C * (by - ay)) / d))
