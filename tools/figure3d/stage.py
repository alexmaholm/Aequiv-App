"""Studio, light, camera and materials for the 3D exercise clips.

Light from the upper left (as the 2D figure), a cool rim light, transparent background so the clip
can sit on the app's light or dark card.
"""
import math

import bpy
import numpy as np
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


def _view(sc, cam, pts):
    """bpy_extras' world_to_camera_view for a whole array of points: x and y in the picture 0..1, and the depth."""
    m = np.array(cam.matrix_world.normalized().inverted())
    at = pts @ m[:3, :3].T + m[:3, 3]
    z = -at[:, 2]
    f = [v / -v.z for v in cam.data.view_frame(scene=sc)[:3]]  # the picture's corners at depth 1
    return np.stack([(at[:, 0] / z - f[2].x) / (f[1].x - f[2].x), (at[:, 1] / z - f[1].y) / (f[0].y - f[1].y), z], 1)


def fit_camera(direction, lens, objs, frames, margin=0.06):
    """A camera looking along -direction at the objects, as close as it can be while everything in
    `objs` stays inside the frame (with `margin` of the frame to spare) in every one of `frames`."""
    sc = bpy.context.scene
    keep = sc.frame_current
    pts = []
    for f in frames:
        sc.frame_set(f)
        pts += _corners(objs)
    sc.frame_set(keep)
    pts = np.array(pts)
    target = Vector((pts.min(0) + pts.max(0)) / 2)
    d = Vector(direction).normalized()
    cam = camera(target + 4 * d, target, lens)
    near, far = 0.5, 30.0
    for _ in range(30):
        mid = (near + far) / 2
        cam.location = target + mid * d
        bpy.context.view_layer.update()
        vs = _view(sc, cam, pts)
        if vs[:, :2].min() >= margin and vs[:, :2].max() <= 1 - margin and vs[:, 2].min() > 0:
            far = mid
        else:
            near = mid
    for _ in range(3):  # the picture's middle on the middle of what it shows, then as close as that allows
        cam.location = target + far * d
        bpy.context.view_layer.update()
        vs = _view(sc, cam, pts)[:, :2]
        least, most = vs.min(0), vs.max(0)
        x, y = ((least + most) / 2 - 0.5).tolist()
        span = float((most - least).max())
        width = far * cam.data.sensor_width / lens
        target = target + cam.matrix_world.to_3x3() @ Vector((x * width, y * width, 0))
        far *= span / (1 - 2 * margin)
    cam.location = target + far * d
    bpy.context.view_layer.update()
    return cam
