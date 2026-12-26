import unittest

from mathutils import Matrix, Vector

import contact
import rig as rigs
from scene import bar_at, figure_scene

R = 0.014


class BarOnTheBack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()

    def test_seated_bar_rests_on_skin(self):
        neck = rigs.world(self.rig, "neck_01")
        bar = bar_at(neck + Vector((0, 0.06, -0.035)), R)
        contact.seat_on_skin(bar, self.body, R, Vector((0, 1, 0.35)))
        o = bar.matrix_world.translation
        gap = contact.gap_to_cylinder(contact.body_points(self.body), o, Vector((1, 0, 0)), R, 0.22)
        self.assertGreaterEqual(gap, 0.0)
        self.assertLessEqual(gap, 0.003)

    def test_gap_is_negative_inside_the_body(self):
        chest = rigs.world(self.rig, "spine_03")
        pts, normals = contact.skin(self.body)
        gap = contact.gap_to_cylinder(pts, chest, Vector((1, 0, 0)), R, 0.1, normals)
        self.assertLess(gap, 0.0)
