"""probe.py -- <blend> <out.npz>: per vertex, plates coordinates (saved front pose) and pixel positions in the hs_yaw views 0/40/80"""
import math
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")
import build_figure
import headshot_pose
import project

blend, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
cam = scene.camera
scene.render.resolution_x, scene.render.resolution_y = 600, 700
dist = Vector((cam.location.x, cam.location.y, 0)).length
cam.data.ortho_scale /= 3.6 / 1.06
body = bpy.data.objects["AequivAthlete.body"]
p0, n0 = project._posed(body)
res = {"plates": np.array(p0), "nor0": np.array(n0)}
headshot_pose.arms_down(build_figure)
bpy.context.view_layer.update()
p1, n1 = project._posed(body)
res["hs"] = np.array(p1)
n1 = np.array(n1)
for angle in (0, 40, 80):
    spin = Matrix.Rotation(math.radians(angle), 4, "Z")
    cam.location = spin @ Vector((0, -dist, 1.934 - 0.274))
    cam.rotation_euler = (math.radians(90), 0, math.radians(angle))
    bpy.context.view_layer.update()
    uv = np.array([tuple(world_to_camera_view(scene, cam, p)) for p in p1])
    toward = np.array(cam.matrix_world.to_3x3().col[2])
    res[f"px{angle}"] = np.stack([uv[:, 0] * 600, (1 - uv[:, 1]) * 700], 1)
    res[f"face{angle}"] = n1 @ toward
    res[f"depth{angle}"] = uv[:, 2]
np.savez(out, **res)
print("PROBE ok", len(p1))
