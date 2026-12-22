"""Gym equipment built from simple solids. Each builder returns the root object; a held bar runs along the
root's local X axis with the hand at its middle, unless said otherwise. parts(root) lists the meshes."""
import math

import bpy
from mathutils import Matrix, Vector

import stage

BAR_RADIUS = 0.015  # 30 mm, as a real handle: agg84's fingers close round it as far as the bigger MPFB hand did round 38 mm
_materials = {}


def material(name):
    """One shared material per kind: iron (bars), rubber (plates), steel (frames), pad (upholstery), rope, band."""
    look = {"rubber": ((0.05, 0.05, 0.055), 0.55), "steel": ((0.16, 0.165, 0.175), 0.5), "pad": ((0.045, 0.047, 0.052), 0.62),
            "rope": ((0.09, 0.085, 0.08), 0.9), "band": ((0.09, 0.1, 0.12), 0.7), "wood": ((0.22, 0.17, 0.12), 0.7),
            "ball": ((0.13, 0.14, 0.155), 0.6), "wall": ((0.60, 0.61, 0.63), 0.9)}
    m = _materials.get(name)
    try:
        m.name
    except (AttributeError, ReferenceError):  # not made yet, or gone with an earlier scene
        m = stage.iron() if name == "iron" else stage.clay(name.capitalize(), *look[name])
        _materials[name] = m
    return m


def _finish(ob, name, mat, bevel):
    ob.name = name
    bpy.ops.object.shade_smooth()
    if bevel:
        b = ob.modifiers.new("Bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        ob.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True
    ob.data.materials.append(mat if not isinstance(mat, str) else material(mat))
    return ob


def cylinder(name, radius, depth, x, mat, verts=48):
    """A smoothed, bevelled cylinder lying along X, centred at x."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=(x, 0, 0),
                                        rotation=(0, math.radians(90), 0))
    return _finish(bpy.context.object, name, mat, min(0.006, radius * 0.3))


def tube(name, a, b, radius, mat="steel", verts=32):
    """A cylinder from point a to point b."""
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=(b - a).length)
    ob = _finish(bpy.context.object, name, mat, min(0.004, radius * 0.3))
    ob.matrix_world = Matrix.Translation((a + b) / 2) @ Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    return ob


def block(name, size, at, mat="pad", bevel=0.018, turn=0.0):
    """A soft-edged box: `size` (x, y, z), centred at `at`, tipped `turn` degrees about X."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _finish(ob, name, mat, min(bevel, min(size) * 0.45))
    ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "X")
    return ob


def ball(name, radius, at, mat="ball"):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=radius, location=at)
    return _finish(bpy.context.object, name, mat, 0)


def group(name, meshes, at=(0, 0, 0)):
    """Hang the meshes on one empty; moving it moves them."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = at
    bpy.context.view_layer.update()
    for p in meshes:
        m = p.matrix_world.copy()
        p.parent = root
        p.matrix_parent_inverse = root.matrix_world.inverted()
        p.matrix_world = m
    root["parts"] = [p.name for p in meshes]
    return root


def parts(root):
    if root.type == "MESH":
        return [root]
    return [bpy.data.objects[n] for n in root["parts"]]


def barbell(plate=0.225, half=0.6, name="Bar"):
    """A bar with two bumper plates a side; shorter than a real 2.2 m bar, as in the owner's reference: the
    camera can come closer and the figure fills the frame. `plate` 0 leaves the bar bare."""
    meshes = [cylinder("Shaft", BAR_RADIUS, 2 * half - 0.03, 0, "iron")]
    for side in (-1, 1):
        x = lambda d: side * (half + d)
        meshes += [cylinder("Collar", 0.04, 0.03, x(0), "iron"), cylinder("Sleeve", 0.025, 0.3, x(0.15), "iron")]
        if plate:
            meshes += [cylinder("PlateA", plate, 0.05, x(0.05), "rubber", 96),
                       cylinder("PlateB", plate, 0.05, x(0.105), "rubber", 96),
                       cylinder("Hub", 0.06, 0.12, x(0.078), "iron")]
    return group(name, meshes)


PLATES = ((0.085, 0.062, 0.035), (0.117, 0.052, 0.025))  # (distance from the middle, radius, thickness)


def dumbbell(name="Dumbbell"):
    """A round dumbbell; the handle runs along the root's X axis."""
    meshes = [cylinder("Handle", BAR_RADIUS, 0.15, 0, "iron")]
    for side in (-1, 1):
        for x, radius, depth in PLATES:
            meshes.append(cylinder("Weight", radius, depth, side * x, "rubber", 64))
    return group(name, meshes)


def weight_gap(points, root):
    """Smallest distance from `points` (world) to the dumbbell's weights; negative is inside one."""
    inv = root.matrix_world.inverted()
    best = math.inf
    for p in points:
        q = inv @ p
        r = math.hypot(q.y, q.z)
        for x, radius, depth in PLATES:
            along = abs(abs(q.x) - x) - depth / 2
            across = r - radius
            d = max(along, across) if along < 0 and across < 0 else math.hypot(max(along, 0), max(across, 0))
            best = min(best, d)
    return best


def kettlebell(name="Kettlebell", horn=0.085):
    """The handle's middle is the root, along X; the bell hangs along the root's local -Z under horns `horn` long."""
    r = BAR_RADIUS
    meshes = [cylinder("Handle", r, 0.115, 0, "iron"), ball("Bell", 0.1, (0, 0, -0.07 - horn), "rubber")]
    for side in (-1, 1):
        meshes += [tube("Horn", (side * 0.056, 0, 0), (side * 0.07, 0, -horn), r, "iron"),
                   ball("Knee", r * 1.02, (side * 0.056, 0, 0), "iron")]
    meshes.append(cylinder("Foot", 0.055, 0.02, 0, "rubber"))
    meshes[-1].matrix_world = Matrix.Translation((0, 0, -0.162 - horn))
    return group(name, meshes)


def plate(name="Plate", radius=0.19):
    """A weight plate held at its rim: its axle along the root's X axis."""
    meshes = [cylinder("Disc", radius, 0.04, 0, "rubber", 96), cylinder("Hub", 0.045, 0.046, 0, "iron")]
    return group(name, meshes)


PAD = 0.075  # thickness of a bench pad


def bench(angle=0.0, height=0.44, seat=0.36, back=0.86, hinge=0.0, width=0.28, name="Bench"):
    """A bench along Y: the back pad rises `angle` degrees from the hinge at y = `hinge` towards +Y (the head end), the
    seat lies towards -Y. `height` is the top of the seat."""
    a = math.radians(angle)
    top = height - PAD / 2
    long, up = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a)))
    middle = Vector((0, hinge, height)) + long * (back / 2 + 0.01) - up * PAD / 2
    meshes = [block("Seat", (width, seat, PAD), (0, hinge - seat / 2 - 0.005, top)),
              block("BackPad", (width, back, PAD), middle, turn=angle)]
    y0, y1 = hinge - seat * 0.7, hinge + back * (0.72 if angle < 30 else 0.45)
    beam = height - PAD - 0.035
    meshes += [tube("Beam", (0, y0 - 0.03, beam), (0, y1 + 0.03, beam), 0.03),
               tube("LegF", (0, y0, beam), (0, y0, 0.03), 0.028), tube("LegB", (0, y1, beam), (0, y1, 0.03), 0.028),
               tube("FootF", (-0.2, y0, 0.026), (0.2, y0, 0.026), 0.026), tube("FootB", (-0.24, y1, 0.026), (0.24, y1, 0.026), 0.026)]
    if angle > 5:
        reach = Vector((0, hinge, height)) + long * back * 0.6 - up * PAD
        meshes.append(tube("Strut", (0, y1, beam), reach, 0.024))
    return group(name, meshes)


def box(size, at, name="Box"):
    """A plyometric box standing on the floor, its top at size z."""
    return group(name, [block("BoxBody", size, (at[0], at[1], size[2] / 2), "steel", 0.012)])


def rack_bar(height, half=0.62, depth=0.0, name="PullBar"):
    """A fixed bar at `height` on two uprights that stand behind it, out of the figure's way."""
    y = depth
    meshes = [tube("Shaft", (-half, 0, height), (half, 0, height), BAR_RADIUS, "iron")]
    for side in (-1, 1):
        meshes += [tube("Upright", (side * half, y, 0.02), (side * half, y, height + 0.02), 0.028),
                   tube("Foot", (side * half, y - 0.3, 0.026), (side * half, y + 0.3, 0.026), 0.026)]
        if depth:
            meshes.append(tube("Arm", (side * half, 0, height), (side * half, y, height), 0.024))
    return group(name, meshes)


def cable(name="Cable", radius=0.0035, mat="iron"):
    """A unit cylinder to lay between two points with kit.stretch."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=1.0)
    return _finish(bpy.context.object, name, mat, 0)


def tower(at, height=2.1, pulley=None, name="Tower"):
    """A cable column at `at` (x, y) with its pulley at height `pulley`. Returns the root; the cable leaves
    root["exit"]."""
    x, y = at
    pulley = height - 0.08 if pulley is None else pulley
    d = Vector((-x, -y, 0)).normalized() if abs(x) + abs(y) > 0.01 else Vector((0, -1, 0))
    side = Vector((-d.y, d.x, 0))
    meshes = [tube("Post", Vector((x, y, 0.02)) + s * 0.09 * side, Vector((x, y, height)) + s * 0.09 * side, 0.022) for s in (-1, 1)]
    meshes += [tube("Cap", Vector((x, y, height)) - 0.12 * side, Vector((x, y, height)) + 0.12 * side, 0.026),
               tube("Base", Vector((x, y, 0.026)) - 0.26 * side, Vector((x, y, 0.026)) + 0.26 * side, 0.026)]
    stack = block("Stack", (0.13, 0.13, 0.5), (x, y, 0.32), "rubber", 0.008)
    stack.rotation_euler = (0, 0, math.atan2(d.y, d.x))
    exit_ = Vector((x, y, pulley)) + 0.07 * d
    wheel = tube("Pulley", exit_ - 0.012 * side, exit_ + 0.012 * side, 0.036, "iron")
    meshes += [stack, tube("Carriage", Vector((x, y, pulley)) - 0.1 * side, Vector((x, y, pulley)) + 0.1 * side, 0.03), wheel]
    root = group(name, meshes)
    root["exit"] = list(exit_ + Vector((0, 0, -0.036 if pulley > 1.0 else 0.036)))
    return root


def handle(name="Handle", width=0.158):
    """A single cable grip: the bar along X in a stirrup; the cable hooks on at the root's local +Z, 0.11 up."""
    r = BAR_RADIUS
    meshes = [cylinder("Shaft", r, width, 0, "iron")]
    for side in (-1, 1):
        x = side * (width / 2 - 0.004)
        meshes.append(tube("Strap", (x, 0, 0), (x, 0, 0.05), 0.005, "rope"))  # clear of the fingers
        meshes.append(tube("Strap", (x, 0, 0.05), (0, 0, 0.11), 0.005, "rope"))
    return group(name, meshes)


def straight_bar(half=0.24, name="CableBar", hook=0.05):
    """A cable bar along X with its eye at the middle."""
    meshes = [cylinder("Shaft", BAR_RADIUS, 2 * half, 0, "iron"), tube("Eye", (0, 0, 0), (0, 0, hook), 0.008, "iron")]
    return group(name, meshes)
