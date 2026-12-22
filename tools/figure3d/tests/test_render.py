import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Vector

import checks
import motion
import render
import review
import rig as rigs
from scene import figure_scene, mpfb_only

MANIFEST = json.loads((Path(__file__).resolve().parents[1] / "clips.json").read_text())


def fake_module(uses, sink=0.0):
    """A motion that stands still, optionally sunk under the floor."""

    def build(entry, ctx):
        pb = ctx.rig.pose.bones["pelvis"]
        m = (ctx.rig.matrix_world @ pb.bone.matrix_local).to_3x3().normalized()
        pb.location = m.inverted() @ Vector((0, 0, -sink))
        for f in (1, 4):
            pb.keyframe_insert("location", frame=f)
        return motion.Clip(frames=4, camera=(Vector((-1, -0.6, 0.15)), 58), contacts=[], anchors=[],
                           muscles=["quads"], uses=list(uses))

    return SimpleNamespace(build=build, USES=list(uses))


class Water(unittest.TestCase):
    def test_lies_over_what_is_under_it_and_behind_what_is_above(self):
        from motions.swim import SURFACE, THICK, water
        eye, spot = np.array((0.0, -3.0, SURFACE + 1.5)), np.array((0.0, 0.16, SURFACE))
        way = (spot - eye) / np.linalg.norm(spot - eye)
        # one row of pixels: nothing, a body 0.2 m behind the surface, a body 0.2 m in front of it, and the air above
        rays = np.array([[way, way, way, (0, 0.98, 0.2)]])
        cover = np.array([[0.0, 1.0, 1.0, 0.0]])
        place = np.array([[(0, 0, 0), spot + 0.2 * way, spot - 0.2 * way, (0, 0, 0)]])
        light = cover[..., None] * np.array((0.6, 0.1, 0.1))
        after, whole = water(0.0, eye, rays, light, cover, cover, place)
        self.assertAlmostEqual(whole[0, 0], THICK, places=2)
        self.assertLess(after[0, 1, 0], light[0, 1, 0])
        self.assertGreater(after[0, 1, 2], light[0, 1, 2])
        np.testing.assert_allclose(after[0, 2], light[0, 2])
        self.assertEqual(whole[0, 3], 0.0)


class Render(unittest.TestCase):
    def test_failed_check_writes_no_clip(self):
        entry = MANIFEST[0]
        with tempfile.TemporaryDirectory() as clips, tempfile.TemporaryDirectory() as out:
            report = render.render_clip(entry, fake_module(["grip"], sink=0.03), Path(clips), Path(out))
            self.assertFalse(report.ok)
            self.assertTrue(any(f.startswith("floor") for f in report.failures))
            self.assertEqual(list(Path(clips).iterdir()), [])
            self.assertTrue((Path(out) / entry["slug"] / "report.json").exists())

    def test_all_using_selects_clips(self):
        mods = {"squat": fake_module(["grip", "barbell"]), "curl": fake_module(["grip", "dumbbell"]),
                "plank": fake_module([])}
        entries = [e for e in MANIFEST if e["pattern"] in mods]
        picked = render.select(entries, all_using="barbell", loader=mods.__getitem__)
        self.assertTrue(picked)
        self.assertEqual({e["pattern"] for e in picked}, {"squat"})
        both = render.select(entries, all_using="grip", loader=mods.__getitem__)
        self.assertEqual({e["pattern"] for e in both}, {"squat", "curl"})

    def test_family_selects_patterns(self):
        picked = render.select(MANIFEST, family=["squat", "lunge"])
        self.assertEqual({e["pattern"] for e in picked}, {"squat", "lunge"})

    def test_review_label_lists_exercises(self):
        entry = next(e for e in MANIFEST if e["pattern"] == "squat" and len(e["exercises"]) > 1)
        text = review.label(entry)
        self.assertIn(entry["slug"], text)
        for ex in entry["exercises"]:
            self.assertIn(ex["name"], text)


@mpfb_only
class Figure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()

    def test_head_is_a_smooth_symmetric_egg_with_nothing_left_over(self):
        """A plain mannequin head on the head bone; no ears, nose or lips from the old head show."""
        import figure
        head = bpy.data.objects["Head"]
        self.assertEqual(head.parent_bone, "head")
        dg = bpy.context.evaluated_depsgraph_get()
        ev = head.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        for p in pts[::40]:  # mirror symmetry
            m = Vector((-p.x, p.y, p.z))
            self.assertLess(min((q - m).length for q in pts), 0.003)
        mid = sorted((p for p in pts if abs(p.x) < 0.004 and p.y < -0.03 and p.z > 1.56), key=lambda p: p.z)
        ys = [p.y for p in mid]
        self.assertGreater(len(ys), 8)
        for i in range(2, len(ys) - 2):  # smooth: the soft nose swell is 16 mm, a real nose would be 25+
            self.assertLess(abs(ys[i] - (ys[i - 2] + ys[i - 1] + ys[i + 1] + ys[i + 2]) / 4), 0.01)
        gb = self.body.vertex_groups["body"].index
        left = [v.co.copy() for v in self.body.data.vertices if v.co.z > 1.545 and abs(v.co.x) > 0.07
                and not figure.inside_head(v.co)
                and any(g.group == gb and g.weight > 0.0 for g in v.groups)]
        self.assertEqual(left, [], "no ears or other bits of the old head stick out of the egg")

    def test_anatomy_relief_is_symmetric_and_stays_under_the_shorts(self):
        """Muscles rise and grooves sink, the same on both sides, and nothing pokes through the shorts."""
        import anatomy
        import figure
        import numpy as np
        rig = bpy.data.objects["Rig"]
        hem, top = figure.shorts_span(rig)
        h = anatomy.relief(self.body, rig, flat=lambda p: (p[:, 2] > hem) & (p[:, 2] < top), size=512)
        self.assertGreater(h.max(), 0.004)
        self.assertLess(h.min(), -0.002)
        self.assertGreater(self.body.modifiers["Relief"].strength, 0.005)
        p = np.array([v.co for v in self.body.data.vertices])
        under = (p[:, 2] > hem) & (p[:, 2] < top)
        self.assertTrue(under.any())
        # the map is a function of position, so mirrored points must get the same relief
        pts = np.array([[0.06, -0.12, 1.2], [-0.06, -0.12, 1.2], [0.2, 0.0, 0.5], [-0.2, 0.0, 0.5]])
        nrm = np.array([[0, -1, 0], [0, -1, 0], [0, 1, 0], [0, 1, 0]], float)
        t = anatomy.torso(pts, nrm)
        self.assertAlmostEqual(t[0], t[1], places=6)

    def test_camera_frames_the_body(self):
        import stage
        from bpy_extras.object_utils import world_to_camera_view
        cam = stage.fit_camera(Vector((-1, -0.6, 0.15)), 58, [self.body], frames=[1])
        sc = bpy.context.scene
        xs, ys = [], []
        for c in self.body.bound_box:
            v = world_to_camera_view(sc, cam, self.body.matrix_world @ Vector(c))
            xs.append(v.x)
            ys.append(v.y)
        self.assertGreaterEqual(min(xs + ys), 0.0)
        self.assertLessEqual(max(xs + ys), 1.0)
        self.assertGreater(max(ys) - min(ys), 0.8, "the figure fills the frame")

    def test_work_mask_twice_keeps_one_attribute(self):
        """The renderer sets a mask after setup(); the material must read the one that is set."""
        import figure
        import muscles
        self.assertIsNotNone(self.body.data.attributes.get("work_d"))
        figure.work_mask(self.body, muscles.masks(self.rig, ["quads"]))
        names = [a.name for a in self.body.data.attributes if a.name.startswith("work_d")]
        self.assertEqual(names, ["work_d"])
        self.assertGreater(max(v.value for v in self.body.data.attributes["work_d"].data), 0.0)
