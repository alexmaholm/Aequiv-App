"""Muscles as soft rounded volumes: each is a closed outline that swells outward, so neighbours meet in a soft clear furrow.

Outlines are traced from the user's target pictures (tracegrid.py) in the render pose, in metres:
 front / back : (distance from the midline, height)      arm : (0 shoulder .. 1 elbow, degrees around the bone: 0 front, 90 outer, 180 back)
The target's back picture shows a chest by mistake, so the back follows real anatomy in the same style.
"""
import os

import numpy as np
from mathutils import Vector

STRENGTH = float(os.environ.get("PLATES", "1.0"))
ARM_R = 0.055          # m, radius used to unroll the arm
EDGE = 0.003           # m, roundness of the furrow at a border
FURROW, FURROW_W = 0.0035, 0.007      # m, extra depth and half width along every border
SOFTEN = 4             # smoothing rounds on the displacement, so no ridge or corner is left

# name: (view, height m, distance from the border to full height m, outline)
# The pec's lower border follows the shadow under it in ref/mal_c.png (front) and mal_b.png (3/4), laid onto the body through the render
# (z 1.42-1.43 at the sternum, 1.41-1.42 under the middle); it lay 2-3 cm lower, so the chest had no lower edge. The inner border stays
# 1 cm off the midline, so the sternum lies in a valley between the two plates.
PLATES = {
    "pec": ("front", 0.014, 0.042, [(0.010, 1.545), (0.030, 1.580), (0.085, 1.590), (0.135, 1.578), (0.165, 1.535), (0.182, 1.475),
                                     (0.178, 1.458), (0.147, 1.429), (0.103, 1.421), (0.058, 1.426), (0.020, 1.432), (0.010, 1.455)]),
    "trapezius": ("back", 0.009, 0.028, [(0.003, 1.690), (0.045, 1.660), (0.100, 1.628), (0.170, 1.604), (0.176, 1.582), (0.118, 1.556),
                                          (0.078, 1.512), (0.044, 1.425), (0.003, 1.320)]),
    "infraspinatus": ("back", 0.006, 0.026, [(0.080, 1.500), (0.120, 1.550), (0.174, 1.574), (0.188, 1.530), (0.160, 1.482), (0.108, 1.440),
                                              (0.062, 1.440)]),
    "teres": ("back", 0.005, 0.018, [(0.070, 1.430), (0.112, 1.434), (0.162, 1.474), (0.190, 1.515), (0.194, 1.470), (0.155, 1.424), (0.095, 1.402)]),
    "lat": ("back", 0.012, 0.036, [(0.044, 1.410), (0.092, 1.396), (0.152, 1.416), (0.192, 1.455), (0.192, 1.380), (0.168, 1.290),
                                    (0.122, 1.200), (0.062, 1.130), (0.040, 1.150), (0.036, 1.280)]),
    "erector": ("back", 0.006, 0.014, [(0.004, 1.330), (0.030, 1.330), (0.033, 1.150), (0.046, 1.060), (0.006, 1.050)]),
    "abs 1": ("front", 0.004, 0.013, [(0.003, 1.373), (0.040, 1.376), (0.074, 1.366), (0.086, 1.347), (0.045, 1.341), (0.003, 1.341)]),
    "abs 2": ("front", 0.006, 0.020, [(0.003, 1.337), (0.045, 1.337), (0.086, 1.342), (0.090, 1.302), (0.083, 1.272), (0.045, 1.270), (0.003, 1.274)]),
    "abs 3": ("front", 0.006, 0.020, [(0.003, 1.270), (0.045, 1.266), (0.083, 1.268), (0.083, 1.235), (0.073, 1.204), (0.042, 1.201), (0.003, 1.205)]),
    "abs 4": ("front", 0.004, 0.022, [(0.020, 1.198), (0.045, 1.197), (0.071, 1.199), (0.070, 1.150), (0.055, 1.090), (0.003, 1.080), (0.003, 1.150),
                                        (0.018, 1.168)]),
    "abs side": ("front", 0.005, 0.024, [(0.094, 1.300), (0.128, 1.308), (0.160, 1.280), (0.165, 1.200), (0.150, 1.120), (0.080, 1.110), (0.078, 1.185),
                                          (0.089, 1.235)]),
    # the deltoid reaches up over the shoulder, so from the side the cap has its own round top as in ref/mal_a.png; it stopped lower and left a flat slope
    # the front border meets the pec's outer border (measured in these coordinates), so no flat strip splits the cap off the chest as a ball;
    # the back border lies behind the side view's rim, so the cap rolls over the back of the shoulder as in ref/mal_a.png
    "deltoid": ("arm", 0.007, 0.040, [(-0.36, -45), (-0.46, 10), (-0.52, 60), (-0.56, 105), (-0.58, 150), (-0.45, 200), (-0.20, 215), (0.05, 212),
                                       (0.24, 196), (0.40, 145), (0.52, 92), (0.44, 55), (0.36, 15), (0.26, -20), (0.16, -45), (0.08, -35), (0.02, -29),
                                       (-0.08, -25), (-0.15, -24), (-0.24, -31)]),
    "biceps": ("arm", 0.004, 0.026, [(0.38, 18), (0.48, 50), (0.62, 62), (0.82, 50), (0.95, 15), (0.95, -20), (0.80, -50), (0.58, -58), (0.42, -40)]),
    "triceps outer": ("arm", 0.003, 0.026, [(0.36, 168), (0.48, 130), (0.58, 106), (0.70, 112), (0.78, 138), (0.64, 164), (0.48, 180)]),
    "triceps long": ("arm", 0.003, 0.026, [(0.28, 200), (0.46, 186), (0.66, 170), (0.82, 188), (0.74, 225), (0.50, 238), (0.34, 228)]),
}
# name: (view, height m, half width m, points): collarbone and the two neck cords that meet at the notch
RIDGES = {
    "collarbone": ("front", 0.0065, 0.0080, [(0.016, 1.586), (0.055, 1.594), (0.105, 1.602), (0.160, 1.606)]),
    "neck cord": ("front", 0.0040, 0.008, [(0.054, 1.672), (0.036, 1.628), (0.013, 1.588)]),
    "abs rib 1": ("front", 0.0040, 0.0085, [(0.160, 1.390), (0.118, 1.366)]),
    "abs rib 2": ("front", 0.0040, 0.0085, [(0.156, 1.362), (0.112, 1.338)]),
    "abs rib 3": ("front", 0.0040, 0.0085, [(0.150, 1.334), (0.107, 1.312)]),
    "hollow above the collarbone": ("front", -0.0060, 0.011, [(0.052, 1.618), (0.085, 1.626), (0.115, 1.630)]),
    # the fold under the pec: in ref/mal_c.png and mal_b.png a short dark band right under the lower border, so the chest reads as two plates
    "under the pec": ("front", -0.0035, 0.008, [(0.020, 1.428), (0.058, 1.421), (0.103, 1.416), (0.147, 1.424), (0.175, 1.452)]),
    "nipple": ("front", 0.0040, 0.0065, [(0.111, 1.447), (0.115, 1.447)]),       # ref/mal_c.png, mapped onto the body through the render (|x| 0.107-0.118, z 1.446-1.449)
}
# old bumps and creases in the base mesh to iron out: (|x|, z, radius, smoothing rounds)
IRON = [(0.115, 1.415, 0.055, 120), (0.183, 1.415, 0.030, 60)]
NIPPLE, NIPPLE_R = (0.122, 1.427), 0.034      # the mesh is too dense there to smooth, so the patch is replaced by a fitted surface
# the chest's front outline: (z, y). Traced in the old target profile, then corrected by the gaps to ref/mal_a.png in its own view (meas.py,
# camera 80): the old one stood out 1 cm too far at the bottom and lay 1 cm too far back at the top, so the pec read as a heavy, sagging mass
CHEST = ((1.603, -0.062), (1.590, -0.079), (1.575, -0.095), (1.560, -0.110), (1.538, -0.126), (1.507, -0.147), (1.470, -0.159),
         (1.445, -0.160))       # below 1.445 the reference picture ends: the band under the pec moves as much as its lowest part, so the fold keeps its depth
CHEST_MAX = 0.022      # m, most the outline may be moved
# the back's outline, drawn in towards the photo reference (ref-side.jpg): almost upright over the shoulder blades, with an even slope down from
# the nape. Drawing in only the part below the blades left a round hill right under the neck, which read as a hunchback.
BACK = ((1.680, 0.0890), (1.660, 0.0970), (1.640, 0.1060), (1.620, 0.1140), (1.600, 0.1210), (1.580, 0.1270), (1.560, 0.1310), (1.540, 0.1335), (1.520, 0.1345),
        (1.500, 0.1345), (1.480, 0.1330), (1.460, 0.1310), (1.440, 0.1280), (1.420, 0.1245), (1.380, 0.1170), (1.340, 0.1080), (1.300, 0.0970), (1.260, 0.0835),
        (1.220, 0.0720), (1.180, 0.0660))
BACK_MAX = 0.045
# the top of the shoulder between the neck and the cap, lowered to the reference's back view (ref/mal_c.png): (distance from the midline, drop m).
# It ran out almost flat to the cap, so the cap had no round top of its own.
SHELF = ((0.090, 0.0), (0.100, 0.0037), (0.120, 0.0086), (0.140, 0.0150), (0.160, 0.0195), (0.180, 0.0140), (0.200, 0.0050), (0.215, 0.0020), (0.230, 0.0))

# the back of the shoulder, pushed straight back so the cap and not the upper back makes the outline behind the shoulder (ref/mal_a.png).
# agg82 did this with a ridge around the arm whose weight stopped sharply 11-13 cm from the arm bone and at up-facing skin, so the back
# showed a frame of edges across the shoulder blades. This is one smooth hill instead: (z, |x| of the skin that makes the 80 degree view's
# back edge, m to push before smoothing), tuned until meas.py's outlines matched agg82 (within 2 mm behind the shoulder, closer at its top).
# agg84: the lowest rows cut where that edge sat 1-4 mm outside mal_a, the hill widened toward the spine so its inner slope no longer
# drew a line across the upper back, and held under the side profile (side_room) so the wider hill does not hump it.
SHOULDER_BACK = ((1.47, 0.27, 0.0), (1.48, 0.26, 0.0012), (1.49, 0.25, 0.0035), (1.50, 0.24, 0.009), (1.51, 0.235, 0.018), (1.52, 0.23, 0.026),
                 (1.53, 0.215, 0.042), (1.54, 0.21, 0.0552), (1.55, 0.20, 0.0564), (1.56, 0.195, 0.0564), (1.57, 0.19, 0.0513), (1.58, 0.17, 0.0577),
                 (1.59, 0.16, 0.0564), (1.60, 0.17, 0.0471), (1.61, 0.15, 0.0437), (1.62, 0.14, 0.0276), (1.63, 0.12, 0.0161), (1.64, 0.11, 0.008),
                 (1.65, 0.10, 0.0023), (1.66, 0.10, 0.0))
SHOULDER_IN, SHOULDER_OUT = 0.12, 0.04       # m, half widths toward the spine (wide, so the shoulder blade rises into the cap) and out over the arm
SHOULDER_ROOM = 0.002    # m the push may take skin past the side profile (the furthest-back skin of its height): the wide hill must not hump it
SHOULDER_SOFTEN = 20   # smoothing rounds on the push: with fewer, its top still drew a soft line across the upper back


def shoulder_back(flat, nor):
    """How far (m) to push each vertex straight back: a smooth hill over the back of the shoulder, only on skin that faces back."""
    zs, centres, amounts = np.array(SHOULDER_BACK).T
    centre = np.interp(flat[:, 1], zs, centres)
    amount = np.interp(flat[:, 1], zs, amounts, left=0.0, right=0.0)
    dx = flat[:, 0] - centre
    return amount * np.exp(-(dx / np.where(dx < 0, SHOULDER_IN, SHOULDER_OUT)) ** 2) * smoothstep((nor[:, 1] + 0.10) / 0.60)


def soft_cap(push, room):
    """push, smoothly held under room (both m): about push while it is well below room, never above it."""
    return push / (1.0 + (push / np.maximum(room, 1e-6)) ** 4) ** 0.25


def side_room(body, keep):
    """How far (m) each vertex may move straight back before it passes the side profile of its height by SHOULDER_ROOM."""
    import project
    pos = np.array(project._posed(body)[0])
    zs = np.arange(1.40, 1.76, 0.01)
    profile = np.array([pos[keep & (np.abs(pos[:, 2] - z) < 0.005), 1].max(initial=-1.0) for z in zs])
    return np.maximum(np.interp(pos[:, 2], zs, profile) + SHOULDER_ROOM - pos[:, 1], 0.0)


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def curve(points, closed, steps=8):
    """Catmull-Rom through the points, so borders are curves and not straight pieces."""
    p = np.array(points, float)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        pick = (lambda k: p[k % n]) if closed else (lambda k: p[min(max(k, 0), n - 1)])
        a, b, c, d = pick(i - 1), pick(i), pick(i + 1), pick(i + 2)
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out if closed else out + [p[-1]])


def distance(q, line, closed):
    """Distance from each point to the line; with a closed line, negative outside it."""
    best, inside = np.full(len(q), 1e9), np.zeros(len(q), bool)
    ends = np.roll(line, -1, axis=0) if closed else line[1:]
    for a, b in zip(line, ends):
        d = b - a
        h = np.clip((q - a) @ d / max(d @ d, 1e-12), 0.0, 1.0)
        best = np.minimum(best, np.linalg.norm(q - a - h[:, None] * d, axis=1))
        crosses = (a[1] > q[:, 1]) != (b[1] > q[:, 1])
        inside ^= crosses & (q[:, 0] < a[0] + (q[:, 1] - a[1]) * d[0] / (d[1] if d[1] else 1e-12))
    return np.where(inside, best, -best) if closed else best


def swell(d, height, reach):
    """Height over the skin at distance d inside the border: a soft start, then a rounded top."""
    t = np.clip(EDGE * np.logaddexp(0.0, d / EDGE) / reach, 0.0, 1.0)
    return height * (1.0 - (1.0 - t) ** 2)


def furrow(d):
    """Depth of the furrow at distance d inside the nearest volume; it fills narrow gaps, so no ridge is left between neighbours."""
    return FURROW * np.exp(-(np.maximum(d, 0.0) / FURROW_W) ** 2) * smoothstep((d + 0.018) / 0.013)


def _smooth(values, i, j, count, rounds, weight=1.0):
    v = values.copy()
    a, b, n = np.r_[i, j], np.r_[j, i], len(v)
    for _ in range(rounds):
        total = (np.bincount(a, v[b], n) if v.ndim == 1 else np.stack([np.bincount(a, v[b, k], n) for k in range(v.shape[1])], 1))
        v = v + weight * (total / count - v)
    return v


def _links(me):
    """Both ends of every edge, and how many neighbours each vertex has."""
    edges = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", edges)
    i, j = edges.reshape(-1, 2).T
    return i, j, np.maximum(np.bincount(np.r_[i, j], minlength=len(me.vertices)), 1).astype(float)


def _fit_outline(body, name, table, sign, most, counted, window, links):
    """Bring the profile outline (sign -1 front, +1 back) onto the target's, the whole area moving together."""
    import project
    me = body.data
    pos = np.array(project._posed(body)[0])
    co = np.empty(len(pos) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    zs, want = np.array(table)[::-1].T
    have = np.array([sign * (sign * pos[counted & (np.abs(pos[:, 2] - z) < 0.004), 1]).max() for z in zs])
    move = np.clip(want - have, -most, most)
    co[:, 1] += _smooth(np.interp(pos[:, 2], zs, move) * window(pos), *links, 8)
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    print(f"{name} outline moved mm", dict(zip(zs.tolist(), np.round(move * 1000, 1).tolist())))


def _even_weights(body, patch, smooth):
    """Uneven bone weights crumple a smooth patch as soon as the figure is posed, so they are spread out as well."""
    groups = [g for g in body.vertex_groups if g.name.startswith("mixamorig:")]
    column = {g.index: k for k, g in enumerate(groups)}
    table = np.zeros((len(patch), len(groups)))
    for row, v in enumerate(patch):
        for g in body.data.vertices[v].groups:
            if g.group in column:
                table[row, column[g.group]] = g.weight
    table = smooth(table)
    for k in np.flatnonzero(table.max(0) > 1e-4):
        for row, v in enumerate(patch):
            groups[k].add([int(v)], float(table[row, k]), "REPLACE")


def clean_nipples(body, i, j):
    """Replace the folded, very dense skin around each nipple with a smooth surface fitted to the chest around it."""
    import armlines
    import project
    me = body.data
    pos = np.array(project._posed(body)[0])
    rest, _, arm = armlines._mesh_arrays(body)
    trunk = 1.0 - smoothstep((arm - 0.45) / 0.45)
    skin = np.array([any(g.group == body.vertex_groups["body"].index for g in v.groups) for v in me.vertices])
    for sx in (1.0, -1.0):
        dx, dz = rest[:, 0] * sx - NIPPLE[0], pos[:, 2] - NIPPLE[1]
        r = np.hypot(dx, dz)
        patch = np.flatnonzero(skin & (r < NIPPLE_R * 1.9) & (pos[:, 1] < 0))     # unfold the crumpled skin first
        local = np.full(len(rest), -1)
        local[patch] = np.arange(len(patch))
        both = (local[i] >= 0) & (local[j] >= 0)
        a, b = local[i[both]], local[j[both]]
        spread = np.maximum(np.bincount(np.r_[a, b], minlength=len(patch)), 1).astype(float)[:, None]
        loose = smoothstep((NIPPLE_R * 1.75 - r[patch]) / 0.010)[:, None]
        rest[patch] = _smooth(rest[patch], a, b, spread, 1500, loose)
        _even_weights(body, patch, lambda w: _smooth(w, a, b, spread, 1500, loose))
        dx = rest[:, 0] * sx - NIPPLE[0]
        terms = np.stack([dx ** a * dz ** b for a in range(4) for b in range(4 - a)], 1)
        ring = skin & (r > NIPPLE_R * 0.9) & (r < NIPPLE_R * 2) & (dz > -0.028) & (pos[:, 1] < -0.05)
        fit = np.linalg.lstsq(terms[ring], rest[ring, 1], rcond=None)[0]
        inside = smoothstep((NIPPLE_R - r) / 0.012) * (pos[:, 1] < 0) * trunk
        rest[:, 1] += (terms @ fit - rest[:, 1]) * inside
    me.vertices.foreach_set("co", rest.ravel())
    me.update()


def build(body, rig):
    """Raise the volumes on the finished body, in the pose it stands in (front)."""
    import armlines
    import project
    me = body.data
    i, j, count = _links(me)
    clean_nipples(body, i, j)

    pos, nor = (np.array(a) for a in project._posed(body))
    rest, rest_nor, arm = armlines._mesh_arrays(body)
    trunk = (1.0 - smoothstep((arm - 0.45) / 0.45)) * smoothstep((pos[:, 2] - 1.135) / 0.03)      # nothing may grow through the shorts
    flat = np.stack([np.abs(pos[:, 0]), pos[:, 2]], 1)
    neck = smoothstep((1.665 - pos[:, 2]) / 0.045)                       # the volumes of the back fade out below the neck
    facing = {"front": smoothstep((-nor[:, 1] - 0.05) / 0.40) * trunk, "back": smoothstep((nor[:, 1] - 0.05) / 0.40) * trunk * neck * (1.0 - smoothstep((nor[:, 2] - 0.30) / 0.35))}      # the shoulder line itself keeps its measured height
    spaces = {"front": [(flat, facing["front"], None)], "back": [(flat, facing["back"], None)], "arm": []}
    for s, angle, radius, length, member in armlines.arm_coords(body, rig):
        near = np.clip((0.13 - radius) / 0.02, 0.0, 1.0) * member
        angle = np.where(angle < -90, angle + 360, angle)                # the seam lies under the arm
        spaces["arm"].append((np.stack([s, np.radians(angle) * ARM_R], 1), near, length))

    lift, covered = np.zeros(len(rest)), np.zeros(len(rest))
    nearest, nearest_weight = np.full(len(rest), -1.0), np.zeros(len(rest))
    by_deltoid = np.zeros(len(rest))
    for name, (view, height, reach, points) in {**PLATES, **RIDGES}.items():
        closed = name in PLATES
        for q, weight, length in spaces[view]:
            if name == "pec":
                weight = weight * smoothstep((1.605 - pos[:, 2]) / 0.055)      # thins out up to the collarbone
            line = np.array([(t * length, np.radians(a) * ARM_R) for t, a in points]) if length else points
            d = distance(q, curve(line, closed), closed)
            amount = swell(d, height, reach) if closed else height * np.exp(-(d / reach) ** 2)
            assert weight[d > 0].max() > 0.5, f"{name} missed the body"
            if not closed and view != "arm":
                weight = np.maximum(weight, smoothstep((-nor[:, 1] + 0.25) / 0.30) * trunk)      # the skin tilts up over the collarbones
            elif closed:                                                # a ridge's distance is not a depth inside a volume, so it leaves the furrows alone
                closer = (d > nearest) & (weight > 0.05)
                nearest, nearest_weight = np.where(closer, d, nearest), np.where(closer, weight, nearest_weight)
            lift += amount * weight
            if name == "deltoid":           # a furrow only along the top and the front (trapezius, chest): all around it outlined the cap like a ball in a socket
                t, deg = q[:, 0] / length, np.degrees(q[:, 1] / ARM_R)
                keep = smoothstep((115.0 - deg) / 35.0) * smoothstep((0.30 - t) / 0.15) + smoothstep((-0.05 - t) / 0.15) * smoothstep((185.0 - deg) / 25.0)
                by_deltoid = np.maximum(by_deltoid, weight * smoothstep((d + 0.025) / 0.015) * (1.0 - np.clip(keep, 0.0, 1.0)))
            if name.startswith("abs"):                                  # the photo's shading fits these already, and the navel stays
                continue
            covered = np.maximum(covered, weight * (smoothstep((d + 0.015) / 0.02) if closed else np.exp(-(d / reach) ** 2)))

    # first take away the old thin furrows and dents under the new volumes, then raise
    under = _smooth(covered, i, j, count, 10)
    rest = _smooth(rest, i, j, count[:, None], 80, (0.6 * under)[:, None])
    for x, z, radius, rounds in IRON:
        zone = trunk * smoothstep(1.6 * (1.0 - np.hypot(flat[:, 0] - x, flat[:, 1] - z) / radius))
        rest = _smooth(rest, i, j, count[:, None], rounds, (0.9 * zone)[:, None])
    lift = _smooth(lift - furrow(nearest) * nearest_weight * (1.0 - by_deltoid), i, j, count, SOFTEN)
    me.vertices.foreach_set("co", rest.ravel())                          # raise along the ironed skin, not along the old dents
    me.update()
    rest_nor = _smooth(armlines._mesh_arrays(body)[1], i, j, count[:, None], 8)
    me.vertices.foreach_set("co", (rest + rest_nor * (STRENGTH * lift)[:, None]).ravel())
    me.update()

    def chest(pos):
        x, z = flat[:, 0], pos[:, 2]
        w = facing["front"] * smoothstep((0.175 - x) / 0.06) * np.maximum(smoothstep(x / 0.03), smoothstep((1.565 - z) / 0.02))      # leave the throat
        return w * smoothstep((z - 1.370) / 0.040) * smoothstep((1.625 - z) / 0.025)

    def back(pos):
        x, z = flat[:, 0], pos[:, 2]
        return trunk * smoothstep((pos[:, 1] + 0.02) / 0.12) * smoothstep((0.25 - x) / 0.10) * smoothstep((1.70 - z) / 0.06)

    _fit_outline(body, "CHEST", CHEST, -1, CHEST_MAX, (facing["front"] > 0.5) & (flat[:, 0] < 0.13), chest, (i, j, count))
    skin = np.array([any(g.group == body.vertex_groups["body"].index for g in v.groups) for v in me.vertices])      # hidden helper cloth lies 2 cm outside the nape
    _fit_outline(body, "BACK", curve(BACK, False, 4), 1, BACK_MAX, skin & (nor[:, 1] > 0.3) & (trunk > 0.5) & (flat[:, 0] < 0.16), back, (i, j, count))
    co = np.empty(len(rest) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    up = skin * smoothstep((nor[:, 2] - 0.15) / 0.35) * smoothstep((pos[:, 2] - 1.56) / 0.03)      # only skin that faces up: the neck and the arm keep their sides
    drop = _smooth(np.interp(flat[:, 0], *np.array(SHELF).T) * up, i, j, count, 8)
    co[:, 2] -= drop
    backward = np.array(body.matrix_world.inverted().to_3x3() @ Vector((0.0, 1.0, 0.0))).ravel()
    me.update()
    room = side_room(body, skin & (trunk > 0.5))                         # read before the shelf, which only moves skin down
    push = _smooth(shoulder_back(np.stack([flat[:, 0], flat[:, 1] - drop], 1), nor), i, j, count, SHOULDER_SOFTEN)     # after the shelf, as the table was read
    push = _smooth(soft_cap(push, room), i, j, count, 4)
    co += np.outer(STRENGTH * push, backward / np.linalg.norm(backward))
    me.vertices.foreach_set("co", co.ravel())
    me.update()
    print(f"SHELF lowered up to {drop.max() * 1000:.1f} mm")
    print(f"SHOULDER BACK pushed back up to {push.max() * 1000:.1f} mm")
    for name in ("w_front", "arm_def"):                                  # painted shading of the old shapes
        attr = me.attributes.get(name)
        if attr:
            old = np.empty(len(rest), np.float32)
            attr.data.foreach_get("value", old)
            attr.data.foreach_set("value", (old * (1.0 - under)).astype(np.float32))
    print(f"PLATES {len(PLATES)} volumes, {len(RIDGES)} ridges, highest {lift.max() * 1000:.1f} mm, deepest {lift.min() * 1000:.1f} mm")


if __name__ == "__main__":
    square = curve([(0, 0), (1, 0), (1, 1), (0, 1)], True)
    d = distance(np.array([(0.5, 0.5), (2.0, 0.5)]), square, True)
    assert d[0] > 0.45 and d[1] < -0.8                                   # inside positive, outside negative
    d = np.array([-0.05, 0.0, 0.05])
    h = swell(d, 0.01, 0.04) - furrow(d)
    assert abs(h[0]) < 1e-4 and h[1] < -0.001 and h[2] > 0.0099          # nothing outside, furrow at the border, full height inside
    up_back = np.array([[0.0, 0.6, 0.8]] * 4)
    hill = shoulder_back(np.array([(0.17, 1.58), (0.11, 1.58), (0.05, 1.58), (0.17, 1.70)]), up_back)
    assert hill[0] > 0.05 and hill[0] > hill[1] > hill[2] > 0.0 and hill[3] == 0.0      # full on the cap, falling softly to the spine, none above the neck
    assert shoulder_back(np.array([(0.17, 1.58)]), np.array([[0.0, -0.5, 0.0]]))[0] == 0.0  # skin facing front keeps its place
    p = np.array([0.001, 0.05, 0.03])
    c = soft_cap(p, np.array([0.01, 0.002, 0.0]))
    assert abs(c[0] - 0.001) < 2e-5 and c[1] <= 0.002 and c[2] < 1e-5                # untouched far below the room, never past it, nothing without room
    print("plates self-check ok")
