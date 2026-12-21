"""Arm contours (in upper-arm coordinates, so they follow the bone) and side and back contours.

t = 0 shoulder .. 1 elbow; angle around the bone: 0 front, 90 outer side, 180 back.
Each line is a shallow groove in the mesh plus a soft darkening of the clay.
"""
import os

import numpy as np

STRENGTH = float(os.environ.get("ARMLINES", "1.0"))
BODY_STRENGTH = 0.85  # side and back lines; the front gets its definition from the photo shading
DEPTH = 0.0035   # m, groove depth at full strength
WIDTH = 0.012    # m, gaussian half-width
SHADE = 0.24     # albedo darkening at full strength
# (points of (t, angle), weight)
LINES = [
    ([(0.40, 65), (0.46, 90), (0.33, 130), (0.18, 170)], 1.0),  # deltoid lower edge (the V)
    ([(0.46, 90), (0.56, 108), (0.70, 118), (0.86, 122)], 0.8),             # triceps / biceps border
    ([(0.34, 165), (0.50, 158), (0.66, 148), (0.74, 132)], 0.7),            # triceps heads: the horseshoe
    ([(0.55, 45), (0.70, 55), (0.86, 60)], 0.5),                            # biceps / brachialis
]


# (facing, points of (x or y in metres, height fraction), weight). front/back are mirrored left-right;
# side uses y measured from the middle of the chest, positive toward the back.
BODY = [
    ("back", [(0.0, 0.600), (0.0, 0.815)], 0.9),                                     # spine
    ("back", [(0.045, 0.800), (0.060, 0.760), (0.080, 0.728)], 0.7),                 # shoulder blade
    ("back", [(0.080, 0.728), (0.120, 0.737), (0.160, 0.770)], 0.7),
    ("back", [(0.006, 0.692), (0.040, 0.745), (0.095, 0.815)], 0.55),                # lower trapezius
    ("back", [(0.165, 0.750), (0.105, 0.680), (0.045, 0.638)], 0.75),                # lat
    ("back", [(0.052, 0.598), (0.058, 0.668)], 0.45),                                # lower back
    ("back", [(0.085, 0.440), (0.100, 0.330)], 0.6),                                 # hamstrings
    ("back", [(0.105, 0.245), (0.112, 0.180)], 0.7),                                 # calf heads
    ("side", [(-0.085, 0.737), (-0.045, 0.718)], 0.65),                              # serratus
    ("side", [(-0.085, 0.712), (-0.042, 0.694)], 0.6),
    ("side", [(-0.078, 0.688), (-0.038, 0.672)], 0.5),
    ("side", [(0.045, 0.755), (0.015, 0.700), (-0.005, 0.650)], 0.7),                # front edge of the lat
    ("side", [(-0.060, 0.660), (-0.025, 0.615), (-0.050, 0.575)], 0.55),             # oblique
    ("side", [(0.015, 0.460), (0.025, 0.370), (0.005, 0.300)], 0.55),                # outer thigh
    ("side", [(0.035, 0.250), (0.045, 0.180)], 0.5),                                 # calf
]


# (points of (u, height fraction), weight) in leg-depth units: u -1 is the front of the leg, +1 the back.
LEG_SIDE = [
    ([(-0.55, 0.44), (-0.62, 0.37), (-0.55, 0.32)], 0.6),     # vastus lateralis to the knee
    ([(-0.62, 0.305), (-0.45, 0.285), (-0.60, 0.262)], 0.6),  # kneecap
    ([(-0.70, 0.255), (-0.62, 0.17), (-0.50, 0.09)], 0.5),    # shin edge
    ([(0.55, 0.31), (0.65, 0.275)], 0.5),                     # back of the knee
    ([(0.00, 0.255), (0.30, 0.205), (0.35, 0.14)], 0.6),      # calf front edge
    ([(0.85, 0.46), (0.85, 0.06)], 0.55),
    ([(0.10, 0.262), (0.55, 0.225), (0.70, 0.17), (0.60, 0.115)], 0.5),   # gastrocnemius lower border
    ([(0.80, 0.135), (0.72, 0.095), (0.66, 0.065)], 0.5),     # Achilles tendon
    ([(-0.25, 0.066), (0.00, 0.060), (0.25, 0.046)], 0.5),    # crease around the ankle bone
]


def _leg_depth(co, height):
    """Per-vertex (centre y, half depth) of the leg at its height, from the left leg's own extents."""
    zf = co[:, 2] / height
    centre, half = np.zeros(len(co)), np.full(len(co), 0.06)
    for z in np.arange(0.04, 0.5, 0.01):
        s = co[(np.abs(zf - z) < 0.006) & (co[:, 0] > 0.03)]
        sel = np.abs(zf - z) < 0.005
        if len(s) and sel.any():
            centre[sel], half[sel] = (s[:, 1].min() + s[:, 1].max()) / 2, (s[:, 1].max() - s[:, 1].min()) / 2
    return centre, half


def _body_field(co, nor, arm, height):
    """Line strength 0..1 per vertex for the torso and legs; arms have their own lines."""
    zf = co[:, 2] / height
    chest = co[(np.abs(co[:, 0]) < 0.05) & (np.abs(zf - 0.72) < 0.02)]
    middle = (chest[:, 1].min() + chest[:, 1].max()) / 2
    mask = {"front": np.clip((-nor[:, 1] - 0.15) / 0.35, 0.0, 1.0),
            "back": np.clip((nor[:, 1] - 0.15) / 0.35, 0.0, 1.0),
            "side": np.clip((np.abs(nor[:, 0]) - 0.4) / 0.35, 0.0, 1.0)}
    best = np.zeros(len(co))
    for facing, points, weight in BODY:
        across = co[:, 1] - middle if facing == "side" else np.abs(co[:, 0])
        p = np.stack([across, co[:, 2]], 1)
        for (u0, f0), (u1, f1) in zip(points, points[1:]):
            a, b = np.array((u0, f0 * height)), np.array((u1, f1 * height))
            d = b - a
            h = np.clip((p - a) @ d / (d @ d), 0.0, 1.0)
            dist = np.linalg.norm(p - a - h[:, None] * d, axis=1)
            best = np.maximum(best, weight * np.exp(-(dist / WIDTH) ** 2) * mask[facing])
    centre, half = _leg_depth(co, height)
    u = (co[:, 1] - centre) / half
    leg = np.clip((0.5 - zf) / 0.02, 0.0, 1.0) * mask["side"]
    for points, weight in LEG_SIDE:
        p = np.stack([u, co[:, 2] / height], 1)
        for (u0, f0), (u1, f1) in zip(points, points[1:]):
            a, b = np.array((u0, f0)), np.array((u1, f1))
            d = b - a
            h = np.clip((p - a) @ d / (d @ d), 0.0, 1.0)
            q = p - a - h[:, None] * d
            dist = np.hypot(q[:, 0] * half, q[:, 1] * height)
            best = np.maximum(best, min(1.0, 2.2 * weight) * np.exp(-(dist / (1.4 * WIDTH)) ** 2) * leg)
    return best * (1.0 - arm)


def soften_nipples(obj, height, radius=0.022, rounds=30):
    """Flatten the most protruding spot on each side of the chest; the reference barely shows nipples."""
    me = obj.data
    co, nor, arm = _mesh_arrays(obj)
    weight = np.zeros(len(co))
    for sx in (1.0, -1.0):
        zone = ((co[:, 0] * sx > 0.07) & (co[:, 0] * sx < 0.15) & (np.abs(co[:, 2] / height - 0.755) < 0.02)
                & (nor[:, 1] < -0.3) & (arm < 0.2))
        tip = co[zone][np.argmin(co[zone][:, 1])]
        weight = np.maximum(weight, np.clip(1.0 - np.linalg.norm(co - tip, axis=1) / radius, 0.0, 1.0))
    edges = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", edges)
    i, j = edges.reshape(-1, 2).T
    count = np.maximum(np.bincount(np.r_[i, j], minlength=len(co)), 1)[:, None]
    for _ in range(rounds):
        total = np.zeros_like(co)
        np.add.at(total, i, co[j])
        np.add.at(total, j, co[i])
        co += weight[:, None] * (total / count - co)
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def _mesh_arrays(obj):
    """(positions, normals, arm membership 0..1) of every vertex."""
    me = obj.data
    co, nor = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nor)
    ids = {g.index for g in obj.vertex_groups if "Arm" in g.name or "Hand" in g.name}
    arm = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in ids)) for v in me.vertices])
    return co.reshape(-1, 3), nor.reshape(-1, 3), arm


def _line_field(s, angle, radius, length):
    """Strength 0..1 per vertex: closeness, in metres over the skin, to the nearest line."""
    best = np.zeros(len(s))
    for points, weight in LINES:
        for (t0, a0), (t1, a1) in zip(points, points[1:]):
            # Work in unrolled skin coordinates (along the bone, around it), per vertex radius.
            p = np.stack([s, np.radians(angle) * radius], 1)
            a = np.stack([np.full(len(s), t0 * length), np.radians(a0) * radius], 1)
            b = np.stack([np.full(len(s), t1 * length), np.radians(a1) * radius], 1)
            d = b - a
            h = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0.0, 1.0)
            dist = np.linalg.norm(p - a - h[:, None] * d, axis=1)
            best = np.maximum(best, weight * np.exp(-(dist / WIDTH) ** 2))
    return best


def arm_coords(obj, armature):
    """Per arm: position along the bone (m), angle around it (degrees), distance from it (m), bone length, membership 0..1."""
    co, _, _ = _mesh_arrays(obj)
    to_mesh = obj.matrix_world.inverted() @ armature.matrix_world
    for side, sx in (("Left", 1.0), ("Right", -1.0)):
        bone = armature.data.bones[f"mixamorig:{side}Arm"]
        head = np.array(to_mesh @ bone.head_local)
        axis = np.array(to_mesh @ armature.data.bones[f"mixamorig:{side}ForeArm"].head_local) - head
        length = np.linalg.norm(axis)
        axis /= length
        front = np.array((0.0, -1.0, 0.0))
        front -= axis * (front @ axis)
        front /= np.linalg.norm(front)
        out = np.cross(axis, front)
        if out[0] * sx < 0:
            out = -out
        rel = co - head
        s = rel @ axis
        radial = rel - np.outer(s, axis)
        radius = np.linalg.norm(radial, axis=1)
        angle = np.degrees(np.arctan2(radial @ out, radial @ front))
        ids = {g.index for g in obj.vertex_groups if g.name in (f"mixamorig:{side}Arm", f"mixamorig:{side}Shoulder")}
        member = np.array([min(1.0, 2.0 * sum(g.weight for g in v.groups if g.group in ids)) for v in obj.data.vertices])
        yield s, angle, radius, length, member


def carve(obj, armature):
    me = obj.data
    n = len(me.vertices)
    co, nor, arm = _mesh_arrays(obj)
    total = np.zeros(n)
    for s, angle, radius, length, member in arm_coords(obj, armature):
        near = np.clip((0.11 - radius) / 0.02, 0.0, 1.0)
        total = np.maximum(total, _line_field(s, angle, radius, length) * member * near)
    total = np.maximum(total, BODY_STRENGTH * _body_field(co, nor, arm, co[:, 2].max())) * STRENGTH
    me.vertices.foreach_set("co", (co - nor * (DEPTH * total)[:, None]).ravel())
    me.update()
    attr = me.attributes.new("arm_def", "FLOAT", "POINT")
    attr.data.foreach_set("value", total.astype(np.float32))
    assert total.max() > 0.5 * STRENGTH, "arm contour lines missed the mesh"


def shade(mat):
    """Darken the clay along the grooves, on top of whatever already drives the base colour."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    base = nodes["Principled BSDF"].inputs["Base Color"]
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "arm_def"
    factor = nodes.new("ShaderNodeMath")
    factor.operation = "MULTIPLY_ADD"
    links.new(attr.outputs["Fac"], factor.inputs[0])
    factor.inputs[1].default_value = -SHADE
    factor.inputs[2].default_value = 1.0
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = "SCALE"
    links.new(base.links[0].from_socket, scale.inputs[0])
    links.new(factor.outputs[0], scale.inputs["Scale"])
    links.new(scale.outputs[0], base)
