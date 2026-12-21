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


def render_settings(frames: int, out: str, samples=16, engine="cycles"):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE" if engine == "eevee" else "CYCLES"
    cy = sc.cycles
    cy.samples = samples
    cy.use_adaptive_sampling = True
    sc.render.use_persistent_data = True  # keep the scene on the GPU between frames: about 2x faster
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
    bg.inputs[1].default_value = 0.12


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
    area_light("Key", (-2.2, -3.0, 4.2), center, 300, 2.6)  # high and in front, so the shadow pools
    # under the figure and the front reads in soft shading, as in the owner's reference
    fill = area_light("Fill", (2.8, -2.4, 1.4), center, 60, 3.0)  # low fill: the form reads in clear shading
    rim = area_light("Rim", (1.2, 3.0, 2.6), center, 70, 1.2, (0.78, 0.86, 1.0))
    for ob in (fill, rim):  # only the key casts a shadow, the soft one under the figure
        ob.data.use_shadow = False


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


def _corners(objs):
    """Enough real points of the objects to frame them by (their boxes stick out and waste the picture)."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in objs:
        if ob.type != "MESH":
            continue
        ev = ob.evaluated_get(dg)
        vs = ev.data.vertices
        out += [ev.matrix_world @ vs[i].co for i in range(0, len(vs), max(1, len(vs) // 1500))]
    return out


def fit_camera(direction, lens, objs, frames, margin=0.06):
    """A camera looking along -direction at the objects, as close as it can be while everything in
    `objs` stays inside the frame (with `margin` of the frame to spare) in every one of `frames`."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    keep = sc.frame_current
    pts = []
    for f in frames:
        sc.frame_set(f)
        pts += _corners(objs)
    sc.frame_set(keep)
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    target = (lo + hi) / 2
    d = Vector(direction).normalized()
    cam = camera(target + 4 * d, target, lens)
    near, far = 0.5, 30.0
    for _ in range(30):
        mid = (near + far) / 2
        cam.location = target + mid * d
        bpy.context.view_layer.update()
        vs = [world_to_camera_view(sc, cam, p) for p in pts]
        inside = all(margin <= v.x <= 1 - margin and margin <= v.y <= 1 - margin and v.z > 0 for v in vs)
        if inside:
            far = mid
        else:
            near = mid
    for _ in range(3):  # the picture's middle on the middle of what it shows, then as close as that allows
        cam.location = target + far * d
        bpy.context.view_layer.update()
        vs = [world_to_camera_view(sc, cam, p) for p in pts]
        x = (min(v.x for v in vs) + max(v.x for v in vs)) / 2 - 0.5
        y = (min(v.y for v in vs) + max(v.y for v in vs)) / 2 - 0.5
        span = max(max(v.x for v in vs) - min(v.x for v in vs), max(v.y for v in vs) - min(v.y for v in vs))
        width = far * cam.data.sensor_width / lens
        target = target + cam.matrix_world.to_3x3() @ Vector((x * width, y * width, 0))
        far *= span / (1 - 2 * margin)
    cam.location = target + far * d
    bpy.context.view_layer.update()
    return cam
