"""Head and chest close-ups of the saved figure from several angles: -- <out_dir>"""
import math
import sys
import bpy
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath="out/aequiv_athlete.blend")
scene = bpy.context.scene
cam = scene.camera
scene.cycles.samples = 32
scene.render.resolution_x, scene.render.resolution_y = 600, 700
dist = Vector((cam.location.x, cam.location.y, 0)).length
top = 1.93
cam.data.ortho_scale /= 3.6
lights = {o: (o.location.copy(), o.rotation_euler.copy()) for o in scene.objects if o.type == "LIGHT"}
for a in (0, 45, 90, 180):
    r = math.radians(a)
    cam.location = (dist * math.sin(r), -dist * math.cos(r), top - 0.27)
    cam.rotation_euler = (math.radians(90), 0, r)
    for light, (loc, rot) in lights.items():
        light.location = (loc.x * math.cos(r) - loc.y * math.sin(r), loc.x * math.sin(r) + loc.y * math.cos(r), loc.z)
        light.rotation_euler = (rot.x, rot.y, rot.z + r)
    scene.render.filepath = f"{out}/h{a}.png"
    bpy.ops.render.render(write_still=True)
