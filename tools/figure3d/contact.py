"""Contact between the skin and equipment: how far a cylinder (bar, handle) is from the skin, and
seating one so it just rests on it."""
import math

import bpy
from mathutils import Matrix, Vector

from rig import update


TOUCHING = 0.0005


def body_points(body):
    """The deformed skin's vertices in world space (after the rig and subdivision)."""
    return skin(body)[0]


def skin(body):
    """The deformed skin's vertices and outward normals in world space."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    m = ev.matrix_world
    n = m.to_3x3()
    vs = ev.data.vertices
    return [m @ v.co for v in vs], [(n @ v.normal).normalized() for v in vs]


def gap_to_cylinder(points, origin, axis, radius, half_length, normals=None):
    """Smallest distance from the skin to the cylinder's surface along its middle `half_length` either
    side of `origin`, in metres. Negative means the cylinder sinks into the body. With `normals`, a
    cylinder lying wholly inside the body (behind the nearest skin) also counts as negative."""
    axis = axis.normalized()
    best, nearest = math.inf, None
    for i, p in enumerate(points):
        v = p - origin
        along = v.dot(axis)
        if abs(along) < half_length:
            d = (v - along * axis).length - radius
            if d < best:
                best, nearest = d, (i, along)
    if normals is not None and nearest is not None and abs(best) > TOUCHING:  # on the surface, neither side is "inside"
        i, along = nearest
        if (origin + along * axis - points[i]).dot(normals[i]) < 0:
            return -abs(best) - radius
    return best


def cylinder_axis(obj):
    """Cylinders here lie along their object's local Z (Blender's primitive), turned to world X."""
    return (obj.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()


def seat_on_skin(obj, body, radius, direction, clearance=0.001, half_length=0.22, axis=None):
    """Slide `obj` along `direction` (off the skin, or onto it) until the cylinder just rests on the
    body with `clearance` to spare. Returns how far it moved, in metres."""
    update()
    pts, normals = skin(body)
    axis = axis or cylinder_axis(obj)
    out = direction.normalized()
    start = obj.matrix_world.copy()
    lo, hi = -0.06, 0.08
    for _ in range(24):
        mid = (lo + hi) / 2
        o = start.translation + mid * out
        if gap_to_cylinder(pts, o, axis, radius, half_length, normals) < clearance:
            lo = mid
        else:
            hi = mid
    obj.matrix_world = Matrix.Translation(hi * out) @ start
    update()
    return hi
