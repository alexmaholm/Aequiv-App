"""Try the muscle volumes in a minute on the checkpoint without them: Blender -b -P platetest.py -- <in.blend> <out.blend>"""
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms
import plates

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
body = bpy.data.objects["AequivAthlete.body"]
arms.thicken(body, body.find_armature())
plates.build(body, body.find_armature())
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst))
