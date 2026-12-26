"""Shared test scene: the figure and a bar the hands can hold."""
import math
import unittest

import bpy
from mathutils import Matrix, Vector

import figure
import rig as rigs


def figure_scene():
    body, rig, effort = figure.setup(frames=1, out="/tmp/figure3d-test")
    return body, rig


mpfb_only = unittest.skipUnless(figure.FIGURE == "mpfb", "the earlier MPFB figure: run with FIGURE3D_FIGURE=mpfb")


def bar_at(loc, radius=0.014, length=1.3):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=length)
    bar = bpy.context.object
    bar.name = "TestBar"
    bar.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(90), 4, "Y")
    rigs.update()
    return bar
