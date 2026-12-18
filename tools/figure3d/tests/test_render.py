import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy
from mathutils import Vector

import checks
import motion
import render
import review
import rig as rigs
from scene import figure_scene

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


class Figure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body, cls.rig = figure_scene()

    def test_faceless_head(self):
        """No nose, lips or brow: the face is a smooth dome, the same on both sides."""
        import contact
        pts = contact.body_points(self.body)
        a, b = rigs.world(self.rig, "head"), rigs.world(self.rig, "head", tail=True)
        face = [p for p in pts if a.z + 0.02 < p.z < b.z + 0.04 and abs(p.x) < 0.035 and p.y < a.y - 0.03]
        self.assertGreater(len(face), 50)
        # along the midline, the profile from chin to brow bulges at most 4 mm off a smooth curve
        mid = sorted((p for p in face if abs(p.x) < 0.004), key=lambda p: p.z)
        ys = [p.y for p in mid]
        for i in range(2, len(ys) - 2):
            smooth = (ys[i - 2] + ys[i - 1] + ys[i + 1] + ys[i + 2]) / 4
            self.assertLess(abs(ys[i] - smooth), 0.004, f"bump at z={mid[i].z:.3f}")
        # mirror symmetry
        right = [p for p in face if p.x > 0.01]
        for p in right[::25]:
            m = Vector((-p.x, p.y, p.z))
            self.assertLess(min((q - m).length for q in face), 0.003)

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
