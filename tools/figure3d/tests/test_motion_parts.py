import math
import unittest

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import bands
import checks
import keys


class Track(unittest.TestCase):
    def test_passes_its_keys_and_loops(self):
        at = keys.track({0: 1.0, 0.3: 5.0, 0.7: -2.0})
        for t, v in ((0, 1.0), (0.3, 5.0), (0.7, -2.0), (1.0, 1.0)):
            self.assertAlmostEqual(at(t), v, 6)
        self.assertAlmostEqual(at(0.999999), at(0.0), 3)

    def test_holds_still_between_equal_keys_and_never_overshoots(self):
        at = keys.track({0: 0.0, 0.2: 0.0, 0.5: 1.0, 0.6: 1.0})
        values = [at(i / 200) for i in range(200)]
        self.assertGreaterEqual(min(values), -1e-9)
        self.assertLessEqual(max(values), 1 + 1e-9)
        self.assertAlmostEqual(at(0.1), 0.0, 9)
        self.assertAlmostEqual(at(0.55), 1.0, 9)

    def test_timed_keys_are_in_seconds_of_the_round(self):
        at = keys.timed(2.0, {"up": {0: 0.0, 1.0: 5.0}, "still": 3.0})
        self.assertEqual({n: round(v, 6) for n, v in at(0.5).items()}, {"up": 5.0, "still": 3.0})

    def test_a_thrown_body_follows_a_parabola(self):
        fly = keys.flight(0.2, 0.6, 0.3, 1.0)
        self.assertAlmostEqual(fly[0.2], 1.0)
        self.assertAlmostEqual(fly[0.4], 1.3)
        self.assertAlmostEqual(fly[0.3], 1.0 + 0.3 * 0.75)


class Band(unittest.TestCase):
    def test_outline_goes_round_every_point(self):
        points = [Vector((math.cos(a) * 0.05, math.sin(a) * 0.08, 0)) for a in range(12)]
        e1, e2 = Vector((1, 0, 0)), Vector((0, 1, 0))
        far, line = bands.outline(points, e1, e2)
        n = len(far)
        for i in range(n):
            way = (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
            self.assertGreater(far[i], max(p.x * way[0] + p.y * way[1] for p in points))
        self.assertLess(max(math.hypot(*p) for p in line), 0.095)

    def test_strip_reaches_from_end_to_end(self):
        a, b = Vector((0.1, 0.2, 0.3)), Vector((-0.4, 0.1, 0.9))
        m = bands.strip(a, b, Vector((0, 1, 0)))
        self.assertLess((m @ Vector((-0.5, 0, 0)) - a).length, 1e-5)
        self.assertLess((m @ Vector((0.5, 0, 0)) - b).length, 1e-5)


class Outside(unittest.TestCase):
    def test_beside_the_edge_of_a_thin_band_is_outside(self):
        bpy.ops.mesh.primitive_cube_add(size=1)
        ob = bpy.context.object
        ob.scale = (0.5, 0.002, 0.03)
        bpy.ops.object.transform_apply(scale=True)
        tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
        self.assertFalse(checks.outside(tree, Vector((0.1, 0.0002, 0.003))))
        for p in ((0.0, 0.0, 0.0152), (0.0, 0.0011, 0.0), (0.26, 0.0, 0.0)):
            self.assertTrue(checks.outside(tree, Vector(p)), p)
        bpy.data.objects.remove(ob)


if __name__ == "__main__":
    unittest.main()
