"""Faceless head with the reference's own skull, jaw and neck outline.

The MPFB head is cut off at mid neck and new rings are extruded from the cut up to the crown,
so head, neck and body are one surface. The outline is read off the reference photos (source
pixels of the 896x1200 images, face features left out) and unprojected through the render camera.
"""
import math

import numpy as np

PROXIES = ("eyebrow", "eyelashes", "high-poly", "teeth")  # MPFB proxy objects named AequivAthlete.<proxy>

# (row, front x, back x) in ref-side.jpg, top to bottom; the nose and lips are flattened on purpose.
import headref   # the outline traced from the reference images by trace_head.py

# (row, front column, back column) in ref-side.jpg; the rows below the throat are the approved neck and shoulder line.
SIDE = headref.SIDE + ((245, 404, headref.SIDE[-1][2] + 10), (260, 404, headref.SIDE[-1][2] + 27))
# (row, half width) in ref-front.jpg, ears left out; below the jaw this is the neck.
FRONT = headref.FRONT + ((240, 32), (250, 50), (260, 64))
CUT_ROW = 236        # the MPFB neck is cut here, everything above is rebuilt
CENTRE_X = 448.5     # image column of the body's midline
RINGS = 140
BLEND = 0.044       # metres above the cut over which the neck eases into the outline
ROUND = 2.2


def make_faceless(basemesh):
    """Drop eyes, brows, lashes and teeth; the head itself is rebuilt later by `build_head`."""
    import bpy
    for o in list(bpy.data.objects):
        if o.name.startswith("AequivAthlete.") and any(k in o.name for k in PROXIES):
            bpy.data.objects.remove(o, do_unlink=True)


def unproject(cam, scene, column, row, axis, value):
    """World point under image pixel (column, row) on the plane point[axis] == value."""
    from mathutils import Vector
    frame = [cam.matrix_world @ v for v in cam.data.view_frame(scene=scene)]  # tr, br, bl, tl
    top_right, _, bottom_left, top_left = frame
    u, v = column / scene.render.resolution_x, row / scene.render.resolution_y
    on_frame = top_left + (top_right - top_left) * u + (bottom_left - top_left) * v
    assert cam.data.type == "ORTHO", "rays are taken as parallel"
    ray = cam.matrix_world.to_3x3() @ Vector((0.0, 0.0, -1.0))
    return on_frame + ray * ((value - on_frame[axis]) / ray[axis])


def outline(rig, cam, cam_z, p, place_camera, pose_for_view):
    """The reference outline in the rig's rest space: (z, front y, back y, half width) rising in z."""
    import bpy
    scene = bpy.context.scene

    def rest_of_posed(view):
        pose_for_view(p, view)
        place_camera(cam, cam_z, view, p)
        bpy.context.view_layer.update()
        bone = rig.pose.bones["mixamorig:Head"]
        posed = rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ rig.matrix_world.inverted()
        return posed, posed.inverted(), posed @ rig.matrix_world @ bone.bone.head_local

    _, back_to_rest, neck = rest_of_posed("side")
    side = []
    for row, front, back in SIDE:
        a = back_to_rest @ unproject(cam, scene, front, row, 0, 0.0)
        b = back_to_rest @ unproject(cam, scene, back, row, 0, 0.0)
        side.append(((a.z + b.z) / 2, a.y, b.y))
    _, back_to_rest, neck = rest_of_posed("front")
    front_view = []
    for row, half in FRONT:
        a = back_to_rest @ unproject(cam, scene, CENTRE_X - half, row, 1, neck.y)
        b = back_to_rest @ unproject(cam, scene, CENTRE_X + half, row, 1, neck.y)
        front_view.append(((a.z + b.z) / 2, abs(b.x - a.x) / 2))
    cut = (back_to_rest @ unproject(cam, scene, CENTRE_X, CUT_ROW, 1, neck.y)).z
    rows_by_z = [row for row, *_ in SIDE][::-1]
    side.sort()
    front_view.sort()
    zs, fy, by = (np.array(c) for c in zip(*side))
    wz, half = (np.array(c) for c in zip(*front_view))
    return zs, fy, by, np.interp(zs, wz, half), cut, np.array(rows_by_z, float)


def _smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


TRAP_LIFT = 0.041    # metres: the reference's shoulder slope sits ~25 ref-px (3.1 cm) higher than ours, measured by measure_head.py
TRAP_X = (0.07, 0.34)
TRAP_NECK = (0.06, 0.16)   # x range where the lift fades in, away from the neck column
TRAP_NECK_Z = 0.10         # metres below the cut over which the head's lift hands over to the body's   # |x| over which the lift fades out, from full at the neck to none at the shoulder tip
TRAP_Z = (0.26, 0.04)   # metres below the cut where the lift is none ... full


def lift_trapezius(bm, cut):
    """Raise the neck-shoulder slope (trapezius) as measured against the reference; the arms and the body below stay."""
    for v in bm.verts:
        c = v.co
        wx = 1.0 - _smooth((abs(c.x) - TRAP_X[0]) / (TRAP_X[1] - TRAP_X[0]))
        # below the cut the neck column keeps its original height (a longer visible neck); above the cut, the head, nothing changes
        wx *= 1.0 - (1.0 - _smooth((abs(c.x) - TRAP_NECK[0]) / (TRAP_NECK[1] - TRAP_NECK[0]))) * (1.0 - _smooth((c.z - (cut - TRAP_NECK_Z)) / TRAP_NECK_Z))
        wz = _smooth((c.z - (cut - TRAP_Z[0])) / (TRAP_Z[0] - TRAP_Z[1]))
        c.z += TRAP_LIFT * wx * wz


# ---- neck and jaw detail (metres). Positions come from the measured build: cut z 1.640, chin z ~1.685, neck half width ~0.05.
SCM = (0.052, 1.690, 0.010, 1.540)   # sternocleidomastoid cord: top (x, z) behind the jaw angle -> bottom (x, z) at the notch
SCM_AMP, SCM_W = 0.0065, 0.0130      # soft: 6.5 mm high, 1.3 cm wide
THROAT_AMP, THROAT_W = -0.0030, 0.020   # the hollow between the two cords
NUCHAL_AMP, NUCHAL_W = -0.0035, 0.010   # the groove down the back of the neck


def _gauss(d, w):
    return math.exp(-(d / w) ** 2)


# ---- upper back and throat, fitted to the target's measured contour (measure_target.py, rows 300-420 below the crown):
# the target's extra mass sits on the upper back (trapezius belly) z 1.41-1.57, not at the nape, and fades out slowly towards the lower back.
HUMP = 0.050                         # metres back
HUMP_Z = (1.625, 1.55, 1.40, 1.15)   # none at the nape -> full -> full -> none (a long, soft fade, so it reads as a rounded back and not a bump)
HUMP_X = (0.05, 0.22)                # full inside, none outside
THROAT = 0.012                       # metres back (on top of NECK_THROAT)
THROAT_Z = (1.69, 1.67, 1.62, 1.57)


def _band(z, knots):
    a, b, c, d = knots
    return min(_smooth((a - z) / (a - b)), _smooth((z - d) / (c - d)))


def warp_neck(bm):
    for v in bm.verts:
        c = v.co
        wx = 1.0 - _smooth((abs(c.x) - HUMP_X[0]) / (HUMP_X[1] - HUMP_X[0]))
        if wx <= 0.0:
            continue
        t = _smooth((c.y + 0.09) / 0.15)                 # 0 at the throat, 1 at the back
        wt = 1.0 - _smooth((abs(c.x) - 0.05) / 0.05)     # the throat shift only near the midline
        c.y += (THROAT * wt * _band(c.z, THROAT_Z)) * (1 - t) + (HUMP * wx * _band(c.z, HUMP_Z)) * t


# ---- contour fit, read off the target one image row at a time (measure2.py, profile view): metres to move the surface at a height z.
# Image row rr below the crown is z = 1.934 - 0.001124 * rr (camera centre z 1.66, ortho 0.598 m over 700 px, fitted scale 0.76).
# + is backwards. Only the nape and upper back: the head and the neck column are computed by head_surface().
FIT_BACK = ((1.700, 0.0), (1.687, 0.0073), (1.676, 0.0118), (1.664, 0.0246), (1.653, 0.0386), (1.642, 0.0475), (1.631, 0.0526),
            (1.619, 0.0536), (1.608, 0.0502), (1.597, 0.0479), (1.586, 0.0401), (1.574, 0.0338), (1.563, 0.0198), (1.552, 0.0122),
            (1.541, 0.0064), (1.529, 0.0044), (1.518, 0.0053), (1.507, 0.0016), (1.496, -0.0003), (1.484, -0.0037), (1.473, -0.0064),
            (1.462, -0.0052), (1.451, -0.0044), (1.439, -0.0045), (1.30, 0.0))


def _dense(table, sigma):
    """The table sampled every millimetre and blurred by `sigma` metres, so the knots leave no creases in the surface."""
    zs = np.arange(1.0, 1.80, 0.001)
    kz, kv = zip(*table)
    raw = np.interp(zs, kz[::-1], kv[::-1])
    half = int(round(4 * sigma / 0.001))
    k = np.exp(-0.5 * ((np.arange(-half, half + 1) * 0.001) / sigma) ** 2)
    k /= k.sum()
    return zs, np.convolve(np.pad(raw, half, mode="edge"), k, mode="valid")


BACK_DENSE = _dense(FIT_BACK, 0.008)
FIT_ROUNDS = 10          # smoothing passes over the neck region, so the flare under the skull has no hard edge
BACK_SPREAD = 0.24      # the upper-back mass is a bell, full on the midline and gone 24 cm out
FIT_SMOOTH = (1.50, 1.665, 0.30)   # z range and half width in which the fitted surface is smoothed once more


def fit_contour(bm, centre):
    """Move the nape and upper back to the target's contour, fading out over the side of the neck and the trapezius ridge."""
    for v in bm.verts:
        c = v.co
        if 1.3 < c.z < 1.70:
            t = _smooth((c.y - (centre - 0.05)) / 0.11)      # gradual: a hard front/back split left folds down the side of the neck
            c.y += float(np.interp(c.z, *BACK_DENSE)) * t * (1.0 - _smooth(abs(c.x) / BACK_SPREAD))


# ---- the head and neck column as one soft shape: an egg (skull + jaw) that overhangs a neck column, joined with a fillet.
# The jaw line is where the egg meets the neck, so it is soft and still casts its own shading; nothing is carved.
# Egg half width by z in the target's front view (ref/mal_b.png, scaled to the back view); above the first knot the back view's width is used.
EGG_HALF = ((1.780, 0.0865), (1.753, 0.0800), (1.736, 0.0750), (1.728, 0.0717), (1.716, 0.0640), (1.706, 0.0516), (1.698, 0.0420), (1.689, 0.0258), (1.684, 0.0))
EGG_BACK = ((1.720, 0.080), (1.684, 0.000))     # the egg's underside ends inside the neck
NECK_HALF, NECK_FRONT = 0.0635, -0.0440         # the neck column under the jaw
JOIN = 0.044            # metres above the cut where the body's neck and shoulder slope have run into the column
FILLET = 0.008          # metres over which egg and neck flow together
JAW_RISE = ((-0.085, 0.09), (-0.008, 0.46))     # the jaw line climbs towards the ear: from this depth y on, metres up per metre back
NECK_INSET = 0.007      # metres the neck lies inside the jaw's back corner, so the rising line shows
SOFT = 0.0038           # blur along each column: rounds the chin edge and the crease under the jaw


def _ray(angle, axis, front, back, half):
    """Distance from (0, axis) to the far side of the rounded section, 0 where the ray misses it. `half` may be a function of depth y."""
    c, s = math.cos(angle), math.sin(angle)
    mid, deep = (front + back) / 2, (back - front) / 2
    if deep < 1e-4:
        return 0.0
    r = np.linspace(0.0, 0.16, 641)
    half = half(axis + r * s) if callable(half) else np.full(len(r), half)
    inside = (half > 1e-4) & (np.abs(r * c / np.maximum(half, 1e-4)) ** ROUND + np.abs((axis + r * s - mid) / deep) ** ROUND <= 1.0)
    return float(r[np.flatnonzero(inside)[-1]]) if inside.any() else 0.0


def _jaw_rise(y, z):
    """How much higher the underside of the jaw lies at depth y; gone again up on the skull."""
    up = sum(slope * 0.008 * np.logaddexp(0.0, (y - start) / 0.008) for start, slope in JAW_RISE)
    return up * (1.0 - _smooth((z - 1.735) / 0.065))


def head_column(angle, start, axis_of, n):
    """`n` points (r, z) evenly spaced from the neck cut (`start` = r, z) over neck, jaw and skull to the crown."""
    import targetref
    sz, fy, by = (np.array(c)[::-1] for c in zip(*targetref.SIDE))
    hz, hw = (np.array(c)[::-1] for c in zip(*targetref.HALF))
    ez, ew = (np.array(c)[::-1] for c in zip(*EGG_HALF))
    bz, bb = (np.array(c)[::-1] for c in zip(*EGG_BACK))
    ew[-1] = np.interp(ez[-1], hz, hw)
    r0, z0 = start
    zs = np.linspace(z0, sz[-1], 600)
    spread = float(np.interp(z0, hz, hw)) - NECK_HALF
    inset = NECK_INSET * (1.0 - _smooth((math.sin(angle) - 0.25) / 0.6))      # none at the nape: the jaw line fades out behind the ear
    rs, gap = [], None
    for z in zs:
        axis = axis_of(z)
        front, back = float(np.interp(z, sz, fy)), float(np.interp(z, sz, by))
        wide = float(np.interp(z, hz, hw)) if z > 1.690 else NECK_HALF
        column = NECK_HALF + max(wide - NECK_HALF, 0.0) * _smooth((z - 1.70) / 0.09)      # widens evenly up inside the skull, no ring under the jaw
        throat = NECK_FRONT + (front - NECK_FRONT) * _smooth((z - 1.70) / 0.08)      # higher up the column takes the skull's own shape, inside it
        neck = max(_ray(angle, axis, throat, back, column) - max(inset * _smooth((z - 1.70) / 0.06), 1.4 * FILLET * _smooth((z - 1.735) / 0.055)), 0.0) if z < 1.80 else 0.0   # by 1.80 it lies well inside the skull

        def egg_half(y):
            low = z - _jaw_rise(y, z)
            up = np.sqrt(np.maximum(low - ez[0], 0.0))      # by the root of the height: a round bottom, no point
            return np.where(low >= ez[-1], np.interp(low, hz, hw), np.where(low > ez[0], np.interp(up, np.sqrt(ez - ez[0]), ew), 0.0))

        egg = _ray(angle, axis, front, min(back, float(np.interp(z, bz, bb))) if z < bz[-1] else back, egg_half)
        h = max(FILLET - abs(egg - neck), 0.0) / FILLET
        r = max(egg, neck) + h * h * FILLET / 4 * (egg > 0 and neck > 0)
        slope = max(0.0, float(np.interp(z, hz, hw)) - NECK_HALF) / spread if z < 1.690 else 0.0      # the target's shoulder slope
        w = 1.0 - (slope + max(0.0, 1.0 - (z - z0) / JOIN)) / 2      # halfway to a straight line: the body's rim is a little wider than the target there
        gap = r0 - r if gap is None else gap      # what the body's rim sticks out beyond the column, faded out upwards
        rs.append(r + gap * (1.0 - w))
    rs = np.array(rs)
    rs[-1] = 0.0
    # blur and resample by length along the column, so the near-flat underside of the chin gets as many points as the rest
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(rs), np.diff(zs)))])
    step = 0.0005
    t = np.arange(0.0, s[-1], step)
    r, z = np.interp(t, s, rs), np.interp(t, s, zs)
    pad = int(5 * SOFT / step)
    r = np.concatenate([2 * r[0] - r[pad:0:-1], r, -r[-2:-pad - 2:-1]])     # mirrored through the crown, so the top is round
    z = np.concatenate([2 * z[0] - z[pad:0:-1], z, z[-2:-pad - 2:-1]])
    k = np.exp(-0.5 * (np.arange(-pad, pad + 1) * step / SOFT) ** 2)
    k /= k.sum()
    r, z = np.convolve(r, k, "valid"), np.convolve(z, k, "valid")
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))])
    t = np.linspace(0.0, s[-1], n)
    return np.interp(t, s, r), np.interp(t, s, z)


def neck_detail(bm, centre_y):
    """Soft neck cords, throat hollow and nuchal groove, as small displacements along the surface normal."""
    bm.normal_update()
    x0, z0, x1, z1 = SCM
    moves = {}
    for v in bm.verts:
        c = v.co
        if not (1.50 < c.z < 1.78 and abs(c.x) < 0.13):
            continue
        front = c.y < centre_y(c.z)
        amount = 0.0
        if front and c.z < 1.70:
            t = (c.z - z1) / (z0 - z1)                      # 0 at the notch, 1 at the jaw
            if 0.0 < t < 1.0:
                cx = x1 + (x0 - x1) * t
                fade = _smooth(t / 0.35) * _smooth((1 - t) / 0.2)
                amount += SCM_AMP * _gauss(abs(c.x) - cx, SCM_W) * fade
                amount += THROAT_AMP * _gauss(c.x, THROAT_W) * _smooth(t / 0.3) * _smooth((1 - t) / 0.15)
        if not front and 1.585 < c.z < 1.69:
            amount += NUCHAL_AMP * _gauss(c.x, NUCHAL_W) * _smooth((c.z - 1.585) / 0.03) * _smooth((1.69 - c.z) / 0.03)
        if amount:
            moves[v] = v.normal * amount
    for v, m in moves.items():
        v.co += m


def build_head(body, shape):
    """Cut the neck at `cut` and extrude the rim up along the outline to the crown."""
    import bmesh
    from mathutils import Vector

    zs, fy, by, half, cut, rows = shape
    metres = (zs[-1] - zs[0]) / (rows[0] - rows[-1])     # one image pixel
    head = body.vertex_groups["mixamorig:Head"].index
    skin = body.vertex_groups["body"].index
    bm = bmesh.new()
    bm.from_mesh(body.data)
    deform = bm.verts.layers.deform.active
    lift_trapezius(bm, cut)
    warp_neck(bm)
    fit_contour(bm, float(np.interp(cut, zs, (fy + by) / 2)))
    uv = bm.loops.layers.uv.active
    for dz in (0.0, -0.02, -0.04, -0.06, -0.08, -0.10, -0.12):
        ys_ = [v.co.y for v in bm.verts if abs(v.co.x) < 0.02 and abs(v.co.z - (cut + dz)) < 0.004]
        if ys_:
            print(f"NECKLINE dz {dz:+.2f}: front {min(ys_):+.4f} back {max(ys_):+.4f} centre {(min(ys_) + max(ys_)) / 2:+.4f}")
    print(f"TABLE at cut: front {float(np.interp(cut, zs, fy)):+.4f} back {float(np.interp(cut, zs, by)):+.4f}; at chin row: front {float(np.interp(cut + 0.045, zs, fy)):+.4f} back {float(np.interp(cut + 0.045, zs, by)):+.4f}")
    faces = [f for f in bm.faces
             if all(v[deform].get(skin, 0) > 0.5 and abs(v.co.x) < 0.17 and v.co.z > cut - 0.04 for v in f.verts)]
    geom = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0.0, 0.0, cut), plane_no=(0.0, 0.0, 1.0),
                                 clear_outer=True)
    rim = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
    ends = [v for e in rim for v in e.verts]
    assert rim and all(ends.count(v) == 2 for v in set(ends)), f"neck cut is not a closed loop: {len(rim)} edges"

    ry = [v.co.y for v in set(ends)]
    print(f"RIM y {min(ry):.4f}..{max(ry):.4f} half {max(abs(v.co.x) for v in set(ends)):.4f} | table at cut front {float(np.interp(cut, zs, fy)):.4f} back {float(np.interp(cut, zs, by)):.4f} half {float(np.interp(cut, zs, half)):.4f}; metres/row {(zs[-1] - zs[0]) / (rows[0] - rows[-1]):.5f}")
    # The target was measured in the render pose, where the neck and head bones are tilted a few degrees, so the columns are
    # laid out in that pose and taken back to rest through each vertex's own skinning matrix.
    rig = body.find_armature()
    names = {g.index: g.name for g in body.vertex_groups}
    posed = {b.name: np.array(rig.matrix_world @ b.matrix @ b.bone.matrix_local.inverted() @ rig.matrix_world.inverted()) for b in rig.pose.bones}

    def skinning(weights):
        pairs = [(w, posed[names[g]]) for g, w in weights.items() if names[g] in posed and w > 0]
        return sum(w * m for w, m in pairs) / sum(w for w, _ in pairs)

    at = {v: skinning(dict(v[deform])) @ np.array((*v.co, 1.0)) for v in set(ends)}      # the rim in the render pose
    rest_y0 = (min(ry) + max(ry)) / 2
    y0 = (min(p[1] for p in at.values()) + max(p[1] for p in at.values())) / 2
    axis_of = lambda z: y0 * (1.0 - _smooth((z - cut) / 0.08))     # the columns' axis: middle of the neck, then middle of the skull
    rim_verts = set(ends)
    columns = {}
    for v in rim_verts:
        x, y, z, _ = at[v]
        off = y - axis_of(z)
        angle = math.atan2(off, x)
        columns[v] = (angle, dict(v[deform]), head_column(angle, (math.hypot(x, off), z), axis_of, RINGS + 1))
    edges, new_faces, base = rim, [], columns
    for ring in range(1, RINGS + 1):
        out = bmesh.ops.extrude_edge_only(bm, edges=edges)["geom"]
        verts = {g for g in out if isinstance(g, bmesh.types.BMVert)}
        new_faces += [g for g in out if isinstance(g, bmesh.types.BMFace)]
        edges = [g for g in out if isinstance(g, bmesh.types.BMEdge) and g.is_boundary and all(v in verts for v in g.verts)]
        above = {}
        for v in verts:
            above[v] = base[next(o for e in v.link_edges for o in (e.other_vert(v),) if o in base)]
        for v, (angle, weights, (r, z)) in above.items():
            zz = float(z[ring])
            ease = _smooth((zz - cut) / BLEND)
            v[deform].clear()
            for group, w in weights.items():
                v[deform][group] = w * (1 - ease)
            v[deform][head] = v[deform].get(head, 0.0) + ease
            v[deform][skin] = 1.0
            target = np.array((r[ring] * math.cos(angle), axis_of(zz) + r[ring] * math.sin(angle), zz, 1.0))
            v.co = Vector(np.linalg.solve(skinning(dict(v[deform])), target)[:3])
        base = above
    top = sum(v.co.z for v in base) / len(base)
    bmesh.ops.pointmerge(bm, verts=list(base), merge_co=sum((v.co for v in base), Vector()) / len(base))
    new_faces = [f for f in new_faces if f.is_valid]
    if uv:
        for f in new_faces:
            for loop in f.loops:
                loop[uv].uv = (0.0, 0.0)   # no baked grooves or hair on the new head

    def smooth(verts, rounds):
        for _ in range(rounds):
            bmesh.ops.smooth_vert(bm, verts=verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    smooth(list({v for f in new_faces for v in f.verts}), 2)
    smooth([v for v in bm.verts if abs(v.co.x) < 0.18 and cut - 0.02 < v.co.z < cut + 0.03], 8)   # the join
    smooth([v for v in bm.verts if FIT_SMOOTH[0] < v.co.z < FIT_SMOOTH[1] and abs(v.co.x) < FIT_SMOOTH[2]], FIT_ROUNDS)
    smooth([v for v in bm.verts if 1.615 < v.co.z < 1.675 and v.co.y > rest_y0 and abs(v.co.x) < 0.13], 40)   # no seam across the nape
    neck_detail(bm, lambda z: rest_y0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True      # the rings must not show as bands
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    print(f"HEAD rebuilt: rim {len(rim)} edges, neck cut z={cut:.3f}, crown z={top:.3f}")


if __name__ == "__main__":
    assert _ray(0.0, 0.0, -0.1, 0.1, 0.07) == 0.07 and _ray(0.0, 0.3, -0.1, 0.1, 0.07) == 0.0
    rr, zz = head_column(-math.pi / 2, (0.07, 1.640), lambda z: 0.025 * (1.0 - _smooth((z - 1.64) / 0.08)), 141)   # the face column
    assert abs(rr[-1]) < 1e-3 and 1.92 < zz[-1] < 1.936, (rr[-1], zz[-1])
    chin = rr[(zz > 1.69) & (zz < 1.72)].max()
    throat = rr[(zz > 1.665) & (zz < 1.675)].min()
    assert 0.10 < chin < 0.135 and chin - throat > 0.03, (chin, throat)       # the chin overhangs the neck
    print("faceless self-check ok")
