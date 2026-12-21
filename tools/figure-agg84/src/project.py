"""Lay the local shading of the reference photos onto the body (muscle definition as albedo).

The renders share the references' 896x1200 framing, so a posed vertex's camera coordinate
is also its UV in the reference. Front photo covers front-facing skin, side photo adds arms and legs.
"""
import os

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

import measure as m

REF = "/Users/alexholm/Developer/aequiv/assets/figure-reference/ref-{}.jpg"
RADIUS = 16           # px: detail smaller than this is muscle relief, larger is studio lighting
SHORTS_ROWS = (500, 700)
SHORTS_DARK = 0.56    # display luminance below this (inside SHORTS_ROWS) is cloth, not skin
CLOTH_RADIUS = 28     # px: the briefs' folds and bulge are broader than skin relief
SIDE_RADIUS = 40      # px: the side photo only feeds the legs, whose knee and calf shading is broader than muscle relief
NECK_ROW = 270        # above this is face and neck, which we do not copy


def _box(a, r):
    for axis in (0, 1):
        pad = [(r + 1, r) if i == axis else (0, 0) for i in range(2)]
        c = np.cumsum(np.pad(a, pad, mode="edge"), axis=axis)
        n = a.shape[axis]
        a = (np.take(c, range(2 * r + 1, n + 2 * r + 1), axis) - np.take(c, range(n), axis)) / (2 * r + 1)
    return a


def detail_image(view, cloth=False):
    """Ratio luminance / local mean inside the skin, 1.0 elsewhere, as a linear-light multiplier."""
    img = m.load(REF.format(view))
    skin = m.ref_mask(img).copy()
    rgb = img[..., :3].astype(np.float64)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
    if lum.max() > 1.5:
        lum /= 255.0
    y0, y1 = SHORTS_ROWS
    if cloth:   # the briefs instead of the skin: only the dark cloth between the shorts rows
        keep = np.zeros_like(skin)
        keep[y0:y1] = skin[y0:y1] & (lum[y0:y1] <= SHORTS_DARK)
        skin = keep
    else:
        skin[y0:y1] &= lum[y0:y1] > SHORTS_DARK
    skin[:NECK_ROW] = False
    skin = _box(skin.astype(np.float64), 4) > 0.99  # erode: silhouette edges would bleed background
    w = skin.astype(np.float64)
    radius = CLOTH_RADIUS if cloth else SIDE_RADIUS if view == "side" else RADIUS
    mean = _box(lum * w, radius) / np.maximum(_box(w, radius), 1e-6)
    ratio = np.where(skin, lum / np.maximum(mean, 1e-3), 1.0)
    ratio = np.clip(_box(ratio, 1), 0.7 if view == "side" else 0.8, 1.15) ** 2.2
    h, wd = ratio.shape
    out = bpy.data.images.new(f"detail_{view}{'_cloth' if cloth else ''}", wd, h, float_buffer=True)
    out.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, wd, 4), np.float32)
    rgba[..., :3] = ratio[::-1, :, None]
    out.pixels.foreach_set(rgba.ravel())
    out.pack()
    return out


def _posed(obj):
    """World positions and normals with shape keys and armature, in base-mesh vertex order."""
    hidden = [md for md in obj.modifiers if md.type in ("MASK", "SUBSURF", "SOLIDIFY") and md.show_viewport]
    for md in hidden:
        md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    assert len(me.vertices) == len(obj.data.vertices), "modifier changed the vertex order"
    mw = obj.matrix_world
    pos = [mw @ v.co for v in me.vertices]
    nor = [(mw.to_3x3() @ v.normal).normalized() for v in me.vertices]
    ev.to_mesh_clear()
    for md in hidden:
        md.show_viewport = True
    return pos, nor


def project(obj, cam, view):
    """With the pose and camera for `view` already set: store UVs and facing weights."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    pos, nor = _posed(obj)
    uv = [world_to_camera_view(scene, cam, p) for p in pos]
    toward = cam.matrix_world.to_3x3().col[2]
    facing = np.clip((np.array([n.dot(toward) for n in nor]) - 0.15) / 0.55, 0.0, 1.0)
    if view == "side":  # the hanging arm hides the flank in the photo, and our arm never lines up with it, so only legs use it
        leg_ids = {g.index for g in obj.vertex_groups if "Leg" in g.name}
        part = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in leg_ids))
                         for v in obj.data.vertices])
        facing = np.abs(np.array([n.dot(toward) for n in nor]))
        facing = np.clip((facing - 0.35) / 0.5, 0.0, 1.0) * part
    else:  # arm lengths differ from the photo, so copy its arm shading only faintly
        ids = {g.index for g in obj.vertex_groups if "Arm" in g.name}
        arm = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in ids)) for v in obj.data.vertices])
        facing = facing * (1.0 - 0.3 * arm)
    layer = obj.data.uv_layers.new(name=f"proj_{view}", do_init=False)
    loops = np.zeros(len(obj.data.loops), np.int32)
    obj.data.loops.foreach_get("vertex_index", loops)
    layer.uv.foreach_set("vector", np.array([(uv[i].x, uv[i].y) for i in loops], np.float32).ravel())
    attr = obj.data.attributes.new(f"w_{view}", "FLOAT", "POINT")
    attr.data.foreach_set("value", facing.astype(np.float32))


def apply(mat, strength, views=("front", "side"), cloth=False):
    """Multiply the clay colour by the projected detail; the side view fills where the front is weak."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links

    def math(op, a, b):
        nd = nodes.new("ShaderNodeMath")
        nd.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                nd.inputs[i].default_value = v
            else:
                links.new(v, nd.inputs[i])
        return nd.outputs[0]

    terms, weights = [], []
    for view in views:
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = f"proj_{view}"
        tex = nodes.new("ShaderNodeTexImage")
        tex.image, tex.extension = detail_image(view, cloth), "EXTEND"
        links.new(uv.outputs["UV"], tex.inputs["Vector"])
        attr = nodes.new("ShaderNodeAttribute")
        attr.attribute_name = f"w_{view}"
        w = attr.outputs["Fac"]
        if weights:
            w = math("MULTIPLY", w, math("SUBTRACT", 1.0, weights[0]))
        weights.append(w)
        terms.append(math("MULTIPLY", math("SUBTRACT", tex.outputs["Color"], 1.0), w))
    factor = math("ADD", 1.0, math("MULTIPLY", (math("ADD", *terms) if len(terms) > 1 else terms[0]), strength))
    bsdf = nodes["Principled BSDF"]
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    scale.inputs[0].default_value = tuple(bsdf.inputs["Base Color"].default_value)[:3]
    links.new(factor, scale.inputs["Scale"])
    links.new(scale.outputs[0], bsdf.inputs["Base Color"])
