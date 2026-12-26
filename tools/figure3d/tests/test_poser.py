import json
import math
import unittest

import bpy
from mathutils import Vector

import contact
import figure
import hands
import keys
import kit
import poser
from scene import figure_scene


@unittest.skipUnless(figure.FIGURE == "agg84", "poses the approved figure")
class Posing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()
        figure.show_skin(True)
        cls.P = poser.Poser(cls.rig)

    def setUp(self):
        self.P.reset()

    def skin(self):
        self.P.apply()
        bpy.context.view_layer.update()
        return contact.skin(self.body)[0]

    def test_reach_hits_the_target_and_keeps_the_bone_lengths(self):
        for side, x in (("l", 1), ("r", -1)):
            goal = Vector((x * 0.30, -0.35, 1.45))
            self.P.arm(side, goal, Vector((x, 0.3, -1)))
            self.assertLess((self.P.head(f"hand_{side}") - goal).length, 1e-4)
            upper = (self.P.head(f"lowerarm_{side}") - self.P.head(f"upperarm_{side}")).length
            self.assertAlmostEqual(upper, self.P.length[f"upperarm_{side}"], places=4)

    def test_the_roll_bone_leaves_the_approved_stance_alone(self):
        before = self.skin()
        for side in "lr":
            self.P.free_roll(side)
        self.assertLess(max((a - b).length for a, b in zip(before, self.skin())), 1e-4)

    def test_a_turned_elbow_does_not_turn_the_shoulder(self):
        """Hands up by the shoulders as under a bar: the arm rolls, its upper end does not."""
        for side, x in (("l", 1), ("r", -1)):
            a = self.P.head(f"upperarm_{side}")
            self.P.arm(side, a + Vector((x * 0.13, 0.10, 0.03)), Vector((x * 0.35, 0.55, -1)), blade=(4, -10))
            arm, free = (self.P.M[f"{n}_{side}"].to_quaternion() for n in ("upperarm", "upperarm_roll"))
            self.assertGreater(math.degrees(arm.rotation_difference(free).angle), 45)
            self.assertLess((self.P.head(f"upperarm_roll_{side}") - self.P.head(f"upperarm_{side}")).length, 1e-5)

    def test_a_raised_arm_turns_the_shoulder_with_it(self):
        for side, x in (("l", 1), ("r", -1)):
            self.P.arm(side, Vector((x * 0.25, -0.05, 2.0)), Vector((x, 0.2, 0)))
            arm, free = (self.P.M[f"{n}_{side}"].to_quaternion() for n in ("upperarm", "upperarm_roll"))
            self.assertLess(math.degrees(arm.rotation_difference(free).angle), 0.5)

    def test_an_arm_with_give_slows_down_before_it_is_straight(self):
        long, got = self.P.length["upperarm_l"] + self.P.length["lowerarm_l"], []
        self.P.give = 0.018
        for d in (long - 0.10, long, long + 0.10):
            self.P.reset()
            a = self.P.head("upperarm_l")
            self.P.arm("l", a + Vector((0, -d, 0)), Vector((1, 0, -0.5)), blade=(0, 0))
            got.append((self.P.head("hand_l") - a).length)
        self.P.give = 0.0
        self.assertAlmostEqual(got[0], long - 0.10, places=3)
        self.assertLess(got[1], long - 0.01)
        self.assertTrue(got[1] < got[2] < long)

    def test_a_planted_hand_stands_on_its_spot(self):
        keys.body(self.P, (0, 0.17, 0.46), 84)
        for side, x in (("l", 1), ("r", -1)):
            keys.arm(self.P, side, 10, 40, 20)
            keys.plant(self.P, side, 1.0, (0.24, -0.35, 0.04))
            self.assertLess((self.P.head(f"hand_{side}") - Vector((x * 0.24, -0.35, 0.04))).length, 1e-3)

    def test_a_blended_hand_goes_from_one_pose_to_the_other(self):
        poses = json.loads(hands.STORE.read_text())
        for w, name in ((0.0, "loose"), (1.0, "flat")):
            hands.blend(self.P, "loose", "flat", w)
            off = max(abs(self.P.fingers[b][i][j] - m[i][j]) for b, m in poses[name].items() for i in range(3) for j in range(3))
            self.assertLess(off, 1e-4)
        hands.use(self.P, "grip")

    def test_a_repetition_starts_and_ends_in_the_same_place(self):
        curve = kit.reps()
        self.assertAlmostEqual(curve[0][0], 0.0)
        self.assertLess(abs(curve[-1][0] - curve[0][0]), 0.02)
        self.assertAlmostEqual(max(s for s, _ in curve), 1.0, places=3)

    def test_a_joint_that_flips_stops_the_clip(self):
        from mathutils import Quaternion
        still = [{"lowerarm_l": Quaternion((0, 0, 1), math.radians(2 * abs(i - 5)))} for i in range(10)]
        kit.steady(still)
        flipped = [*still[:4], {"lowerarm_l": Quaternion((0, 0, 1), math.radians(100))}, *still[5:]]
        with self.assertRaisesRegex(ValueError, "jerk: lowerarm_l"):
            kit.steady(flipped)
