"""Render the saved figure from several angles: -- <out_dir> [angles...]"""
import math
import sys
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
out, angles = args[0], [int(a) for a in args[1:]] or [0, 45, 90, 180]
bpy.ops.wm.open_mainfile(filepath="out/aequiv_athlete.blend")
scene = bpy.context.scene
cam = scene.camera
scene.cycles.samples = 32
scene.render.resolution_x, scene.render.resolution_y = 600, 800
rig = next(o for o in scene.objects if o.type == "ARMATURE")
base = cam.location.copy()
dist = Vector((base.x, base.y, 0)).length
for a in angles:
    r = math.radians(a)
    cam.location = (dist * math.sin(r), -dist * math.cos(r), base.z)
    cam.rotation_euler = (math.radians(90), 0, r)
    # Lights turn with the camera so every angle is lit the same way.
    for light in (o for o in scene.objects if o.type == "LIGHT"):
        home = light.get("home") or list(light.location) + list(light.rotation_euler)
        light["home"] = home
        x, y, z = home[:3]
        light.location = (x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r), z)
        light.rotation_euler = (home[3], home[4], home[5] + r)
    scene.render.filepath = f"{out}/a{a}.png"
    bpy.ops.render.render(write_still=True)
