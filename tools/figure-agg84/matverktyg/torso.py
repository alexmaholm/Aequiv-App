"""Head and chest pictures in the reference's own pose, light and angles: -- <out_dir>
The reference stands with the arms down. In the three-quarter view the body is turned 40 degrees and the head looks at the camera."""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")
import build_figure
import headshot_pose
import look

HEAD_TURN = {40: (("Neck", 9.0), ("Head", 13.0)), 80: (("Neck", -4.0), ("Head", -6.0)), 75: (("Neck", -6.0), ("Head", -9.0))}      # view angle: how far the neck and head turn back towards the camera
CROWN = 1.934

out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=os.environ.get("HS_BLEND", "out/aequiv_athlete.blend"))
scene = bpy.context.scene
cam = scene.camera
scene.cycles.samples = 32
scene.render.resolution_x, scene.render.resolution_y = 600, 700
dist = Vector((cam.location.x, cam.location.y, 0)).length
cam.data.ortho_scale /= 3.6 / 1.06 / 1.9
look.apply(bpy.data.materials["ClayBody"])
lamps = [(o, Matrix.LocRotScale(o.location, o.rotation_euler, None)) for o in look.light(scene)]
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
headshot_pose.arms_down(build_figure)
straight = {b: rig.pose.bones[f"mixamorig:{b}"].matrix_basis.copy() for b in ("Neck", "Head")}

for angle in [int(x) for x in os.environ.get("HS_ANGLES", "40,90,180").split(",")]:
    for bone, matrix in straight.items():
        rig.pose.bones[f"mixamorig:{bone}"].matrix_basis = matrix
    bpy.context.view_layer.update()
    for bone, degrees in HEAD_TURN.get(angle, ()):
        pb = rig.pose.bones[f"mixamorig:{bone}"]
        at = Matrix.Translation(pb.head)
        pb.matrix = at @ Matrix.Rotation(math.radians(degrees), 4, "Z") @ at.inverted() @ pb.matrix
        bpy.context.view_layer.update()
    spin = Matrix.Rotation(math.radians(angle), 4, "Z")
    cam.location = spin @ Vector((0, -dist, CROWN - 0.274 - 0.30))
    cam.rotation_euler = (math.radians(90), 0, math.radians(angle))
    for lamp, place in lamps:
        lamp.matrix_world = spin @ place
    scene.render.filepath = f"{out}/t{angle}.png"
    bpy.ops.render.render(write_still=True)
