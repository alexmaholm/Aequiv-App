"""Gym equipment built from simple solids. Each builder returns the root object; grips are
cylinders along the root's local X axis unless said otherwise."""
import math

import bpy

import stage

BAR_RADIUS = 0.015  # 30 mm, as a real handle: agg84's fingers close round it as far as the bigger MPFB hand did round 38 mm


def cylinder(name, radius, depth, x, mat, verts=48):
    """A smoothed, bevelled cylinder lying along X, centred at x."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = (0, math.radians(90), 0)
    ob.location = (x, 0, 0)
    bpy.ops.object.shade_smooth()
    bev = ob.modifiers.new("Bevel", "BEVEL")
    bev.width = min(0.006, radius * 0.3)
    bev.segments = 3
    ob.data.materials.append(mat)
    return ob


def barbell():
    """A 20 kg bar with two 20 kg bumper plates a side; the shaft runs along the root's X axis."""
    iron = stage.iron()
    rubber = stage.clay("Plate", (0.05, 0.05, 0.055), 0.55)
    root = bpy.data.objects.new("Bar", None)
    bpy.context.collection.objects.link(root)
    parts = [cylinder("Shaft", BAR_RADIUS, 1.17, 0, iron)]  # shorter than a real 2.2 m bar, as in the
    for side in (-1, 1):  # owner's reference: the camera can come closer and the figure fills the frame
        parts.append(cylinder("Collar", 0.04, 0.03, side * 0.6, iron))
        parts.append(cylinder("Sleeve", 0.025, 0.3, side * 0.75, iron))
        parts.append(cylinder("PlateA", 0.225, 0.06, side * 0.66, rubber, 96))
        parts.append(cylinder("PlateB", 0.225, 0.06, side * 0.725, rubber, 96))
        parts.append(cylinder("Hub", 0.06, 0.13, side * 0.69, iron))
    for p in parts:
        p.parent = root
    root["parts"] = [p.name for p in parts]
    return root


def parts(root):
    return [bpy.data.objects[n] for n in root["parts"]]


PLATES = ((0.085, 0.062, 0.035), (0.117, 0.052, 0.025))  # (distance from the middle, radius, thickness)


def dumbbell(name="Dumbbell"):
    """A hex-style dumbbell; the handle runs along the root's X axis."""
    iron = stage.iron()
    rubber = stage.clay("Plate", (0.05, 0.05, 0.055), 0.55)
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    parts = [cylinder("Handle", BAR_RADIUS, 0.15, 0, iron)]
    for side in (-1, 1):
        for x, radius, depth in PLATES:
            parts.append(cylinder("Weight", radius, depth, side * x, rubber, 64))
    for p in parts:
        p.parent = root
    root["parts"] = [p.name for p in parts]
    return root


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
