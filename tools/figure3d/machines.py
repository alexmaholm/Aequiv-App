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
    P.leg(side, ankle, off if off.length > 0.004 else Vector((0, -1, 0)))
    turn = P.M[f"calf_{side}"].to_3x3() @ P.base[f"calf_{side}"].to_3x3().inverted()
    P.orient(f"foot_{side}", turn @ Matrix.Rotation(rad(point), 3, "X") @ P.flat_foot(side))
    return knee


def sagittal(deg):
    """Straight down is 0, straight ahead 90, straight up 180."""
    return Vector((0, -math.sin(rad(deg)), -math.cos(rad(deg))))


def lever(length, depth, half=0.25, roll=0.05):
    """Two arms from the knee axis (the root, along X) down to a padded roller `length` below and `depth` in front."""
    at = (-depth, -length)
    meshes = [equipment.tube("Roller", (-half + 0.03, *at), (half - 0.03, *at), roll, "pad"),
              equipment.tube("Axle", (-half - 0.01, *at), (half + 0.01, *at), 0.014, "iron")]
    for x in (-half, half):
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
