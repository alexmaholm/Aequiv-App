import math
import unittest

from mathutils import Vector

import grip
import rig as rigs
from scene import bar_at, figure_scene, mpfb_only

R = 0.014


@mpfb_only
class GripOnBackSquatBar(unittest.TestCase):
    """Hands on a bar behind the neck, as in a back squat: the case the owner flagged."""

    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()
        neck = rigs.world(cls.rig, "neck_01")
        cls.origin = neck + Vector((0, 0.09, -0.03))
        cls.bar = bar_at(cls.origin, R)
        cls.axis = Vector((1, 0, 0))
        cls.angles = {}
        for side, sx in (("l", 1), ("r", -1)):
            at = cls.origin + Vector((sx * 0.36, 0, 0))
            grip.hold(cls.rig, side, cls.origin, cls.axis, R, palm_w=Vector((0, -1, 0)),
                      along_w=Vector((0, 0, 1)), at=at, elbow_want=Vector((sx * 0.4, 0.5, -1)))
            cls.angles[side] = grip.last_angles

    def test_fingers_close_round_a_bar(self):
        for side in ("l", "r"):
            for finger in grip.FINGERS + ("thumb",):
                for i in (1, 2, 3):
                    name = f"{finger}_0{i}_{side}"
                    h, t = rigs.world(self.rig, name), rigs.world(self.rig, name, tail=True)
                    for k in (0.35, 0.7, 1.0):
                        d = grip.dist_to_axis(h.lerp(t, k), self.origin, self.axis)
                        self.assertGreaterEqual(d, R + grip.SKIN - 0.002, f"{name} sinks into the bar")

    def test_fingers_touch_the_bar(self):
        for side in ("l", "r"):
            for finger in grip.FINGERS:
                tip = rigs.world(self.rig, f"{finger}_03_{side}", tail=True)
                self.assertLess(grip.dist_to_axis(tip, self.origin, self.axis), R + grip.SKIN + 0.012,
                                f"{finger}_{side} curls in the air")

    def test_thumb_meets_index(self):
        for side in ("l", "r"):
            tip = rigs.world(self.rig, f"thumb_03_{side}", tail=True)
            self.assertLess((tip - rigs.world(self.rig, f"index_03_{side}")).length, 0.035)  # beside the index tip; THUMB_CLEAR keeps it out of the finger

    def test_thumb_does_not_pass_through_a_finger(self):
        for side in ("l", "r"):
            self.assertGreater(grip.thumb_gap(self.rig, side)[0], 2 * grip.SKIN, f"thumb_{side}")

    def test_no_broken_finger(self):
        for side in ("l", "r"):
            for finger in grip.FINGERS:
                a = self.angles[side][finger]
                self.assertLessEqual(abs(a[1] - a[2]), 60, f"{finger}_{side} {a}")
                self.assertLessEqual(max(abs(x) for x in a[:3]), 105, f"{finger}_{side} {a}")
