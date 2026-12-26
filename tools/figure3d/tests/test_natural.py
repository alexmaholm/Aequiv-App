import unittest

import kit
import natural
from kit import Vector
from scene import bar_at, figure_scene


class Natural(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()
        cls.P = kit.Poser(cls.rig)

    def said(self, *poses, gear=()):
        for frame, pose in enumerate(poses, 1):
            self.P.reset()
            pose(self.P)
            self.P.apply()
            for bone in self.rig.pose.bones:
                for channel in ("location", "rotation_quaternion", "rotation_euler"):
                    bone.keyframe_insert(channel, frame=frame)
        line = natural.describe(self.body, list(range(1, len(poses) + 1)), gear)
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

    def test_arm_that_flips_over_is_marked(self):
        def hangs(pole):
            def pose(P):
                kit.stand(P)
                P.limb("arm", "l", P.head("upperarm_l") + Vector((0.10, -0.10, -0.50)), Vector(pole))
            return pose
        self.assertNotIn("turns", self.said(hangs((0.3, 1, 0)), hangs((0.6, 1, 0))))
        self.assertRegex(self.said(hangs((0.3, 1, 0)), hangs((-1, 0.2, 0))), r"! upperarm_l turns \d+ degrees")

    def test_hand_over_the_bar_is_marked(self):
        def on(lift):
            def pose(P):
                kit.stand(P)
                for s in "lr":
                    P.hold(s, (kit.SX[s] * 0.25, -0.30, 0.95 + lift), Vector((-kit.SX[s], 0, 0)), Vector((0, 1, 0)))
            return pose
        bar = bar_at((0, -0.30, 0.95))
        self.assertNotIn("hovers", self.said(on(0.0), gear=[bar]))
        self.assertRegex(self.said(on(0.06), gear=[bar]), "! hand_l hovers .* hand_r hovers")

    def test_wrist_bent_sideways_is_marked(self):
        def holds(thumb):
            def pose(P):
                kit.stand(P)
                P.hold("l", P.head("upperarm_l") + Vector((0.05, -0.05, -0.58)), Vector(thumb), Vector((0, 1, 0)))
            return pose
        self.assertNotIn("sideways", self.said(holds((0, -1, 0))))
        self.assertRegex(self.said(holds((0, 0, 1))), r"! hand_l bends \d+ degrees sideways")

    def test_ankle_bent_too_far_is_marked(self):
        def sits(back, lean):
            return lambda P: kit.lower(P, 0.50, back, lean, 0.185, 10)
        self.assertNotIn("ankle", self.said(sits(0.20, 40)))
        self.assertRegex(self.said(sits(-0.05, 0)), r"! the ankle foot_l bends \d+ degrees")


if __name__ == "__main__":
    unittest.main()
