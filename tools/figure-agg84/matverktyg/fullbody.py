"""Whole-figure pictures: -- <out_dir>. f<angle>.png: orthographic, arms down, 0/40/90/180 (as hs_yaw but the whole body).
app.png: the app clip's camera (tools/figure3d: perspective 58 mm lens, from (-1, -0.6, 0.15) of the figure), 720x720, figure 75 % of the frame height as in squat--base--none."""
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")
import build_figure
import headshot_pose
import look

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=os.environ.get("HS_BLEND", "out/aequiv_athlete.blend"))
scene = bpy.context.scene
cam = scene.camera
scene.cycles.samples = 32
look.apply(bpy.data.materials["ClayBody"])
lamps = [(o, Matrix.LocRotScale(o.location, o.rotation_euler, None)) for o in look.light(scene)]
headshot_pose.arms_down(build_figure)
bpy.context.view_layer.update()
body = bpy.data.objects["AequivAthlete.body"]
ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
me = ev.to_mesh()
pts = [body.matrix_world @ me.vertices[k].co for k in range(0, len(me.vertices), 40)]
ev.to_mesh_clear()
zlo, zhi = min(p.z for p in pts), max(p.z for p in pts)
print(f"FIGURE height {zhi - zlo:.3f} m")
dist = Vector((cam.location.x, cam.location.y, 0)).length
mid = (zlo + zhi) / 2

def place(angle, loc, rot):
    spin = Matrix.Rotation(math.radians(angle), 4, "Z")
    cam.location, cam.rotation_euler = loc, rot
    for lamp, where in lamps:
        lamp.matrix_world = spin @ where

scene.render.resolution_x, scene.render.resolution_y = 600, 900
cam.data.type = "ORTHO"
cam.data.ortho_scale = (zhi - zlo) * 1.08 * 900 / 900
for angle in (0, 40, 90, 180):
    spin = Matrix.Rotation(math.radians(angle), 4, "Z")
    place(angle, spin @ Vector((0, -dist, mid)), (math.radians(90), 0, math.radians(angle)))
    scene.render.filepath = f"{out}/f{angle}.png"
    bpy.ops.render.render(write_still=True)

d = Vector((-1.0, -0.6, 0.15)).normalized()                        # tools/figure3d's three-quarter clip camera
angle = math.degrees(math.atan2(-d.x, -d.y)) * -1.0
cam.data.type, cam.data.lens = "PERSP", 58
scene.render.resolution_x = scene.render.resolution_y = 720
target = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) / 2, (min(p.y for p in pts) + max(p.y for p in pts)) / 2, mid))
near, far = 0.5, 30.0
for _ in range(40):                                                 # the distance where the figure fills 75 % of the height
    r = (near + far) / 2
    cam.location = target + r * d
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    ys = [world_to_camera_view(scene, cam, p).y for p in pts]
    if max(ys) - min(ys) > 0.75:
        near = r
    else:
        far = r
place(angle, cam.location.copy(), cam.rotation_euler.copy())
bpy.context.view_layer.update()
ys = [world_to_camera_view(scene, cam, p).y for p in pts]
print(f"APP view yaw {angle:.1f} deg, figure spans {max(ys) - min(ys):.3f} of the frame height")
scene.render.filepath = f"{out}/app.png"
bpy.ops.render.render(write_still=True)
