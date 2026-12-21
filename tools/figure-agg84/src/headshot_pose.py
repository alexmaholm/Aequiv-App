"""The reference pictures' pose (ref/mal_a.png, mal_b.png, mal_c.png): arms hanging close to the body, shoulders a little lower than in the A-pose,
and drawn back: in the A-pose they sit about 3 cm forward of the reference's, so the shoulder looked pushed forward."""
import math

ARMS_OUT, SHOULDERS_UP, SHOULDERS_BACK = 7.0, -1.0, 14.0    # degrees


def arms_down(build_figure):
    """On the saved front pose; build_figure is passed in because it can only be imported inside Blender."""
    import bpy
    from mathutils import Matrix
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        build_figure.rotate_about_y(f"mixamorig:{side}Shoulder", -sign * SHOULDERS_UP)
        pb = rig.pose.bones[f"mixamorig:{side}Shoulder"]
        at = Matrix.Translation(pb.head)
        pb.matrix = at @ Matrix.Rotation(math.radians(sign * SHOULDERS_BACK), 4, "Z") @ at.inverted() @ pb.matrix      # about the inner end, so the outer end swings back
        bpy.context.view_layer.update()
    build_figure.drop_arms(ARMS_OUT)
