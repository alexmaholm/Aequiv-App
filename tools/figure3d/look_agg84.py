"""Copy of ~/Developer/ai-media/aequiv-figure/look.py, the look of the approved agg84 renders. The figure's look, measured from the user's reference pictures (ref/mal_a.png, mal_b.png): bright edges, a darker middle and a thin cold rim.
Everything follows the shape, so a soft jaw line reads clearly without carving it into the mesh."""
import math

import bpy
from mathutils import Vector

SHADE, REACH = 1.9, 0.06              # how strongly creases darken, and from how far away (metres) surfaces shade each other
EDGE, EDGE_WIDTH = 0.50, 2.0          # broad brightening towards the outline; solved by least squares against the reference, like LAMPS
RIM, RIM_WIDTH = 1.6, 14.0            # the thin line on the outline itself; higher width number = thinner line
RIM_COLOUR = (0.78, 0.82, 1.0, 1.0)
COLOUR = 0.10                         # how much of the clay's brown is kept; the style is neutral grey
GRAIN, GRAIN_SIZE = 0.10, 260.0       # fine skin grain: bump strength and noise scale
# name: (place in metres with the camera straight in front, watts, size)
LAMPS = {"Top": ((0, -0.9, 4.2), 28, 1.6), "SideL": ((-2.8, -0.2, 2.2), 24, 1.6), "SideR": ((2.8, -0.2, 2.2), 24, 1.6)}


def _math(nt, operation, a, b):
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = operation
    for socket, value in zip(node.inputs, (a, b)):
        if isinstance(value, (int, float)):
            socket.default_value = value
        else:
            nt.links.new(value, socket)
    return node.outputs[0]


def apply(mat):
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    base = bsdf.inputs["Base Color"]
    bsdf.inputs["Roughness"].default_value = 0.5

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = REACH
    dark = _math(nt, "POWER", ao.outputs["AO"], SHADE)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    a, b = mix.inputs[6], mix.inputs[7]
    if base.links:
        nt.links.new(base.links[0].from_socket, a)
    else:
        a.default_value = base.default_value
    nt.links.new(dark, b)
    grey = nt.nodes.new("ShaderNodeHueSaturation")
    grey.inputs["Saturation"].default_value = COLOUR
    nt.links.new(mix.outputs[2], grey.inputs["Color"])
    nt.links.new(grey.outputs["Color"], base)

    facing = nt.nodes.new("ShaderNodeLayerWeight").outputs["Facing"]
    edge = _math(nt, "MULTIPLY", _math(nt, "POWER", facing, EDGE_WIDTH), EDGE)
    rim = _math(nt, "MULTIPLY", _math(nt, "POWER", facing, RIM_WIDTH), RIM)
    bsdf.inputs["Emission Color"].default_value = RIM_COLOUR
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "ADD", edge, rim), dark), bsdf.inputs["Emission Strength"])      # no glow down in a fold, such as the armpit

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = GRAIN_SIZE
    place = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(place.outputs["Object"], noise.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = GRAIN, 0.001
    nt.links.new(noise.outputs[0], bump.inputs["Height"])
    normal = bsdf.inputs["Normal"]
    if normal.links:
        nt.links.new(normal.links[0].from_socket, bump.inputs["Normal"])
    nt.links.new(bump.outputs["Normal"], normal)


def light(scene):
    """Swap the studio lamps for the reference's light. Returns the new lamps, placed for a camera straight in front."""
    for old in [o for o in scene.objects if o.type == "LIGHT"]:
        bpy.data.objects.remove(old)
    for node in scene.world.node_tree.nodes:
        if node.type == "BACKGROUND":
            node.inputs[1].default_value = 0.0
    scene.view_settings.view_transform, scene.view_settings.exposure = "Standard", 0.0
    lamps = []
    for name, (place, watts, size) in LAMPS.items():
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size = watts, size
        lamp = bpy.data.objects.new(name, data)
        scene.collection.objects.link(lamp)
        lamp.location = place
        lamp.rotation_euler = (Vector((0, 0, 1.6)) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
        lamps.append(lamp)
    return lamps
