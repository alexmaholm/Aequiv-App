"""Bake muscle-definition grooves (pecs, abs) into a UV height map for the MPFB body.

The base mesh is too coarse to carry 6 mm grooves as geometry, so the grooves are
rasterised in UV space and used as a bump map. Being UV-bound, they follow the rig.
Groove positions are fractions of body height measured off ref-front.jpg.
"""
import bpy
import numpy as np

# (polyline as [(|x| metres, z as fraction of height)], width metres, depth 0..1, mirror)
GROOVES = [
    ([(0.0, 0.600), (0.0, 0.716)], 0.010, 1.0, False),                      # linea alba
    ([(0.0, 0.742), (0.0, 0.775)], 0.012, 0.4, False),                      # sternum gap
    ([(0.0, 0.646), (0.040, 0.648), (0.072, 0.652)], 0.009, 0.7, True),     # tendinous lines
    ([(0.0, 0.679), (0.040, 0.681), (0.075, 0.686)], 0.009, 0.7, True),
    ([(0.0, 0.710), (0.040, 0.712), (0.078, 0.717)], 0.009, 0.6, True),
    ([(0.085, 0.720), (0.080, 0.660), (0.068, 0.600)], 0.013, 0.6, True),   # linea semilunaris
    ([(0.015, 0.744), (0.060, 0.737), (0.110, 0.741), (0.150, 0.757), (0.162, 0.770)],
     0.020, 0.45, True),                                                      # lower pec border
]


def _segment_distance(px, pz, a, b):
    ab = b - a
    t = np.clip(((px - a[0]) * ab[0] + (pz - a[1]) * ab[1]) / max(ab @ ab, 1e-12), 0.0, 1.0)
    return np.hypot(px - (a[0] + t * ab[0]), pz - (a[1] + t * ab[1]))


def groove_depth(x, z, height):
    """Groove depth 0..1 at body-space points (x lateral, z up)."""
    depth = np.zeros_like(x)
    for line, width, strength, mirror in GROOVES:
        pts = np.array([(px, f * height) for px, f in line])
        for sign in ((1.0, -1.0) if mirror else (1.0,)):
            p = pts * np.array([sign, 1.0])
            dist = np.min([_segment_distance(x, z, p[i], p[i + 1]) for i in range(len(p) - 1)], axis=0)
            depth = np.maximum(depth, strength * np.exp(-(dist / width) ** 2))
    return depth


def _mix_coords(obj):
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    if me.shape_keys:
        for kb in me.shape_keys.key_blocks[1:]:
            if kb.value and not kb.mute:
                k, r = np.empty(n * 3), np.empty(n * 3)
                kb.data.foreach_get("co", k)
                kb.relative_key.data.foreach_get("co", r)
                co += kb.value * (k - r).reshape(n, 3)
    return co


def _rasterize(co, tri_v, tri_l, uv, wanted, fn, size, pad=0.02):
    img = np.zeros((size, size), dtype=np.float32)
    for tv, tl in zip(tri_v[wanted], tri_l[wanted]):
        t_uv = uv[tl]
        lo = np.floor(t_uv.min(0)).astype(int)
        hi = np.ceil(t_uv.max(0)).astype(int) + 1
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        a, b, c = t_uv
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9:
            continue
        w0 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
        w1 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -pad) & (w1 >= -pad) & (w2 >= -pad)
        if not inside.any():
            continue
        w = np.stack([w0[inside], w1[inside], w2[inside]], 1)
        val = fn(w @ co[tv], w, tv)
        px, py = gx[inside].clip(0, size - 1), gy[inside].clip(0, size - 1)
        img[py, px] = np.maximum(img[py, px], val)
    return img


def _blur(img, sigma):
    r = int(3 * sigma)
    kernel = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    kernel /= kernel.sum()
    img = np.apply_along_axis(np.convolve, 0, img, kernel, mode="same")
    return np.apply_along_axis(np.convolve, 1, img, kernel, mode="same").astype(np.float32)


def bake_definition_map(obj, height, save_path, size=2048):
    """Bake body-UV maps to save_path (EXR) and load it: R = muscle groove depth."""
    me = obj.data
    co = _mix_coords(obj)
    normals = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("normal", normals)
    normals = normals.reshape(-1, 3)
    groups = {name: obj.vertex_groups[name].index for name in ("body",)}
    member = {name: np.array([any(g.group == gi and g.weight > 0.5 for g in v.groups) for v in me.vertices])
              for name, gi in groups.items()}

    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tri_v = np.empty(nt * 3, dtype=np.int64)
    tri_l = np.empty(nt * 3, dtype=np.int64)
    me.loop_triangles.foreach_get("vertices", tri_v)
    me.loop_triangles.foreach_get("loops", tri_l)
    tri_v, tri_l = tri_v.reshape(nt, 3), tri_l.reshape(nt, 3)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2) * (size - 1)

    zf = co[:, 2] / height
    front = -normals[:, 1]  # the figure faces -Y
    body_tris = member["body"][tri_v].all(1)

    torso = body_tris & (zf[tri_v].min(1) > 0.56) & (zf[tri_v].max(1) < 0.84) & (front[tri_v].max(1) > 0.2)
    grooves = _rasterize(co, tri_v, tri_l, uv, torso, lambda pos, w, tv: groove_depth(
        pos[:, 0], pos[:, 2], height) * np.clip((w @ front[tv] - 0.2) / 0.4, 0, 1), size)
    assert grooves.max() > 0.5, "groove map is empty: body landmarks or UVs not where expected"

    image = bpy.data.images.new("AequivDefinition", size, size, float_buffer=True)
    image.use_half_precision = False
    rgba = np.zeros((size * size, 4), dtype=np.float32)
    rgba[:, 0] = _blur(grooves, 4.0).ravel()  # soften the per-triangle zigzag against the subdivided surface  # soften the per-triangle zigzag against the subdivided surface
    rgba[:, 3] = 1.0
    image.pixels.foreach_set(rgba.ravel())
    image.filepath_raw = save_path
    image.file_format = "OPEN_EXR"  # float, so the bump has no 8-bit steps
    image.save()  # a generated image is not kept in the .blend, so it lives on disk
    bpy.data.images.remove(image)
    loaded = bpy.data.images.load(save_path)
    loaded.colorspace_settings.name = "Non-Color"
    return loaded


if __name__ == "__main__":
    # Self-check of the groove field: midline is deepest, far from all grooves is zero.
    h = 1.874
    d = groove_depth(np.array([0.0, 0.3]), np.array([0.65 * h, 0.65 * h]), h)
    assert d[0] > 0.9 and d[1] < 1e-6, d
    print("groove_depth self-check ok")
