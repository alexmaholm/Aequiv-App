import unittest

import kit
import natural
from kit import Vector
from scene import figure_scene


class Natural(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()
        cls.P = kit.Poser(cls.rig)

    def said(self, pose):
        self.P.reset()
        pose(self.P)
        self.P.apply()
        for bone in self.rig.pose.bones:
            for channel in ("location", "rotation_quaternion", "rotation_euler"):
                bone.keyframe_insert(channel, frame=1)
        line = natural.describe(self.body, [1])
        self.rig.animation_data_clear()
        return line

    def test_standing_is_natural(self):
        self.assertNotIn("!", self.said(kit.stand))

    def test_forearm_through_the_belly_is_marked(self):
        def pose(P):
            kit.stand(P)
            P.limb("arm", "r", P.hip_middle() + Vector((0.02, 0, 0.12)), Vector((-1, 0.4, 0)))
        self.assertRegex(self.said(pose), r"! \w+_r \d+ mm into (spine|pelvis)")

    def test_hovering_body_is_marked(self):
        def pose(P):
            P.hips((0, 0, 0.17), pitch=-90)
        self.assertRegex(self.said(pose), r"! the body hovers \d+ mm")


if __name__ == "__main__":
    unittest.main()
