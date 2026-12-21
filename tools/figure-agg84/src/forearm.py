"""Shorten both forearms in mesh and rig; MPFB's length target barely moves them."""
import bpy
from mathutils import Vector


def shorten_forearms(obj, armature, factor):
    """Scale the elbow-to-wrist distance by `factor`; hands move with the wrist, unchanged."""
    to_mesh = obj.matrix_world.inverted() @ armature.matrix_world
    shifts = {}
    bone_ids = {g.index for g in obj.vertex_groups if g.name in armature.data.bones}
    for side in ("Left", "Right"):
        bone = armature.data.bones[f"mixamorig:{side}ForeArm"]
        elbow, wrist = to_mesh @ bone.head_local, to_mesh @ armature.data.bones[f"mixamorig:{side}Hand"].head_local
        axis = (wrist - elbow).normalized()
        length = (wrist - elbow).length
        ids = {g.index for g in obj.vertex_groups
               if g.name == f"mixamorig:{side}ForeArm" or g.name.startswith(f"mixamorig:{side}Hand")}
        for v in obj.data.vertices:
            # The armature normalises weights, so take the share of the bone weights, not their raw sum.
            total = sum(g.weight for g in v.groups if g.group in bone_ids)
            weight = sum(g.weight for g in v.groups if g.group in ids) / total if total else 0.0
            if weight:
                along = min(max((v.co - elbow).dot(axis), 0.0), length)
                v.co -= axis * (along * (1.0 - factor) * weight)
        shifts[side] = -(armature.data.bones[bone.name].tail_local - bone.head_local) * (1.0 - factor)
    obj.data.update()

    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    for side, shift in shifts.items():
        fore = armature.data.edit_bones[f"mixamorig:{side}ForeArm"]
        hand = armature.data.edit_bones[f"mixamorig:{side}Hand"]
        moved = [hand, *hand.children_recursive]
        for b in moved:
            b.use_connect = False
        for b in moved:
            b.head, b.tail = b.head + shift, b.tail + shift
        fore.tail = fore.tail + shift
    bpy.ops.object.mode_set(mode="OBJECT")
