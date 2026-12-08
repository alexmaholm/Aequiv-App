"""The MPFB figure with the game-engine rig, a clay material, and the per-vertex 'work' mask that the
material lights up in coral (the mask shapes live in muscles.py)."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).parent))
import stage  # noqa: E402
import muscles as muscles_mod  # noqa: E402

from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # noqa: E402

CORAL = (0.80, 0.11, 0.07)
CLAY = (0.47, 0.47, 0.49)


def build_human():
    macros = {
        "gender": 1.0,
        "age": 0.5,
        "muscle": 1.0,
        "weight": 0.42,
        "proportions": 0.75,
        "height": 0.55,
        "cupsize": 0.5,
        "firmness": 0.5,
        "race": {"asian": 0.33, "caucasian": 0.34, "african": 0.33},
    }
    body = HumanService.create_human(scale=0.1, macro_detail_dict=macros)
    body.name = "Body"
    rig = HumanService.add_builtin_rig(body, "game_engine")
    rig.name = "Rig"
    for m in body.modifiers:
        if m.type == "ARMATURE":
            m.use_deform_preserve_volume = True  # shoulders keep their volume when the arm lifts
    sub = body.modifiers.new("Smooth", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    return body, rig


def work_mask(body, muscles):
    """Per vertex, how far inside a working muscle it lies (metres; negative outside) and how deep
    a groove between two heads it sits in. Distances interpolate smoothly across a face, so the
    material cuts a crisp, smooth edge at zero instead of the mesh's stair steps."""
    dist = body.data.attributes.new("work_d", "FLOAT", "POINT")
    groove = body.data.attributes.new("work_g", "FLOAT", "POINT")
    for v in body.data.vertices:
        d, g = max((f(v.co, v.normal) for f in muscles), key=lambda x: x[0])
        dist.data[v.index].value = d
        groove.data[v.index].value = g


def body_material(body):
    m = stage.clay("Skin", CLAY)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    dist = nt.nodes.new("ShaderNodeAttribute")
    dist.attribute_name = "work_d"
    edge = nt.nodes.new("ShaderNodeMapRange")
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value = -0.003
    edge.inputs["From Max"].default_value = 0.003
    nt.links.new(dist.outputs["Fac"], edge.inputs["Value"])
    groove = nt.nodes.new("ShaderNodeAttribute")
    groove.attribute_name = "work_g"
    ungroove = nt.nodes.new("ShaderNodeMath")
    ungroove.operation = "SUBTRACT"
    ungroove.inputs[0].default_value = 1.0
    nt.links.new(groove.outputs["Fac"], ungroove.inputs[1])
    mask = nt.nodes.new("ShaderNodeMath")
    mask.operation = "MULTIPLY"
    nt.links.new(edge.outputs["Result"], mask.inputs[0])
    nt.links.new(ungroove.outputs[0], mask.inputs[1])
    effort = nt.nodes.new("ShaderNodeValue")
    effort.name = "Effort"
    effort.outputs[0].default_value = 0.0
    amount = nt.nodes.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    nt.links.new(mask.outputs[0], amount.inputs[0])
    nt.links.new(effort.outputs[0], amount.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*CLAY, 1)
    mix.inputs["B"].default_value = (*CORAL, 1)
    nt.links.new(amount.outputs[0], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    glow = nt.nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY"
    glow.inputs[1].default_value = 0.35
    nt.links.new(amount.outputs[0], glow.inputs[0])
    p.inputs["Emission Color"].default_value = (*CORAL, 1)
    nt.links.new(glow.outputs[0], p.inputs["Emission Strength"])
    body.data.materials.clear()
    body.data.materials.append(m)
    return effort


def setup(frames, out, muscles=("quads", "glutes"), engine="cycles"):
    stage.clear_scene()
    body, rig = build_human()
    work_mask(body, muscles_mod.masks(rig, muscles))
    effort = body_material(body)
    stage.render_settings(frames, out, engine=engine)
    stage.lights(center=(0, 0, 0.9))
    stage.shadow_catcher()
    return body, rig, effort


