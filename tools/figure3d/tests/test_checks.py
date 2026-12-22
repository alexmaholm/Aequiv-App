import math
import unittest

import bpy
from mathutils import Vector

import checks
import rig as rigs
from scene import bar_at, figure_scene


def clear_anim(rig):
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    rigs.update()


def key_pelvis(rig, frame, loc):
    pb = rig.pose.bones["pelvis"]
    pb.location = loc
    pb.keyframe_insert("location", frame=frame)


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 10

    def setUp(self):
        clear_anim(self.rig)

    def run_checks(self, **kw):
        return checks.run_checks(self.body, self.rig, range(1, 11), step=9, **kw)

    def kinds(self, report):
        return {f.split(":")[0] for f in report.failures}

    def test_clean_pose_passes(self):
        r = self.run_checks(anchors=[checks.Anchor("foot_l"), checks.Anchor("foot_r")])
        self.assertTrue(r.ok, r.failures)

    def world_offset(self, pb_name, world_vec):
        """A location in the pelvis bone's own axes that moves it by `world_vec` in the world."""
        pb = self.rig.pose.bones[pb_name]
        m = (self.rig.matrix_world @ pb.bone.matrix_local).to_3x3().normalized()
        return m.inverted() @ world_vec

    def test_body_under_the_floor_fails(self):
        down = self.world_offset("pelvis", Vector((0, 0, -0.02)))
        key_pelvis(self.rig, 1, down)
        key_pelvis(self.rig, 10, down)
        self.assertIn("floor", self.kinds(self.run_checks()))

    def test_bar_inside_the_back_fails(self):
        bar = bar_at(rigs.world(self.rig, "spine_03"), 0.014)
        try:
            r = self.run_checks(contacts=[checks.Contact("bar", "cylinder", bar, 0.014, 0.1)])
            self.assertIn("contact", self.kinds(r))
            self.assertTrue(any(f.startswith("contact:bar") for f in r.failures))
        finally:
            bpy.data.objects.remove(bar, do_unlink=True)

    def test_thin_bar_through_the_thighs_fails(self):
        """No point of the skin lies inside it: only the bar's own edges can tell."""
        bar = bar_at(rigs.world(self.rig, "thigh_l").lerp(rigs.world(self.rig, "calf_l"), 0.4) * Vector((0, 1, 1)), 0.012)
        bar.name = "Shaft"
        try:
            r = self.run_checks(solids=[bar])
            self.assertTrue(any(f.startswith("pierce:Shaft") for f in r.failures), r.failures)
        finally:
            bpy.data.objects.remove(bar, do_unlink=True)

    def test_sliding_foot_fails(self):
        key_pelvis(self.rig, 1, (0, 0, 0))
        key_pelvis(self.rig, 10, self.world_offset("pelvis", Vector((0.01, 0, 0))))
        r = self.run_checks(anchors=[checks.Anchor("foot_l")])
        self.assertIn("slide", self.kinds(r))
        self.assertTrue(any(f.startswith("slide:foot_l") for f in r.failures))

    def test_loop_that_jumps_fails(self):
        pb = self.rig.pose.bones["spine_01"]
        pb.rotation_euler = (0, 0, 0)
        pb.keyframe_insert("rotation_euler", frame=1)
        pb.rotation_euler = (math.radians(5), 0, 0)
        pb.keyframe_insert("rotation_euler", frame=10)
        self.assertIn("loop", self.kinds(self.run_checks()))

    def test_arm_through_the_torso_fails(self):
        pb = self.rig.pose.bones["upperarm_l"]
        hand_x = rigs.world(self.rig, "hand_l").x
        best = None
        for sign in (1, -1):  # whichever turn swings the arm in across the body
            rigs.rotate_about_head(pb, sign * math.radians(70), "Y")
            x = rigs.world(self.rig, "hand_l").x
            if best is None or x < best[0]:
                best = (x, sign)
            rigs.rotate_about_head(pb, -sign * math.radians(70), "Y")
        rigs.rotate_about_head(pb, best[1] * math.radians(70), "Y")
        self.assertLess(rigs.world(self.rig, "hand_l").x, hand_x)
        pb.keyframe_insert("rotation_euler", frame=1)
        pb.keyframe_insert("rotation_euler", frame=10)
        self.assertIn("self", self.kinds(self.run_checks()))
        self.assertNotIn("self", self.kinds(self.run_checks(allow_touch=[("arm", "torso")])))

    def test_bones_map_to_body_regions(self):
        self.assertEqual(checks.region("thigh_l"), "leg_l")
        self.assertEqual(checks.region("index_02_r"), "arm_r")
        self.assertEqual(checks.region("spine_02"), "torso")
