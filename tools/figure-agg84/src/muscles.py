"""Sculpt muscle volumes (quads, kneecap, calves, biceps, triceps, deltoid) into a shape key.

Each volume sits on a bone: a Gaussian along the bone axis, pushed out along the vertex
normal where the normal faces the muscle's direction. Being a shape key on the base mesh,
it follows the rig and shows in the silhouette, unlike the UV bump map.
"""
import bpy
import os

import numpy as np

from definition import _mix_coords

# (bone without side prefix, t along bone 0..1, sigma along bone m, height m, direction for the Left side)
# Directions: +X is the figure's left (outward for Left bones), -Y is the front.
MUSCLES = [
    ("UpLeg", 0.80, 0.045, 0.010, (-0.6, -0.8, 0.0)),   # vastus medialis teardrop (tighter, fuller)
    ("UpLeg", 0.72, 0.070, 0.005, (0.9, -0.4, 0.0)),    # vastus lateralis, lower sweep
    ("UpLeg", 0.55, 0.090, 0.003, (0.75, -0.66, 0.0)),  # vastus lateralis
    ("UpLeg", 0.45, 0.110, 0.004, (0.0, -1.0, 0.0)),    # rectus femoris
    ("UpLeg", 0.98, 0.030, 0.004, (0.0, -1.0, 0.0)),    # kneecap (more defined)
    ("Leg", 0.28, 0.080, 0.005, (-0.4, 0.92, 0.0)),     # inner calf head
    ("Leg", 0.24, 0.075, 0.004, (0.5, 0.87, 0.0)),      # outer calf head
    ("Arm", 0.15, 0.060, 0.005, (0.5, -0.85, 0.2)),     # front deltoid
    ("Arm", 0.22, 0.075, 0.009, (1.0, 0.0, 0.25)),       # lateral deltoid: rounds the shoulder sideways, below the acromion
    ("Arm", 0.62, 0.070, 0.011, (0.0, -1.0, 0.0)),      # biceps, belly in the lower half
    ("Arm", 0.45, 0.080, 0.009, (0.0, 1.0, 0.0)),       # triceps
    ("Arm", 0.60, 0.065, 0.008, (-0.8, -0.4, -0.45)), # biceps belly on the inner contour (ref-front.jpg)
    ("ForeArm", 0.20, 0.080, 0.003, (1.0, -0.3, 0.2)),  # brachioradialis
]
# Volumes carved away, same layout as MUSCLES: the trapezius slope sits too high (ref-front.jpg).
HOLLOWS = [
]
RADIAL_MAX = {"UpLeg": 0.12, "Leg": 0.09, "Arm": 0.08, "ForeArm": 0.07, "Shoulder": 0.12}

# Rounded masses on front-facing torso skin: (|x| m, z as fraction of height, radius m, height m).
BLOBS = [
    (0.085, 0.757, 0.055, 0.008),  # pectoral mass, centred at nipple height (ref-front.jpg)
    (0.115, 0.755, 0.040, 0.002),  # upper-outer pec fullness toward the armpit
    (0.105, 0.757, 0.008, 0.002),  # nipple
    (0.040, 0.727, 0.028, 0.004),  # rectus abdominis blocks, between the tendinous lines
    (0.040, 0.695, 0.028, 0.004),
    (0.040, 0.663, 0.028, 0.004),
    (0.038, 0.625, 0.032, 0.003),
]

# Grooves between muscles on front-facing skin, as in definition.GROOVES:
# (polyline [(|x| m, z as fraction of height)], width m, depth m). Rest-pose positions.
GROOVES = [
    ([(0.100, 0.420), (0.115, 0.360), (0.130, 0.325), (0.145, 0.305)], 0.012, 0.007),  # vastus medialis edge (crisper)
    ([(0.165, 0.470), (0.175, 0.400), (0.170, 0.330)], 0.014, 0.004),                  # rectus / vastus lateralis
    ([(0.135, 0.300), (0.160, 0.306), (0.185, 0.298)], 0.010, 0.009),                  # top of the kneecap
    ([(0.140, 0.272), (0.146, 0.250)], 0.008, 0.004),                                   # patellar tendon, inner
    ([(0.180, 0.272), (0.174, 0.250)], 0.008, 0.004),                                   # patellar tendon, outer
    ([(0.015, 0.744), (0.060, 0.737), (0.110, 0.741), (0.150, 0.757), (0.162, 0.770)], 0.015, 0.012),  # pec border
    ([(0.155, 0.752), (0.163, 0.775), (0.158, 0.795), (0.148, 0.806)], 0.012, 0.007),  # outer pec edge up into the armpit fold
    ([(0.160, 0.790), (0.190, 0.800), (0.215, 0.795)], 0.020, 0.004),                  # deltopectoral line, pec/deltoid border
    ([(0.200, 0.775), (0.215, 0.755), (0.225, 0.735)], 0.012, 0.006),                  # deltoid front border on the upper arm
    ([(0.125, 0.285), (0.158, 0.272), (0.190, 0.282)], 0.010, 0.007),                  # lower kneecap border
]


def mixed_coords_and_normals(obj):
    me = obj.data
    co = _mix_coords(obj)
    me.calc_loop_triangles()
    tris = np.empty(len(me.loop_triangles) * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tris)
    tris = tris.reshape(-1, 3)
    face_n = np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]])
    normals = np.zeros_like(co)
    for i in range(3):
        np.add.at(normals, tris[:, i], face_n)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    return co, normals


def _volumes(co, normals, bones, table):
    offset = np.zeros(len(co))
    for name, t, sigma, height, direction in table:
        for side, sx in (("Left", 1.0), ("Right", -1.0)):
            head, tail = bones[f"mixamorig:{side}{name}"]
            axis = tail - head
            length = np.linalg.norm(axis)
            axis /= length
            rel = co - head
            s = rel @ axis
            radial = np.linalg.norm(rel - np.outer(s, axis), axis=1)
            d = np.array(direction) * np.array([sx, 1.0, 1.0])
            d /= np.linalg.norm(d)
            facing = np.clip(normals @ d, 0.0, 1.0) ** 2
            # Soft reach: a hard cut-off leaves a visible ridge where the field stops.
            reach = RADIAL_MAX[name]
            near = (np.clip((reach - radial) / (0.4 * reach), 0.0, 1.0)
                    * np.clip((s + 0.1 * length) / (0.1 * length), 0.0, 1.0)
                    * np.clip((1.1 * length - s) / (0.1 * length), 0.0, 1.0))
            bump = 3.0 * height * np.exp(-(((s - t * length) / sigma) ** 2)) * facing * near
            offset = np.maximum(offset, bump)
    return offset


def groove_depths(co, normals, height):
    """Groove depth in metres on front-facing skin (the figure faces -Y)."""
    from definition import _segment_distance
    facing = np.clip((-normals[:, 1] - 0.2) / 0.4, 0.0, 1.0)
    depth = np.zeros(len(co))
    for line, width, d in GROOVES:
        for sign in (1.0, -1.0):
            pts = np.array([(sign * x, f * height) for x, f in line])
            dist = np.min([_segment_distance(co[:, 0], co[:, 2], pts[i], pts[i + 1])
                           for i in range(len(pts) - 1)], axis=0)
            depth = np.maximum(depth, d * np.exp(-(dist / width) ** 2))
    return depth * facing


SCULPT = float(os.environ.get("SCULPT", "0.35"))

# Chest plate: soft on top, crisp along the lower border (|x| m, z as fraction of height).
PEC_EDGE = ((0.012, 0.746), (0.060, 0.739), (0.110, 0.743), (0.150, 0.759), (0.170, 0.778))


def pec_plate(x, z, height, peak=0.009):
    ax = np.abs(x)
    ex, ef = zip(*PEC_EDGE)
    above = z - np.interp(ax, ex, ef) * height          # metres above the lower border
    low = np.clip(above / 0.009, 0.0, 1.0)
    high = np.clip((0.800 * height - z) / 0.070, 0.0, 1.0)
    side = np.clip((ax - 0.006) / 0.025, 0.0, 1.0) * np.clip((0.180 - ax) / 0.030, 0.0, 1.0)
    return peak * low * np.sqrt(high) * side


def blob_heights(co, normals, height):
    facing = np.clip((-normals[:, 1] - 0.2) / 0.4, 0.0, 1.0)
    out = np.zeros(len(co))
    for bx, bf, r, h in BLOBS:
        for sign in (1.0, -1.0):
            d2 = (co[:, 0] - sign * bx) ** 2 + (co[:, 2] - bf * height) ** 2
            out = np.maximum(out, h * np.exp(-d2 / r ** 2))
    return np.maximum(out, pec_plate(co[:, 0], co[:, 2], height)) * facing


def muscle_offsets(co, normals, bones, height=None):
    """Displacement (n, 3) for points co with unit normals, given {name: (head, tail)} rest bones."""
    offset = _volumes(co, normals, bones, MUSCLES) - _volumes(co, normals, bones, HOLLOWS)
    if height is not None:
        # The projected photo shading carries the fine definition; hand-drawn lines stay faint under it.
        offset += SCULPT * (blob_heights(co, normals, height) - groove_depths(co, normals, height))
    return normals * offset[:, None]


def _bones(obj, armature):
    to_mesh = obj.matrix_world.inverted() @ armature.matrix_world
    return {b.name: (np.array(to_mesh @ b.head_local), np.array(to_mesh @ b.tail_local))
            for b in armature.data.bones}


def _push(obj, armature, height, group="body"):
    """Move the object's vertices out by the muscle field; return the peak offset in metres."""
    me = obj.data
    co, normals = mixed_coords_and_normals(obj)
    disp = muscle_offsets(co, normals, _bones(obj, armature), height)
    gi = obj.vertex_groups[group].index
    member = np.array([any(g.group == gi and g.weight > 0.5 for g in v.groups) for v in me.vertices])
    disp[~member] = 0.0
    me.vertices.foreach_set("co", (co + disp).ravel())
    me.update()
    return float(np.linalg.norm(disp, axis=1).max())


def _relax_chest(obj, height, rounds=40):
    """Smooth the ragged lower-pec edge of the base shape; the pec blobs are added afterwards."""
    me = obj.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    edges = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", edges)
    i, j = edges.reshape(-1, 2).T
    fade = lambda d: np.clip(d / 0.015, 0.0, 1.0)
    zf = co[:, 2] / height
    weight = 0.6 * fade(zf - 0.68) * fade(0.775 - zf) * np.clip((0.19 - np.abs(co[:, 0])) / 0.02, 0, 1)
    count = np.bincount(np.r_[i, j], minlength=len(co))
    for _ in range(rounds):
        total = np.zeros_like(co)
        np.add.at(total, i, co[j])
        np.add.at(total, j, co[i])
        co += weight[:, None] * (total / np.maximum(count, 1)[:, None] - co)
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def sculpt_muscles(basemesh, armature, others=(), levels=2, prepare=None):
    """Bake the shape-key mix, apply `levels` of subdivision for density, push muscles out.

    Vertex groups and UVs are interpolated by the subdivision, so the rig and the UV maps
    still work; only the shape keys are gone (the body shape is final by now).
    """
    co = _mix_coords(basemesh)
    basemesh.shape_key_clear()
    basemesh.data.vertices.foreach_set("co", co.ravel())
    basemesh.data.update()
    if prepare:  # edits that need the coarse mesh, e.g. faceless.make_faceless
        prepare(basemesh)
    dense = basemesh.modifiers.new("Densify", "SUBSURF")
    dense.levels = levels
    basemesh.modifiers.move(len(basemesh.modifiers) - 1, 0)
    with bpy.context.temp_override(object=basemesh, active_object=basemesh):
        bpy.ops.object.modifier_apply(modifier=dense.name)
    height = co[:, 2].max()
    _relax_chest(basemesh, height)
    peak = _push(basemesh, armature, height)
    for obj in others:  # shells copied from the skin carry the same bulges under their thickness
        _push(obj, armature, height)  # shells keep the body's vertex groups
    assert 0.01 < peak < 0.04, f"muscle displacement {peak:.4f} m is implausible: bones not where expected"
    return peak


if __name__ == "__main__":
    # Self-check: a point on the front of a vertical bone at the biceps position rises; one behind does not.
    bones = {f"mixamorig:{s}{n}": (np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, 0.0]))
             for s in ("Left", "Right") for n in ("UpLeg", "Leg", "Arm", "ForeArm", "Shoulder")}
    pts = np.array([[0.0, -0.04, 0.45], [0.0, 0.04, 0.99]])
    nrm = np.array([[0.0, -1.0, 0.0], [0.0, 1.0, 0.0]])
    off = muscle_offsets(pts, nrm, bones)
    assert off[0, 1] < -0.012 and abs(off[1]).max() < 1e-3, off
    print("muscle self-check ok")
