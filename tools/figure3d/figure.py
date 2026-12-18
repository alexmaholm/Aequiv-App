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
    faceless(body, rig)
    for m in body.modifiers:
        if m.type == "ARMATURE":
            m.use_deform_preserve_volume = True  # shoulders keep their volume when the arm lifts
    sub = body.modifiers.new("Smooth", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    return body, rig


def _bake_shape(body):
    """Bake the build sliders (MPFB's shape keys) into the mesh and drop the keys, so the face can be
    rebuilt with plain mesh edits. Returns the vertex positions."""
    import numpy as np

    keys = body.data.shape_keys.key_blocks
    n = len(keys[0].data)
    flat = np.empty(n * 3)
    keys[0].data.foreach_get("co", flat)
    base = flat.reshape(n, 3).copy()
    mix = base.copy()
    for k in keys[1:]:
        if k.value:
            k.data.foreach_get("co", flat)
            mix += k.value * (flat.reshape(n, 3) - base)
    body.shape_key_clear()
    body.data.vertices.foreach_set("co", mix.reshape(-1))
    body.data.update()
    return mix


def _ramp(e0, e1, x):
    import numpy as np

    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


class _FaceFrame:
    """Angles round a point inside the skull, and a smooth surface fitted to the face in them."""

    def __init__(self, pos):
        import numpy as np

        mid = (np.abs(pos[:, 0]) < 0.004) & (pos[:, 2] > 1.4)
        nose = pos[np.argmin(np.where(mid, pos[:, 1], 9))]  # the face's frontmost point
        self.c = np.array([0.0, nose[1] + 0.11, nose[2] + 0.03])
        u, v, r = self.angles(pos)
        near = (r < 0.15) & (np.abs(u) < 1.2) & (np.abs(v) < 1.0) & (pos[:, 1] < self.c[1])
        use = near.copy()
        for _ in range(3):  # fit, drop what sticks out (nose, lips, brow), fit again
            self.coef = np.linalg.lstsq(self.design(u[use], v[use]), r[use], rcond=None)[0]
            use = near & (r - self.radius(u, v) < 0.002)
        self.near = near

    def angles(self, pos):
        import numpy as np

        rel = pos - self.c
        r = np.linalg.norm(rel, axis=1)
        return np.arctan2(rel[:, 0], -rel[:, 1]), np.arctan2(rel[:, 2], np.hypot(rel[:, 0], rel[:, 1])), r

    @staticmethod
    def design(u, v):  # every term up to fourth order in the two angles
        import numpy as np

        return np.stack([u ** i * v ** j for i in range(5) for j in range(5 - i)], 1)

    def radius(self, u, v):
        return self.design(u, v) @ self.coef

    def weight(self, u, v):
        """1 on the face, fading out into the jaw, the forehead and the sides of the head."""
        import numpy as np

        return _ramp(-1.0, -0.55, v) * _ramp(0.8, 0.3, v) * _ramp(1.25, 0.45, np.abs(u))

    def openings(self, u, v):
        """The eyes and the mouth."""
        import numpy as np

        eyes = (np.abs(u) < 0.6) & (v > -0.2) & (v < 0.4)
        mouth = (np.abs(u) < 0.4) & (v > -0.78) & (v < -0.4)
        return eyes | mouth


def faceless(body, rig):
    """Turn the face into a plain smooth front, like a sculptor's mannequin: no eyes, nose, mouth or
    brow. The eye sockets and the inside of the lips are cut away and the openings closed; then
    every face vertex moves along the ray from a point inside the skull onto a smooth surface fitted
    to the face (so nothing folds), fading into the untouched forehead, jaw, ears and skull."""
    import bmesh
    import numpy as np

    pos = _bake_shape(body)
    frame = _FaceFrame(pos)
    u, v, r = frame.angles(pos)
    body_gi = body.vertex_groups["body"].index
    me = body.data
    normals = np.array([vx.normal[:] for vx in me.vertices])
    inward = np.einsum("ij,ij->i", normals, pos - frame.c) < 0
    deep = r < frame.radius(u, v) - 0.004
    in_body = np.array([any(g.group == body_gi for g in vx.groups) for vx in me.vertices])
    cut = frame.near & frame.openings(u, v) & (inward | deep) & in_body

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(cut)[0]], context="VERTS")
    rim = [e for e in bm.edges if e.is_boundary and all(
        _in_opening(frame, x.co) for x in e.verts)]
    filled = bmesh.ops.holes_fill(bm, edges=rim, sides=0)["faces"]
    bmesh.ops.triangulate(bm, faces=filled)
    bm.to_mesh(me)
    bm.free()
    me.update()

    n = len(me.vertices)
    flat = np.empty(n * 3)
    me.vertices.foreach_get("co", flat)
    pos = flat.reshape(n, 3)
    u, v, r = frame.angles(pos)
    w = frame.weight(u, v) * (pos[:, 1] < frame.c[1]) * (r < 0.15)
    d = frame.radius(u, v) - r
    d = np.where(d > 0, d * frame.openings(u, v), d)  # fill only where the openings were; else press in
    rel = pos - frame.c
    pos = frame.c + rel * ((r + w * d) / r)[:, None]
    me.vertices.foreach_set("co", pos.reshape(-1))
    me.update()


def _in_opening(frame, co):
    import numpy as np

    p = np.array([co[:]])
    u, v, r = frame.angles(p)
    return bool(frame.openings(u, v)[0] and r[0] < 0.15 and p[0, 1] < frame.c[1])


def work_mask(body, muscles):
    """Per vertex, how far inside a working muscle it lies (metres; negative outside) and how deep
    a groove between two heads it sits in. Distances interpolate smoothly across a face, so the
    material cuts a crisp, smooth edge at zero instead of the mesh's stair steps."""
    dist = body.data.attributes.new("work_d", "FLOAT", "POINT")
    groove = body.data.attributes.new("work_g", "FLOAT", "POINT")
    for v in body.data.vertices:
        d, g = max((f(v.co, v.normal) for f in muscles), key=lambda x: x[0]) if muscles else (-1.0, 0.0)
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


