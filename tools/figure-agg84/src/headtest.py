"""Try a head in a minute: build it on out/stage_prehead.blend (made by STAGE_ONLY=1 build_figure.py) with plain clay.
Run: Blender -b -P headtest.py -- <out.blend>, then HS_BLEND=<out.blend> Blender -b -P headshot_target.py -- <dir>"""
import os
import pickle
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import faceless

shape = pickle.load(open("out/stage_shape.pkl", "rb"))
bpy.ops.wm.open_mainfile(filepath="out/stage_prehead.blend")
body = bpy.data.objects["AequivAthlete.body"]
faceless.build_head(body, shape)
mat = bpy.data.materials.new("ClayBody")
mat.use_nodes = True
mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.575, 0.547, 0.497, 1)
body.data.materials.clear()
body.data.materials.append(mat)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[-1]))
