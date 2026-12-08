"""Studio, light, camera and materials for the 3D exercise clips.

Light from the upper left (as the 2D figure), a cool rim light, transparent background so the clip
can sit on the app's light or dark card.
"""
import math

import bpy
from mathutils import Vector

FPS = 30
SIZE = 720


def clear_scene():
    # Not read_factory_settings: that would also switch off the MPFB add-on.
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def render_settings(frames: int, out: str, samples=32, engine="cycles"):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE" if engine == "eevee" else "CYCLES"
    cy = sc.cycles
    cy.samples = samples
    cy.use_denoising = True
    cy.device = "GPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.render.resolution_x = SIZE
    sc.render.resolution_y = SIZE
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = frames
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = out
    sc.view_settings.view_transform = "AgX" if "AgX" in [
        v.identifier for v in sc.view_settings.bl_rna.properties["view_transform"].enum_items
    ] else "Filmic"
    sc.view_settings.look = "None"
    ee = sc.eevee
    for attr, val in (
        ("taa_render_samples", 64),
        ("use_raytracing", True),
        ("use_shadows", True),
        ("use_gtao", True),
    ):
        if hasattr(ee, attr):
            setattr(ee, attr, val)
    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.42, 0.44, 0.48, 1)
    bg.inputs[1].default_value = 0.2


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    direction = Vector(target) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


def lights(center=(0, 0, 1.0)):
    area_light("Key", (-2.6, -2.4, 3.4), center, 320, 2.2)
    area_light("Fill", (2.8, -2.0, 1.4), center, 60, 3.0)
    area_light("Rim", (1.2, 3.0, 2.6), center, 260, 1.2, (0.78, 0.86, 1.0))


def shadow_catcher(size=40):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    plane = bpy.context.object
    plane.name = "Floor"
    plane.is_shadow_catcher = True
    if hasattr(plane, "is_holdout"):
        plane.is_holdout = False
    return plane


def camera(loc, target, lens=50):
    data = bpy.data.cameras.new("Cam")
    data.lens = lens
    ob = bpy.data.objects.new("Cam", data)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def clay(name="Clay", color=(0.62, 0.62, 0.64), rough=0.62):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    if "Subsurface Weight" in p.inputs:
        p.inputs["Subsurface Weight"].default_value = 0.08
        p.inputs["Subsurface Radius"].default_value = (0.4, 0.25, 0.2)
    return m


def iron(name="Iron"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.09, 0.09, 0.1, 1)
    p.inputs["Metallic"].default_value = 0.85
    p.inputs["Roughness"].default_value = 0.32
    return m


def deg(x):
    return math.radians(x)
