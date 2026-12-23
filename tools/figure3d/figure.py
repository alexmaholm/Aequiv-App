"""The MPFB figure with the game-engine rig, a clay material, and the per-vertex 'work' mask that the
material lights up in coral (the mask shapes live in muscles.py)."""
import math
import os
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import contact  # noqa: E402
import stage  # noqa: E402
import muscles as muscles_mod  # noqa: E402
import muscles_agg84  # noqa: E402
import anatomy  # noqa: E402
import look_agg84  # noqa: E402

CORAL = (0.62, 0.012, 0.006)  # renders as the owner's red coral: AgX washes (0.80, 0.11, 0.07) out to salmon
CLAY = (0.27, 0.27, 0.28)  # the owner's reference: a mid grey figure


ATHLETE = (  # a trained build with a natural, not exaggerated, V-shape (the owner's call)
    ("torso", "torso-muscle-pectoral-incr", 0.9),
    ("torso", "torso-muscle-dorsi-incr", 0.6),
    ("torso", "measure-shoulder-dist-incr", 0.5),
    ("stomach", "stomach-tone-incr", 1.0),
    ("arms", "measure-upperarm-circ-incr", 0.4),
    ("arms", "measure-lowerarm-length-decr", 0.5),  # the forearm was longer than the upper arm
    ("hands", "measure-wrist-circ-incr", 0.4),
    ("torso", "measure-underbust-circ-incr", 0.25),  # a heavier build from the ribs down to the knees (owner)
    ("torso", "measure-waist-circ-incr", 0.65),
    ("neck", "measure-neck-circ-incr", 0.4),
    ("legs", "measure-thigh-circ-incr", 0.8),
    ("legs", "measure-knee-circ-incr", 0.5),  # the thigh pinched in above a thin knee
    ("feet", "measure-ankle-circ-incr", 0.6),
    ("torso", "measure-hips-circ-decr", 0.2),  # a little width just above the thighs (the owner's call)
    ("hip", "hip-scale-horiz-decr", 0.15),
) + tuple((folder, f"{side}-{name}", w) for side in "lr" for folder, name, w in (
    ("arms", "upperarm-muscle-incr", 0.4),  # more bunches the biceps into a knob above the straight elbow
    ("arms", "upperarm-shoulder-muscle-incr", 0.5),  # more makes the deltoid a pad over the arm
    ("arms", "upperarm-scale-horiz-incr", 0.0),  # a thick upper arm that carries the shoulder, as in the reference
    ("arms", "upperarm-scale-depth-incr", 0.0),
    ("arms", "lowerarm-muscle-incr", 0.6),
    ("arms", "lowerarm-fat-incr", 0.3),  # the forearm is full from the elbow, tapering to the wrist
    ("arms", "lowerarm-scale-horiz-incr", 0.3),
    ("arms", "lowerarm-scale-depth-incr", 0.3),  # a thick wrist and forearm, as in the reference
    ("hands", "hand-scale-incr", 0.85),  # a full fist round the bar, not a slim hand
    ("hands", "hand-fingers-diameter-incr", 1.0),
    ("legs", "upperleg-muscle-incr", 0.8),
    ("legs", "lowerleg-muscle-incr", 0.35),  # calves between slim and heavy (owner: 0.6 too bulky, 0.15 too thin)
    ("legs", "upperleg-fat-decr", 0.5),  # fuller legs than before, still tight (the owner's call)
    ("legs", "lowerleg-fat-decr", 0.6),
))


def build_human():
    from bl_ext.blender_org.mpfb.services.humanservice import HumanService  # only this earlier figure needs the add-on
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService
    macros = {
        "gender": 1.0,
        "age": 0.5,
        "muscle": 1.0,
        "weight": 0.2,  # lean: MakeHuman shows the muscle definition at low weight
        "proportions": 1.0,
        "height": 0.55,
        "cupsize": 0.5,
        "firmness": 0.5,
        "race": {"asian": 0.33, "caucasian": 0.34, "african": 0.33},
    }
    body = HumanService.create_human(scale=0.1, macro_detail_dict=macros)
    body.name = "Body"
    targets = Path(sys.modules[HumanService.__module__].__file__).parents[1] / "data" / "targets"
    for folder, name, w in ATHLETE:
        TargetService.load_target(body, str(targets / folder / f"{name}.target.gz"), weight=w)
    rig = HumanService.add_builtin_rig(body, "game_engine")
    rig.name = "Rig"
    longer_fingers(rig)
    egg_head(body, rig)
    for m in body.modifiers:
        if m.type == "ARMATURE":
            m.use_deform_preserve_volume = False  # dual quaternions puff the shoulder out over a lowered arm
    smooth_shoulder_weights(body, rig)
    smooth_shoulders(body, rig)
    sub = body.modifiers.new("Smooth", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    for p in body.data.polygons:
        p.use_smooth = True
    return body, rig


SHOULDER_BONES = ("clavicle_l", "clavicle_r", "upperarm_l", "upperarm_r")


WEIGHT_SMOOTH = (3, 0.7, 0.28)  # rounds, strength, metres from the shoulder joint


def smooth_shoulder_weights(body, rig):
    """Blend the skin weights of the chest and the arm near the shoulder with their neighbours, so the skin
    changes over from one bone to the next gradually. A sharp change is what folds into a pit when the arm lifts."""
    import bmesh

    rounds, strength, reach = WEIGHT_SMOOTH
    joints = [rig.data.bones[n].head_local for n in ("upperarm_l", "upperarm_r")]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    deform = bm.verts.layers.deform.active
    region = {v.index: max(0.0, 1.0 - min((v.co - j).length for j in joints) / reach) for v in bm.verts}
    region = {i: k for i, k in region.items() if k > 0}
    for _ in range(rounds):
        new = {}
        for i, k in region.items():
            v = bm.verts[i]
            nbrs = [e.other_vert(v) for e in v.link_edges]
            mixed = {}
            for g in {g for u in nbrs + [v] for g in u[deform].keys()}:
                avg = sum(u[deform].get(g, 0.0) for u in nbrs) / len(nbrs)
                mixed[g] = (1 - strength * k) * v[deform].get(g, 0.0) + strength * k * avg
            new[i] = mixed
        for i, mixed in new.items():
            vert = bm.verts[i]
            for g in list(vert[deform].keys()):
                del vert[deform][g]
            for g, w in mixed.items():
                if w > 1e-4:
                    vert[deform][g] = w
    bm.to_mesh(body.data)
    bm.free()


SHOULDER_REACH = (0.16, 0.32)  # metres from the shoulder joint: fully smoothed inside, not at all beyond, so
# the elbow keeps its shape


def smooth_shoulders(body, rig):
    """Smooth what the skinning does to the shoulder when the arm lifts: the cap folds into a ledge over
    the upper arm. Only the shoulder and upper arm are smoothed, so the hands and grip are untouched."""
    vg = body.vertex_groups.new(name="ShoulderSmooth")
    ids = {body.vertex_groups[n].index for n in SHOULDER_BONES}
    joints = [rig.data.bones[n].head_local for n in ("upperarm_l", "upperarm_r")]
    near, far = SHOULDER_REACH
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in ids)
        d = min((v.co - j).length for j in joints)
        w *= min(1.0, max(0.0, (far - d) / (far - near)))
        if w > 0:
            vg.add([v.index], min(1.0, w), "REPLACE")
    cs = body.modifiers.new("ShoulderSmooth", "CORRECTIVE_SMOOTH")
    cs.vertex_group, cs.factor, cs.iterations = "ShoulderSmooth", 1.0, 120
    arm = next(i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE")
    body.modifiers.move(len(body.modifiers) - 1, arm + 1)
    smooth_ribs(body, arm + 1)
    fill_chest_fold(body, rig, arm + 3)



FOLD_AT = (-0.05, -0.04, -0.08)  # from the shoulder joint, in the rest pose: outwards, forward, down. Where the
# front of the lifted arm folds into the chest (found by projecting the hollow in the clip's picture back onto the mesh)
FOLD_RADIUS = 0.105
FOLD_PUSH = 0.022  # metres, at the centre of the hollow


def fill_chest_fold(body, rig, index):
    """The skin where the chest meets the lifted arm caves into a pit. Smooth it and push it out a little."""
    from mathutils import Vector

    vg = body.vertex_groups.new(name="ChestFold")
    for name in ("upperarm_l", "upperarm_r"):
        head = rig.data.bones[name].head_local
        at = head + Vector((-FOLD_AT[0] if head.x > 0 else FOLD_AT[0], FOLD_AT[1], FOLD_AT[2]))
        for v in body.data.vertices:
            d = (v.co - at).length
            if d < FOLD_RADIUS and v.normal.y < -0.2:
                vg.add([v.index], 1.0 - d / FOLD_RADIUS, "REPLACE")
    sm = body.modifiers.new("ChestFold", "SMOOTH")
    sm.vertex_group, sm.factor, sm.iterations = "ChestFold", 1.0, 120
    body.modifiers.move(len(body.modifiers) - 1, index)
    push = body.modifiers.new("ChestPush", "DISPLACE")  # no texture: the whole weight pushes out along the normal
    push.vertex_group, push.direction, push.strength, push.mid_level = "ChestFold", "NORMAL", FOLD_PUSH * 2, 0.5
    body.modifiers.move(len(body.modifiers) - 1, index + 1)
    after = body.modifiers.new("ChestPushSmooth", "SMOOTH")  # evens out the edge the push leaves
    after.vertex_group, after.factor, after.iterations = "ChestFold", 1.0, 80
    body.modifiers.move(len(body.modifiers) - 1, index + 2)


def smooth_ribs(body, index):
    """The lean, muscular build leaves creases over the ribs under the chest. The reference is smooth there."""
    vg = body.vertex_groups.new(name="Ribs")
    for v in body.data.vertices:
        x, y, z = abs(v.co.x), v.co.y, v.co.z
        w = min(1.0, (z - 1.10) / 0.04, (1.29 - z) / 0.03, (x - 0.05) / 0.03, (0.19 - x) / 0.02)
        if w > 0 and v.normal.y < 0.3:
            vg.add([v.index], w, "REPLACE")
    sm = body.modifiers.new("Ribs", "SMOOTH")
    sm.vertex_group, sm.factor, sm.iterations = "Ribs", 0.8, 40
    body.modifiers.move(len(body.modifiers) - 1, index)


LONGER_FINGERS = {"ring": 1.06, "pinky": 1.15}  # so they close over the bar as far as index and middle (the owner's call)


def longer_fingers(rig):
    """Stretch each segment of these fingers along its length. The outer segments ignore the parent's
    scale, so the stretch does not compound or shear them."""
    for finger, k in LONGER_FINGERS.items():
        for side in "lr":
            for i in (1, 2, 3):
                pb = rig.pose.bones[f"{finger}_0{i}_{side}"]
                pb.scale = (1.0, k, 1.0)
                if i > 1:
                    rig.data.bones[pb.name].inherit_scale = "NONE"


def _bake_shape(body):
    """Bake the build sliders (MPFB's shape keys) into the mesh and drop the keys, so the head can be
    edited with plain mesh operations."""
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


# The head: a smooth featureless egg built from cross sections, laid over MPFB's own head. What of the
# old head sticks out of the egg (ears, nose, lips) is cut away; what stays lies inside the egg, so
# nothing is ever left open. Metres, in the rest pose: height z, centre y, half width a, half depth b.
HEAD_SECTIONS = (  # an egg that narrows to the chin, widest at the temples, like a display mannequin
    (1.545, -0.094, 0.024, 0.034),
    (1.552, -0.083, 0.034, 0.053),
    (1.565, -0.0735, 0.044, 0.0685),
    (1.585, -0.0655, 0.055, 0.0805),
    (1.610, -0.060, 0.065, 0.090),
    (1.640, -0.049, 0.074, 0.104),
    (1.670, -0.0445, 0.080, 0.1105),
    (1.700, -0.043, 0.084, 0.112),
    (1.730, -0.041, 0.083, 0.109),
    (1.755, -0.0385, 0.075, 0.1005),
    (1.775, -0.035, 0.060, 0.087),
    (1.789, -0.031, 0.042, 0.067),
    (1.797, -0.028, 0.024, 0.042),
    (1.800, -0.030, 0.0, 0.0),
)
HEAD_AROUND = 64
HEAD_RIDGE = (0.006, 0.024, 1.648, 0.075)  # depth, half width, centre height, half height: the soft
# vertical ridge down the face that splits it into two planes, as on a mannequin
HEAD_PLANES = (1.35, 1.652, 0.085)  # how sharply the face folds back from the ridge, centre height,
# half height: the cross section of the face is a rounded V, not a round arc
HEAD_NOSE = 0.008  # a faint nose on that ridge
HEAD_NOSE_AT = (1.650, 0.014, 0.030)  # height, half width, half height of the nose
HEAD_SINK = 0.97  # where the old head ends up: just under the new surface
HEAD_CUT_FROM = 1.54  # below this the old skin stays (the throat)


def head_section(z):
    """(centre y, half width, half depth) of the head at height z."""
    import numpy as np

    zs, cy, a, b = (np.array(c) for c in zip(*HEAD_SECTIONS))
    return float(np.interp(z, zs, cy)), float(np.interp(z, zs, a)), float(np.interp(z, zs, b))


def _fold(z):
    pk, pz, ph = HEAD_PLANES
    return 1 + (pk - 1) * math.exp(-(((z - pz) / ph) ** 4))


def head_reach(p):
    """How far out p lies, in units of the head's surface at its height: below 1 inside, 1 on the
    smooth egg (the ridge and nose on top of it are left out), None above or below the head."""
    if not HEAD_SECTIONS[0][0] <= p.z <= HEAD_SECTIONS[-1][0]:
        return None
    cy, a, b = head_section(p.z)
    if a <= 0 or b <= 0:
        return None
    u, w = abs(p.x) / a, (p.y - cy) / b
    if w >= 0:
        return math.hypot(u, w)
    k, w = _fold(p.z), -w
    lo, hi = 1e-6, 4.0 * (u + w) + 1.0  # the scale s that puts (u, w) / s on the folded front
    for _ in range(40):
        s = (lo + hi) / 2
        on = max(0.0, 1 - (u / s) ** 2) ** (k / 2) if u < s else 0.0
        lo, hi = (s, hi) if w / s > on else (lo, s)
    return (lo + hi) / 2


def inside_head(p, margin=0.0):
    """True when the world point p lies inside the head egg (grown by `margin`)."""
    r = head_reach(p)
    if r is None:
        return False
    _, a, b = head_section(p.z)
    return r <= 1.0 + margin / min(a, b)


def egg_head(body, rig):
    """Lay a smooth head over MPFB's, sink the old one under it, and attach it to the head bone."""
    import bmesh

    _bake_shape(body)
    gi = {g.name: g.index for g in body.vertex_groups}["head"]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    def weight(v):
        return next((g.weight for g in body.data.vertices[v.index].groups if g.group == gi), 0.0)

    for v in bm.verts:  # the old head sinks under the new one; nothing is cut, so nothing opens
        if v.co.z <= HEAD_CUT_FROM or not (weight(v) > 0.5 or abs(v.co.x) > 0.07):  # x: ear lobes
            continue
        r = head_reach(v.co)
        if r is None or r <= HEAD_SINK:
            continue
        cy, _, _ = head_section(v.co.z)
        f = HEAD_SINK / r
        v.co.x, v.co.y = v.co.x * f, cy + (v.co.y - cy) * f
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()

    hb = bmesh.new()
    rows = []
    for z, cy, a, b in HEAD_SECTIONS:
        row = []
        for k in range(HEAD_AROUND):
            ang = 2 * math.pi * k / HEAD_AROUND
            x, y = a * math.cos(ang), cy + b * math.sin(ang)
            if y < cy:  # fold the face into two planes
                pk, pz, ph = HEAD_PLANES
                k = 1 + (pk - 1) * math.exp(-(((z - pz) / ph) ** 4))
                y = cy - b * abs(math.sin(ang)) ** k
            nz, nw, nh = HEAD_NOSE_AT
            rd, rw, rz, rh = HEAD_RIDGE
            if y < cy:  # the front
                y -= rd * math.exp(-((x / rw) ** 2) - ((z - rz) / rh) ** 4)
                y -= HEAD_NOSE * math.exp(-((x / nw) ** 2) - (((z - nz) / nh) ** 2))
            row.append(hb.verts.new((x, y, z)))
        rows.append(row)
    for lo, hi in zip(rows, rows[1:]):
        for k in range(HEAD_AROUND):
            hb.faces.new((lo[k], lo[(k + 1) % HEAD_AROUND], hi[(k + 1) % HEAD_AROUND], hi[k]))
    hb.faces.new(rows[0][::-1])  # the underside of the chin, which the subdivision rounds off
    bmesh.ops.remove_doubles(hb, verts=list(hb.verts), dist=1e-6)  # the top row collapses to a point
    bmesh.ops.recalc_face_normals(hb, faces=list(hb.faces))
    me = bpy.data.meshes.new("Head")
    hb.to_mesh(me)
    hb.free()
    for pl in me.polygons:
        pl.use_smooth = True
    for name, val in (("work_d", -1.0), ("work_g", 0.0)):  # the head never lights up as a muscle
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", [val] * len(me.vertices))
    head = bpy.data.objects.new("Head", me)
    bpy.context.collection.objects.link(head)
    sub = head.modifiers.new("Smooth", "SUBSURF")
    sub.levels = 2
    sub.render_levels = 2
    mw = head.matrix_world.copy()
    head.parent, head.parent_type, head.parent_bone = rig, "BONE", "head"
    head.matrix_world = mw  # stays where it is; from now on it follows the head bone
    return head


def work_mask(body, muscles):
    """Per vertex, how far inside a working muscle it lies (metres; negative outside) and how deep
    a groove between two heads it sits in. Distances interpolate smoothly across a face, so the
    material cuts a crisp, smooth edge at zero instead of the mesh's stair steps."""
    attrs = body.data.attributes
    dist = attrs.get("work_d") or attrs.new("work_d", "FLOAT", "POINT")  # the material reads these exact names
    groove = attrs.get("work_g") or attrs.new("work_g", "FLOAT", "POINT")
    for v in body.data.vertices:
        d, g = max((f(v.co, v.normal) for f in muscles), key=lambda x: x[0]) if muscles else (-1.0, 0.0)
        dist.data[v.index].value = d
        groove.data[v.index].value = g


def _work_nodes(nt):
    """The coral work mask's nodes: how much coral (0..1), the coral with darker grooves, and the Effort node."""
    dist = nt.nodes.new("ShaderNodeAttribute")
    dist.attribute_name = "work_d"
    edge = nt.nodes.new("ShaderNodeMapRange")
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value = -0.003
    edge.inputs["From Max"].default_value = 0.003
    nt.links.new(dist.outputs["Fac"], edge.inputs["Value"])
    groove = nt.nodes.new("ShaderNodeAttribute")
    groove.attribute_name = "work_g"
    effort = nt.nodes.new("ShaderNodeValue")
    effort.name = "Effort"
    effort.outputs[0].default_value = 0.0
    amount = nt.nodes.new("ShaderNodeMath")
    amount.operation = "MULTIPLY"
    nt.links.new(edge.outputs["Result"], amount.inputs[0])
    nt.links.new(effort.outputs[0], amount.inputs[1])
    shade = nt.nodes.new("ShaderNodeMix")  # a groove between two heads is a darker coral line
    shade.data_type = "RGBA"
    shade.inputs["A"].default_value = (*CORAL, 1)
    shade.inputs["B"].default_value = (*(0.35 * c for c in CORAL), 1)
    nt.links.new(groove.outputs["Fac"], shade.inputs["Factor"])
    return amount.outputs[0], shade.outputs["Result"], effort


def body_material(body):
    m = stage.clay("Skin", CLAY)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    amount, shade, effort = _work_nodes(nt)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*CLAY, 1)
    nt.links.new(shade, mix.inputs["B"])
    nt.links.new(amount, mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], p.inputs["Base Color"])
    glow = nt.nodes.new("ShaderNodeMath")
    glow.operation = "MULTIPLY"
    glow.inputs[1].default_value = 0.08  # more washes out the coral and hides the relief
    nt.links.new(amount, glow.inputs[0])
    nt.links.new(shade, p.inputs["Emission Color"])
    nt.links.new(glow.outputs[0], p.inputs["Emission Strength"])
    p.inputs["Specular IOR Level"].default_value = 0.2  # a stronger sheen puts a pale spot in the muscle
    body.data.materials.clear()
    body.data.materials.append(m)
    return effort


SHORTS = (0.022, 0.022, 0.025)  # dark grey cloth, as dark as the reference after AgX
SHORTS_LEG = 0.42  # how far down the thigh the hem sits, hip 0 to knee 1
SHORTS_THICK = 0.009  # thick enough that the thigh skin never comes through at the bottom
GROIN_ROUNDS = 40
ARM_GROUPS = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")


def shorts_span(rig):
    """Heights of the hem and the waistband in the rest pose."""
    bones = rig.data.bones
    top = bones["spine_01"].head_local.z - 0.01  # just under the navel, on the hip bones
    hem = bones["thigh_l"].head_local.z + SHORTS_LEG * (bones["calf_l"].head_local.z - bones["thigh_l"].head_local.z)
    return hem, top


SILHOUETTE = (0.85, -0.52)  # screen-right in the 3/4 front clip camera, on the floor plane
HIP_FILL = {1: 0.012, -1: 0.036}  # push-out per screen edge; the near (screen-left) hollow is the deep one


def fill_hip_hollow(verts, hip_z):
    """Push the cloth out at hip-joint height along both edges the clip camera sees, so the outline runs
    straight from the waist to the thigh with no dent."""
    verts = list(verts)
    mid = sum(v.co.y for v in verts) / len(verts)
    for sign in (1, -1):
        dx, dy = sign * SILHOUETTE[0], sign * SILHOUETTE[1]
        out = [v.co.x * dx + (v.co.y - mid) * dy for v in verts]
        wide = max(u for v, u in zip(verts, out) if abs(v.co.z - hip_z) < 0.03)
        for v, u in zip(verts, out):
            push = HIP_FILL[sign] * muscles_mod.bump(v.co.z, hip_z, 0.055) * min(1.0, max(0.0, u / wide)) ** 3
            v.co.x += dx * push
            v.co.y += dy * push


def fill_groin_crease(verts, hip_z):
    """Cloth spans the creases from the crotch up to the hips instead of sinking into them. Only ever moves a
    point outwards, so the skin cannot come through."""
    region = [(v, muscles_mod.bump(v.co.z, hip_z - 0.02, 0.08) * muscles_mod.bump(v.co.x, 0.0, 0.11))
              for v in verts if v.normal.y < -0.2]
    region = [(v, k) for v, k in region if k > 0.01]
    for _ in range(GROIN_ROUNDS):
        moves = []
        for v, k in region:
            near = [e.other_vert(v).co for e in v.link_edges]
            step = sum(near, v.co * 0) / len(near) - v.co
            if step.dot(v.normal) > 0:
                moves.append((v, step * k))
        for v, step in moves:
            v.co += step


def shorts(body, rig):
    """Fitted dark shorts as in the owner's reference: a copy of the body's skin from the navel to the
    hem, thickened outwards. It carries the body's own weights, so it moves exactly with the skin."""
    import bmesh

    hem, top = shorts_span(rig)
    arm = {g.index for g in body.vertex_groups if g.name.startswith(ARM_GROUPS)}
    me = body.data.copy()
    me.name = "Shorts"
    bm = bmesh.new()
    bm.from_mesh(me)
    deform = bm.verts.layers.deform.active
    on_arm = [v for v in bm.verts if sum(w for g, w in v[deform].items() if g in arm) >= 0.05]
    bmesh.ops.delete(bm, geom=on_arm, context="VERTS")
    for z, up in ((top, 1), (hem, -1)):  # clean straight cuts for the waistband and the hems
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, z), plane_no=(0, 0, up), clear_outer=True)
    bm.normal_update()
    fill_groin_crease(bm.verts, rig.data.bones["thigh_l"].head_local.z)
    fill_hip_hollow(bm.verts, rig.data.bones["thigh_l"].head_local.z)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("Shorts", me)
    bpy.context.collection.objects.link(ob)
    ob.parent = body.parent
    ob.matrix_world = body.matrix_world.copy()
    for g in body.vertex_groups:  # the mesh copy keeps the weights; the object needs the group names
        if g.name not in ob.vertex_groups:
            ob.vertex_groups.new(name=g.name)
    for m in body.modifiers:
        if m.type == "CORRECTIVE_SMOOTH":  # the shoulder smoothing is the body's own
            continue
        n = ob.modifiers.new(m.name, m.type)
        for attr in ("object", "use_deform_preserve_volume", "vertex_group", "levels", "render_levels",
                     "use_vertex_groups", "use_bone_envelopes", "invert_vertex_group"):
            if hasattr(m, attr):
                setattr(n, attr, getattr(m, attr))
        if m.type == "ARMATURE":  # smooths the pinch where the thighs fold into the groin
            cs = ob.modifiers.new("Smooth", "CORRECTIVE_SMOOTH")
            cs.factor, cs.iterations = 0.7, 12
        if m.type == "SUBSURF":
            sol = ob.modifiers.new("Cloth", "SOLIDIFY")
            sol.thickness, sol.offset, sol.use_rim = SHORTS_THICK, 1.0, True
            ob.modifiers.move(len(ob.modifiers) - 1, len(ob.modifiers) - 2)
    mat = stage.clay("Shorts", SHORTS, rough=0.8)
    me.materials.clear()
    me.materials.append(mat)
    return ob


# The approved figure, agg84 (owner, 2026-12-21): a finished blend with a Mixamo rig and its own clay,
# relief and shorts. FIGURE3D_FIGURE=mpfb builds the earlier MPFB figure instead.
FIGURE = os.environ.get("FIGURE3D_FIGURE", "agg84")
AGG84 = Path(__file__).parent / "agg84" / "aequiv_athlete.blend"
SPINE = {"Hips": "pelvis", "Spine": "spine_01", "Spine1": "spine_02", "Spine2": "spine_03", "Neck": "neck_01",
         "Head": "head"}
LIMB = {"Shoulder": "clavicle", "Arm": "upperarm", "ForeArm": "lowerarm", "Hand": "hand", "UpLeg": "thigh",
        "Leg": "calf", "Foot": "foot", "ToeBase": "ball"}


def game_name(mixamo):
    """mixamorig:LeftForeArm -> lowerarm_l, mixamorig:RightHandIndex2 -> index_02_r: the names the motions use."""
    n = mixamo.removeprefix("mixamorig:")
    if n in SPINE:
        return SPINE[n]
    side = "l" if n.startswith("Left") else "r"
    n = n.removeprefix("Left").removeprefix("Right")
    if n.startswith("Hand") and n[-1].isdigit():
        return f"{n[4:-1].lower()}_0{n[-1]}_{side}"
    return f"{LIMB[n]}_{side}"


def show_skin(on):
    """Hide the skin and the shorts while posing: a pose update then costs nothing."""
    for ob in bpy.data.objects:
        if ob.type == "MESH" and any(m.type == "ARMATURE" for m in ob.modifiers):
            ob.hide_viewport = not on
    bpy.context.view_layer.update()


SHOULDERS_BACK, SHOULDERS_DOWN = 14.0, 1.0  # degrees, as in the approved pictures (headshot_pose.py)


def shoulders_back(rig):
    """The saved pose holds the shoulders 3 cm further forward than the approved pictures do."""
    for side, sx in (("l", 1), ("r", -1)):
        pb = rig.pose.bones[f"clavicle_{side}"]
        for angle, axis in ((sx * SHOULDERS_DOWN, "Y"), (sx * SHOULDERS_BACK, "Z")):
            at = Matrix.Translation(pb.head)
            pb.matrix = at @ Matrix.Rotation(math.radians(angle), 4, axis) @ at.inverted() @ pb.matrix
            bpy.context.view_layer.update()


DIGITS = ("thumb", "index", "middle", "ring", "pinky")


def _skin_weights(body, names):
    """(rest positions, {bone: its share of each visible skin vertex}). Shares add up to 1, as the armature
    applies them: agg84's raw weights do not (the hand bone never passes 0.2)."""
    me = body.data
    co = np.empty(3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    groups = {body.vertex_groups[n].index: n for n in names}
    skin = body.vertex_groups["body"].index
    raw = {n: np.zeros(len(me.vertices)) for n in names}
    seen = np.zeros(len(me.vertices), bool)
    for v in me.vertices:
        for g in v.groups:
            if g.group in groups:
                raw[groups[g.group]][v.index] = g.weight
            elif g.group == skin and g.weight > 0.5:
                seen[v.index] = True
    total = np.maximum(sum(raw.values()), 1e-6)
    return co.reshape(-1, 3)[seen], {n: (w / total)[seen] for n, w in raw.items()}


def _ring_centre(points, axis):
    """Middle of a ring of skin round `axis`: of its extent, so uneven vertex density does not pull it."""
    axis = axis / np.linalg.norm(axis)
    u = np.cross(axis, (0.0, 0.0, 1.0))
    u /= np.linalg.norm(u)
    c = points.mean(0)
    for d in (u, np.cross(axis, u)):
        q = (points - c) @ d
        c = c + d * (q.max() + q.min()) / 2
    return c


def fit_hand_bones(body, rig):
    """agg84's hand was reshaped after it was rigged: its finger bones lie 14-22 mm outside the fingers, their
    hinges are turned up to 32 degrees and the hand bone points 18 degrees beside the fingers. A finger then
    swings sideways round thin air, and grip.py closes the bones, not the skin, on the bar. Move each finger
    bone to the middle of its finger, square its hinge (local Z) to the knuckles and point the hand bone at the
    middle knuckle. The rest shape does not change; only where and which way the fingers bend does."""
    co, w = _skin_weights(body, [b.name for b in rig.data.bones])
    rest = {b.name: (np.array(b.head_local), np.array(b.tail_local)) for b in rig.data.bones}
    new = {}
    for side in "lr":
        for digit in DIGITS:
            one, two, three = (f"{digit}_0{i}_{side}" for i in (1, 2, 3))
            joints = []
            for a, b in ((one, two), (two, three)):
                ring = (np.abs(w[a] - w[b]) < 0.2) & (w[a] + w[b] > 0.8)
                assert ring.sum() >= 20, f"{b}: only {ring.sum()} skin points at the joint"
                joints.append(_ring_centre(co[ring], rest[b][1] - rest[b][0]))
            shift = joints[0] - rest[two][0]
            along = joints[1] - joints[0]
            along /= np.linalg.norm(along)
            tip = joints[1] + along * (((co[w[three] > 0.9] - joints[1]) @ along).max() - FINGERTIP)
            new[one] = (rest[one][0] + shift, joints[0])
            new[two] = (joints[0], joints[1])
            new[three] = (joints[1], tip)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (head, tail) in new.items():
        b = rig.data.edit_bones[name]
        b.use_connect = False
        b.head, b.tail = head, tail
    for side in "lr":
        eb = rig.data.edit_bones
        knuckles = eb[f"pinky_01_{side}"].head - eb[f"index_01_{side}"].head
        for name in (f"{digit}_0{i}_{side}" for digit in DIGITS for i in (1, 2, 3)):
            eb[name].align_roll(knuckles)
        hand = eb[f"hand_{side}"]
        hand.tail = hand.head + hand.length * (eb[f"middle_01_{side}"].head - hand.head).normalized()
    bpy.ops.object.mode_set(mode="OBJECT")


FINGERTIP = 0.008  # the last finger bone ends this far inside the fingertip
HEM, WAISTBAND = 0.03, 0.03  # metres of skin kept inside the shorts' openings, so no gap shows when they move


def soften_shoulders(body):
    """Raised overhead, agg84's arms fold the shoulder like a sleeve. Bending with preserved volume and smoothing
    round the shoulder joint, relative to the rest shape, keeps the deltoid round. The smoothing is off in the
    approved stance and comes in with the arm's lift (Poser keys its factor)."""
    joint = body.vertex_groups.new(name="shoulder_joint")
    names = {g.index: g.name for g in body.vertex_groups}
    trunk = ("clavicle", "spine_02", "spine_03", "neck_01")
    for v in body.data.vertices:
        w = {names[g.group]: g.weight for g in v.groups}
        total = sum(x for n, x in w.items() if n in body.find_armature().data.bones) or 1.0
        arm = sum(w.get(f"upperarm_{s}", 0.0) for s in "lr") / total
        core = sum(x for n, x in w.items() if n.startswith(trunk)) / total
        share = min(1.0, 5.0 * min(arm, core))
        if share > 0.0:
            joint.add([v.index], share, "REPLACE")
    m = body.modifiers.new("Shoulders", "CORRECTIVE_SMOOTH")
    m.vertex_group, m.iterations, m.factor = joint.name, 40, 0.0
    body.modifiers.move(len(body.modifiers) - 1, 1)  # right after the armature


TRAP = ((0.06, -0.012, 1.69), (0.15, -0.018, 1.62), 0.045)  # rest pose, metres: the ridge from the neck to the shoulder, and how far round it


def smooth_traps(body):
    """Between the neck and the shoulder agg84's skin follows the head and the arm at once, and folds into a sharp
    dark line as soon as the arm comes down or forward. Smoothing just there, relative to the rest shape, opens it."""
    ridge = body.vertex_groups.new(name="trap_ridge")
    a, b, reach = Vector(TRAP[0]), Vector(TRAP[1]), TRAP[2]
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        p.x = abs(p.x)
        t = min(1.0, max(0.0, (p - a).dot(b - a) / (b - a).length_squared))
        near = 1.0 - (p - a.lerp(b, t)).length / reach
        if near > 0.0:
            ridge.add([v.index], min(1.0, 2.0 * near), "REPLACE")
    m = body.modifiers.new("Traps", "CORRECTIVE_SMOOTH")
    m.vertex_group, m.iterations, m.factor = ridge.name, 40, 0.5
    body.modifiers.move(len(body.modifiers) - 1, 1)  # right after the armature


ROLL_REACH = 0.8  # how far down the upper arm the skin keeps turning gradually with the elbow


def add_roll_bones(body, rig):
    """agg84 has one bone per upper arm, so turning the elbow drags the whole shoulder round. A second bone, which
    follows the arm's direction but not its roll (Poser.free_roll), takes over the skin near the shoulder; the
    turn grows along the arm. In the approved stance both bones agree and nothing moves."""
    stance = {s: rig.pose.bones[f"upperarm_{s}"].matrix_basis.copy() for s in "lr"}
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for s in "lr":
        arm = rig.data.edit_bones[f"upperarm_{s}"]
        roll = rig.data.edit_bones.new(f"upperarm_roll_{s}")
        roll.head, roll.tail, roll.roll, roll.parent = arm.head, arm.tail, arm.roll, arm.parent
        roll.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    for s in "lr":
        rig.pose.bones[f"upperarm_roll_{s}"].matrix_basis = stance[s]
        bone = rig.data.bones[f"upperarm_{s}"]
        head, along = bone.head_local, (bone.tail_local - bone.head_local)
        to_rig = rig.matrix_world.inverted() @ body.matrix_world
        arm, roll = body.vertex_groups[f"upperarm_{s}"], body.vertex_groups.new(name=f"upperarm_roll_{s}")
        for v in body.data.vertices:
            w = next((g.weight for g in v.groups if g.group == arm.index), 0.0)
            t = ((to_rig @ v.co) - head).dot(along) / along.length_squared / ROLL_REACH
            t = min(1.0, max(0.0, t))
            free = w * (1.0 - t * t * (3 - 2 * t))
            if free > 1e-4:
                arm.add([v.index], w - free, "REPLACE")
                roll.add([v.index], free, "REPLACE")


WAIST = (1.00, 1.10)  # metres over the floor: from here the thighs let go of the shorts, and here they have


def steady_waist(ob):
    """agg84's thighs pull on the waistband: in a deep hip bend it opens in a notch at the side. Over the hips the
    cloth, and the skin under it, follow the pelvis instead."""
    pelvis = ob.vertex_groups["pelvis"]
    thighs = {ob.vertex_groups[f"thigh_{s}"].index: ob.vertex_groups[f"thigh_{s}"] for s in "lr"}
    for v in ob.data.vertices:
        t = min(1.0, max(0.0, ((ob.matrix_world @ v.co).z - WAIST[0]) / (WAIST[1] - WAIST[0])))
        for g, w in [(thighs[x.group], x.weight) for x in v.groups if x.group in thighs]:
            loose = w * t * t * (3 - 2 * t)
            if loose > 1e-4:
                g.add([v.index], w - loose, "REPLACE")
                pelvis.add([v.index], loose, "ADD")


def hide_under_shorts(body, shorts):
    """The skin under the shorts can only show as a fault, poking through them in a deep bend: hide it."""
    top = max((shorts.matrix_world @ v.co).z for v in shorts.data.vertices) - WAISTBAND
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co for v in shorts.data.vertices], [tuple(p.vertices) for p in shorts.data.polygons])
    low = {s: min(v.co.z for v in shorts.data.vertices if (v.co.x > 0) == (s > 0)) + HEM for s in (1, -1)}
    skin = body.vertex_groups["body"]
    hidden = []
    for v in body.data.vertices:
        if low[1 if v.co.x > 0 else -1] < v.co.z < top and abs(v.co.x) < 0.24 and v.co.z < 1.25:
            near = tree.find_nearest(v.co, 0.05)[0]
            if near is not None:
                hidden.append(v.index)
    skin.remove(hidden)
    return len(hidden)


def load_agg84():
    """Open the approved figure as the scene, drop its camera, lamps and floor, and give the bones the names
    the motions use. Blender renames the skin's vertex groups along with the bones."""
    bpy.ops.wm.open_mainfile(filepath=str(AGG84))
    for ob in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT") or o.name == "Plane"]:
        bpy.data.objects.remove(ob, do_unlink=True)
    rig = bpy.data.objects["AequivAthlete"]
    body = bpy.data.objects["AequivAthlete.body"]
    for b in list(rig.data.bones):
        b.name = game_name(b.name)
    for ob in (body, bpy.data.objects["AequivAthlete.shorts"]):
        missing = [b.name for b in rig.data.bones if b.name not in ob.vertex_groups]
        assert not missing, f"{ob.name}: vertex groups did not follow the bones: {missing[:5]}"
    for pb in rig.pose.bones:  # saved posed: keep the approved stance, but let the grip start from an open hand
        if pb.name.startswith((*DIGITS, "hand")):
            pb.matrix_basis = Matrix.Identity(4)
    fit_hand_bones(body, rig)
    shoulders_back(rig)
    shorts = bpy.data.objects["AequivAthlete.shorts"]
    for ob in (body, shorts):
        ob.modifiers["Armature"].use_deform_preserve_volume = True
    soften_shoulders(body)
    smooth_traps(body)
    add_roll_bones(body, rig)
    steady_waist(body)
    steady_waist(shorts)
    hide_under_shorts(body, shorts)
    rig.location.z -= min(p.z for p in contact.body_points(body))  # the blend stands 8 mm below its own floor
    bpy.context.view_layer.update()
    relief = bpy.path.abspath(bpy.data.images["definition_map.exr"].filepath)
    assert Path(relief).is_file(), f"{relief}: the relief map must sit next to the blend"
    return body, rig


OWNER_CORAL = (0.80, 0.11, 0.07)  # the owner's choice; the approved look's Standard view shows it unwashed
GLOW = 0.20  # the figure is lit as a mid grey: this share of its own light brings the coral up without flattening the muscle
SECONDARY = 0.42  # how strongly the helping muscles light, against the working ones


def light_muscles(body, primary, secondary=()):
    """Mark the working muscles (and, weaker, the helping ones) on the skin and on the shorts over them."""
    rig = body.find_armature()
    for ob in (body, bpy.data.objects["AequivAthlete.shorts"]):
        me = ob.data
        co = np.empty(3 * len(me.vertices))
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        on_cloth = [n for n in ("glutes", "glute_side") if ob is not body]
        for name, ids in (("work_d", primary), ("work_d2", secondary)):
            ids = [i for i in ids if ob is body or i.split("@")[0] in on_cloth]
            d = muscles_agg84.distance(co, rig, ids) if ids else np.full(len(co), -1.0)
            attr = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
            attr.data.foreach_set("value", d.astype(np.float32))
        me.update()


def _coral(m, soft=0.007):
    """Lay the coral over a finished material: its colour where the muscles work, and a little of its own light."""
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]

    def maths(op, a, b):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for s, v in zip(n.inputs, (a, b)):
            if isinstance(v, (int, float)):
                s.default_value = v
            else:
                nt.links.new(v, s)
        return n.outputs[0]

    def marked(name):
        n = nt.nodes.new("ShaderNodeAttribute")
        n.attribute_name = name
        e = nt.nodes.new("ShaderNodeMapRange")
        e.interpolation_type = "SMOOTHSTEP"
        e.inputs["From Min"].default_value, e.inputs["From Max"].default_value = -soft, soft
        nt.links.new(n.outputs["Fac"], e.inputs["Value"])
        return e.outputs["Result"]

    effort = nt.nodes.new("ShaderNodeValue")
    effort.name = "Effort"
    effort.outputs[0].default_value = 0.0
    amount = maths("MULTIPLY", maths("MAXIMUM", marked("work_d"), maths("MULTIPLY", marked("work_d2"), SECONDARY)),
                   effort.outputs[0])
    ao = next((n for n in nt.nodes if n.type == "AMBIENT_OCCLUSION"), None)
    dark = ao.outputs["AO"].links[0].to_node.outputs[0] if ao else 1.0  # the look's crease shading, AO ** SHADE
    shade = nt.nodes.new("ShaderNodeMix")
    shade.data_type, shade.blend_type = "RGBA", "MULTIPLY"
    shade.inputs[0].default_value, shade.inputs[6].default_value = 1.0, (*OWNER_CORAL, 1)
    shade.inputs[7].default_value = (1, 1, 1, 1)
    if ao:
        nt.links.new(dark, shade.inputs[7])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    base = p.inputs["Base Color"]
    if base.links:
        nt.links.new(base.links[0].from_socket, mix.inputs[6])
    else:
        mix.inputs[6].default_value = base.default_value
    nt.links.new(amount, mix.inputs[0])
    nt.links.new(shade.outputs[2], mix.inputs[7])
    nt.links.new(mix.outputs[2], base)
    glow = nt.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*OWNER_CORAL, 1)
    nt.links.new(maths("MULTIPLY", maths("MULTIPLY", amount, dark), GLOW), glow.inputs["Strength"])
    add = nt.nodes.new("ShaderNodeAddShader")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
    nt.links.new(out.inputs["Surface"].links[0].from_socket, add.inputs[0])
    nt.links.new(glow.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return effort


def agg84_material(body):
    """The approved look (look_agg84.apply, as in the approved renders) with the coral on top, on skin and shorts.
    Returns the Effort nodes, skin first."""
    m = body.data.materials[0]
    m.name = "Skin"  # render.look() finds the effort curve here
    look_agg84.apply(m)
    for n in m.node_tree.nodes:
        if n.type == "AMBIENT_OCCLUSION":
            n.samples = 4  # the denoised frame is the same (47.6 against 47.8 dB) and a third faster
    return _coral(m), _coral(bpy.data.objects["AequivAthlete.shorts"].data.materials[0], soft=0.022)


def aim_lights(direction):
    """The look's lamps are placed for a camera straight in front: turn them with the clip camera, as in the
    approved app still. Does nothing to the MPFB figure's studio lamps."""
    spin = Matrix.Rotation(math.atan2(direction[0], -direction[1]), 4, "Z")
    for ob in bpy.data.objects:
        if ob.type == "LIGHT" and ob.name in look_agg84.LAMPS:
            ob.matrix_world = spin @ ob.matrix_world


POOL_HEIGHT, POOL_SIZE = 6.0, 2.6  # the floor's lamp: straight above and large, so high things leave no mark
POOL_WATTS, FLOOR_GREY = 53 * 20, 0.8 / 20  # 53 W on a 0.8 floor gives the figure the bounce it was approved with; a darker
# floor under a stronger lamp gives the same bounce, and the glow of the muscles no longer washes the shadow out


def pool_shadow(floor):
    """The floor has its own lamp, straight above, that lights nothing else: a soft pool right under whatever is
    near the floor. The lamps that shape the figure leave the floor alone; they drew streaks and loose blots."""
    others, only = (bpy.data.collections.new(n) for n in ("NoFloor", "OnlyFloor"))
    for group, state in ((others, "EXCLUDE"), (only, "INCLUDE")):
        group.objects.link(floor)
        group.collection_objects[0].light_linking.link_state = state
    for ob in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        ob.light_linking.receiver_collection = others
    grey = bpy.data.materials.new("Floor")
    nodes = grey.node_tree.nodes
    matt = nodes.new("ShaderNodeBsdfDiffuse")
    matt.inputs["Color"].default_value = (FLOOR_GREY, FLOOR_GREY, FLOOR_GREY, 1)
    grey.node_tree.links.new(matt.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    floor.data.materials.append(grey)
    for name, share in (("Pool", 0.96), ("PoolFill", 0.04)):  # a trace of shadowless light: no spot goes quite black
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size, data.use_shadow = POOL_WATTS * share, POOL_SIZE, name == "Pool"
        lamp = bpy.data.objects.new(name, data)
        lamp.location = (0, 0, POOL_HEIGHT)
        bpy.context.scene.collection.objects.link(lamp)
        lamp.light_linking.receiver_collection = only


def setup(frames, out, muscles=("quads", "glutes"), engine="cycles"):
    if FIGURE == "agg84":
        body, rig = load_agg84()
        light_muscles(body, muscles)
        effort = agg84_material(body)
        stage.render_settings(frames, out, engine=engine)
        sc = bpy.context.scene
        sc.cycles.max_bounces, sc.cycles.denoising_use_gpu = 4, True  # the same picture, faster
        sc.cycles.samples = 8  # against 16: 47 dB the same after denoising, a quarter faster
        for ob in (body, bpy.data.objects["AequivAthlete.shorts"]):
            for mod in ob.modifiers:
                if mod.type == "SUBSURF" and ob is body:
                    mod.levels = mod.render_levels = 0  # the skin is finer than a pixel already (96 dB the same)
        look_agg84.light(sc)  # after render_settings: it sets the Standard view of the approved look
        pool_shadow(stage.shadow_catcher())
        return body, rig, effort
    stage.clear_scene()
    body, rig = build_human()
    work_mask(body, muscles_mod.masks(rig, muscles))
    effort = body_material(body)
    bpy.data.objects["Head"].data.materials.append(body.data.materials[0])
    shorts(body, rig)
    hem, top = shorts_span(rig)
    anatomy.apply(body, rig, flat=lambda p: (p[:, 2] > hem - 0.01) & (p[:, 2] < top + 0.01))
    stage.render_settings(frames, out, engine=engine)
    stage.lights(center=(0, 0, 0.9))
    stage.shadow_catcher()
    return body, rig, effort


