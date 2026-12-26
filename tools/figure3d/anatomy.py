"""The figure's anatomy layer: muscle bellies and the grooves between them, as a relief map in the
skin's UV space that a Displace modifier pushes out along the normals after the subdivision.

The relief is a function of the rest-pose position on the body (rasterised into the UV map), so the
two sides of a UV seam always agree. Each region (torso, upper arm, forearm, thigh, calf) has its own
coordinates and is blended in by the skin weights of its bones, so the relief follows the rig. The
quads' head grooves sit on the same lines as the orange work mask in muscles.py."""
import bpy
import numpy as np

import muscles

SIZE = 2048
PAD = 6  # texels the map grows past each UV island, so filtering never reads the empty background
MM = 0.001


def g(x, c, w):
    return np.exp(-(((x - c) / w) ** 2))


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def band(x, lo, hi, soft):
    """1 between lo and hi, fading out over `soft` on both sides."""
    return smooth(lo - soft, lo + soft, x) * smooth(hi + soft, hi - soft, x)


def dang(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


class Limb:
    """Coordinates along one bone: t is 0 at its head and 1 at its tail, r the distance from the
    bone, and the angle runs round it in degrees: 0 at the front, +90 outside, -90 inside, as in
    muscles.Thigh."""

    def __init__(self, rig, bone, front=(0.0, -1.0, 0.0)):
        b = rig.data.bones[bone]
        self.head = np.array(rig.matrix_world @ b.head_local)
        self.axis = np.array(rig.matrix_world @ b.tail_local) - self.head
        u = self.axis / np.linalg.norm(self.axis)
        f = np.array(front) - np.dot(front, u) * u
        self.fwd = f / np.linalg.norm(f)
        side = 1.0 if self.head[0] > 0 else -1.0
        o = np.array((side, 0.0, 0.0))
        o = o - np.dot(o, u) * u - np.dot(o, self.fwd) * self.fwd
        self.out = o / np.linalg.norm(o)
        self.length = float(np.linalg.norm(self.axis))

    def at(self, p):
        t = (p - self.head) @ self.axis / self.length**2
        r = p - (self.head + t[:, None] * self.axis)
        return t, np.linalg.norm(r, axis=1), np.degrees(np.arctan2(r @ self.out, r @ self.fwd))


def blob(t, a, tc, tw, ac, aw):
    return g(t, tc, tw) * np.exp(-((dang(a, ac) / aw) ** 2))


def torso(p, n):
    """Chest, abs, obliques, serratus and back, in body coordinates (the figure faces -y)."""
    x, z = np.abs(p[:, 0]), p[:, 2]
    front = smooth(0.15, -0.35, n[:, 1])
    back = smooth(-0.15, 0.35, n[:, 1])
    h = np.zeros(len(p))
    # chest: two plates under the collarbones, a crisp lower edge and a groove down the sternum
    pec = band(x, 0.012, 0.16, 0.02) * band(z, 1.30, 1.43, 0.012) * smooth(0.19, 0.12, x)
    h += front * (7 * MM * pec * smooth(1.29, 1.33, z) - 2.5 * MM * g(x, 0, 0.008) * band(z, 1.27, 1.44, 0.02))
    h -= front * 3 * MM * g(z, 1.30 + 0.2 * (x - 0.07) ** 2 * 10, 0.007) * band(x, 0.02, 0.15, 0.015)
    # abs: the linea alba, three tendinous lines and the outer edges of the rectus
    width = 0.058 + 0.04 * (z - 1.05)
    rect = band(z, 1.02, 1.29, 0.015) * smooth(width + 0.012, width - 0.004, x)
    lines = sum(g(z, c + 0.15 * x**2, 0.0065) for c in (1.245, 1.185, 1.122))
    h += front * rect * (3 * MM - 3 * MM * g(x, 0, 0.0055) - 2.6 * MM * lines)
    h -= front * 3 * MM * g(x, width + 0.006, 0.008) * band(z, 1.03, 1.28, 0.02)
    # obliques over the hips and serratus fingers on the ribs below the armpit
    obl = band(z, 1.0, 1.18, 0.03) * band(x, width + 0.012, 0.16, 0.012)
    h += obl * smooth(0.0, -0.6, n[:, 1]) * 3.5 * MM
    side = smooth(0.3, 0.85, np.abs(n[:, 0]) + 0.3 * front)
    fingers = sum(g(z - 0.9 * (x - 0.12), c, 0.008) for c in (1.21, 1.245, 1.28))
    h += side * band(z, 1.18, 1.32, 0.012) * band(x, 0.1, 0.16, 0.01) * (fingers * 0.8 * MM)
    # back: a deep channel down the spine, erectors either side, lats fanning out, the shoulder blades
    h -= back * 4 * MM * g(x, 0, 0.012) * band(z, 1.0, 1.45, 0.02)
    h += back * 4 * MM * g(x, 0.035, 0.017) * band(z, 1.0, 1.2, 0.03)
    lat = band(z, 1.12, 1.36, 0.03) * band(x, 0.07, 0.17, 0.02)
    h += back * 4 * MM * lat
    # the chest and lats carry up into the armpit, so the arm does not have to fill it
    pit = band(z, 1.25, 1.43, 0.035) * band(x, 0.09, 0.21, 0.035)
    h += 14 * MM * pit * smooth(0.0, 0.6, np.abs(n[:, 0]) + 0.6 * front + 0.4 * back)
    h += back * 3.5 * MM * g(x, 0.085, 0.03) * g(z, 1.38, 0.03)  # infraspinatus and teres
    h -= back * 2 * MM * g(x - 0.5 * (z - 1.30), 0.10, 0.006) * band(z, 1.24, 1.42, 0.02)  # blade edge
    return h


def upperarm(limb, p, n):
    """Round three-headed shoulder cap, biceps in front, triceps' horseshoe behind."""
    t, r, a = limb.at(p)
    h = 5 * MM * g(t, 0.15, 0.3) * smooth(-0.25, -0.05, t)  # the deltoid: a low cap that tapers into the arm
    h += 7 * MM * g(t, 0.3, 0.12) * smooth(-0.1, 0.1, t)  # fills the waist where the deltoid meets the arm
    h -= 3 * MM * g(t, 0.55, 0.3) * np.exp(-((dang(a, -75) / 12) ** 2))  # the armpit crease, a soft line along the arm so it does not end in a dot
    h += 3 * MM * blob(t, a, 0.33, 0.16, -50, 60)  # the inner front of the arm, so no notch under the deltoid
    h += 8 * MM * blob(t, a, 0.55, 0.3, 0, 60)  # biceps, rising straight out of the deltoid: no pit
    h += 6 * MM * blob(t, a, 0.5, 0.2, 180, 60)  # triceps, ending well above the elbow
    h -= 2.5 * MM * smooth(0.35, 0.5, t) * smooth(0.95, 0.8, t) * np.exp(-((dang(a, 95) / 10) ** 2))
    return h


def forearm(limb, p, n):
    """Full forearms from the elbow down, so the bent elbow stays round instead of a point."""
    t, r, a = limb.at(p)
    return 14 * MM * blob(t, a, 0.25, 0.35, 60, 90) + 10 * MM * blob(t, a, 0.25, 0.35, -110, 80)


KNEECAP = 10 * MM  # half in thigh(), half in calf(): the skin weights blend the two


def thigh(limb, p, n):
    """Quads with the rectus and vasti split by the grooves the work mask uses, the teardrop above
    the inner knee, the IT band down the outside, adductors inside, two hamstrings behind."""
    t, r, a = limb.at(p)
    h = 4 * MM * blob(t, a, 0.45, 0.22, 0, 22)  # rectus femoris
    h += 5 * MM * blob(t, a, 0.55, 0.22, 65, 28)  # vastus lateralis
    h += 6 * MM * blob(t, a, 0.83, 0.07, -58, 30)  # vastus medialis
    h += 3 * MM * blob(t, a, 0.3, 0.2, -110, 30)  # adductors
    for ac in (30, -22):  # muscles.quads draws its head grooves on these lines
        h -= 3.5 * MM * smooth(0.12, 0.25, t) * smooth(0.85, 0.68, t) * np.exp(-((dang(a, ac) / 4) ** 2))
    inner = muscles.sartorius(t)  # the same line as the work mask's inner edge
    h -= 3 * MM * band(t, 0.1, 0.85, 0.05) * np.exp(-((dang(a, inner) / 6) ** 2))
    h -= 3 * MM * band(t, 0.2, 0.9, 0.06) * np.exp(-((dang(a, 108) / 7) ** 2))  # IT band edge
    h += 4 * MM * blob(t, a, 0.5, 0.22, 150, 28) + 4 * MM * blob(t, a, 0.5, 0.22, -150, 28)  # hamstrings
    h -= 3 * MM * band(t, 0.3, 0.85, 0.05) * np.exp(-((dang(a, 180) / 5) ** 2))
    h += 6 * MM * blob(t, a, 0.82, 0.12, 85, 45)  # no waist above the outer knee
    h += KNEECAP * blob(t, a, 0.99, 0.05, 0, 30)
    return h


def calf(limb, p, n):
    """Two gastrocnemius heads with a groove between and the soleus under them, the shin's edge in
    front with the tibialis beside it."""
    t, r, a = limb.at(p)
    h = 4 * MM * blob(t, a, 0.27, 0.14, 150, 40) + 3.5 * MM * blob(t, a, 0.25, 0.13, -150, 40)
    h -= 1.5 * MM * band(t, 0.12, 0.42, 0.04) * np.exp(-((dang(a, 180) / 5) ** 2))
    h -= 2 * MM * g(t, 0.45, 0.04) * np.exp(-((dang(a, 180) / 70) ** 2))  # where the heads end on the soleus
    h += 1 * MM * blob(t, a, 0.3, 0.2, 75, 35)  # tibialis anterior; no shin edge, the reference's shin is smooth
    h += KNEECAP * blob(t, a, 0.0, 0.05, 0, 30)
    return h


def _rasterise(me, keep, size):
    """Per texel: the triangle (its three vertex indices) and the barycentric weights there."""
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    loops = np.empty(nt * 3, np.int64)
    me.loop_triangles.foreach_get("loops", loops)
    verts = np.empty(nt * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", verts)
    loops, verts = loops.reshape(nt, 3), verts.reshape(nt, 3)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    tri = uv.reshape(-1, 2)[loops] * size  # (nt, 3, 2)
    ok = keep[verts].all(axis=1)
    tri, verts = tri[ok], verts[ok]
    lo = np.floor(tri.min(axis=1)).astype(int)
    span = np.ceil(tri.max(axis=1)).astype(int) - lo
    k = span.max(axis=1) + 1
    texel = np.full(size * size, -1, np.int64)
    bary = np.zeros((size * size, 3))
    owner = np.zeros((size * size, 3), np.int64)
    bucket = 2 ** np.ceil(np.log2(np.maximum(k, 1))).astype(int)
    for kb in np.unique(bucket):
        sel = np.nonzero(bucket == kb)[0]
        oy, ox = np.mgrid[0:kb, 0:kb]
        px = lo[sel, 0, None, None] + ox + 0.5
        py = lo[sel, 1, None, None] + oy + 0.5
        a, b, c = (tri[sel, i, :, None, None] for i in range(3))
        v0, v1 = b - a, c - a
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        dx, dy = px - a[:, 0], py - a[:, 1]
        w1 = (dx * v1[:, 1] - v1[:, 0] * dy) / den
        w2 = (v0[:, 0] * dy - dx * v0[:, 1]) / den
        w0 = 1 - w1 - w2
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4) & (px < size) & (py < size) & (px >= 0) & (py >= 0)
        ti, yy, xx = np.nonzero(inside)
        idx = (py[ti, yy, xx].astype(int)) * size + px[ti, yy, xx].astype(int)
        texel[idx] = 1
        bary[idx] = np.stack([w0[ti, yy, xx], w1[ti, yy, xx], w2[ti, yy, xx]], axis=1)
        owner[idx] = verts[sel[ti]]
    hit = texel >= 0
    return hit, owner[hit], bary[hit]


def _dilate(img, hit, size, steps):
    img, hit = img.reshape(size, size).copy(), hit.reshape(size, size).copy()
    for _ in range(steps):
        acc, cnt = np.zeros_like(img), np.zeros_like(img)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            acc += np.roll(np.where(hit, img, 0), (dy, dx), (0, 1))
            cnt += np.roll(hit, (dy, dx), (0, 1))
        grow = ~hit & (cnt > 0)
        img[grow] = acc[grow] / cnt[grow]
        hit |= grow
    return img


def relief(body, rig, flat=lambda p: np.zeros(len(p), bool), size=SIZE):
    """The relief map (metres, size x size, row 0 at v=0) for the body in its rest pose. Where
    flat(p) is true (under clothes) the skin is never raised, so nothing pokes through."""
    me = body.data
    nv = len(me.vertices)
    co = np.empty(nv * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(nv, 3)
    nrm = np.empty(nv * 3)
    me.vertices.foreach_get("normal", nrm)
    nrm = nrm.reshape(nv, 3)
    mask = next(m for m in body.modifiers if m.type == "MASK")
    groups = {gr.name: gr.index for gr in body.vertex_groups}
    w = np.zeros((nv, len(groups)))
    for v in me.vertices:
        for ge in v.groups:
            w[v.index, ge.group] = ge.weight
    keep = (w[:, groups[mask.vertex_group]] > 0.5) != mask.invert_vertex_group

    hit, owner, bary = _rasterise(me, keep, size)
    p = np.einsum("ti,tij->tj", bary, co[owner])
    n = np.einsum("ti,tij->tj", bary, nrm[owner])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9

    def weight(*names):
        return sum((bary * w[owner, groups[nm]]).sum(axis=1) for nm in names if nm in groups)

    h = weight("pelvis", "spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r") * torso(p, n)
    for side in "lr":
        for bone, fn in (("upperarm", upperarm), ("lowerarm", forearm), ("thigh", thigh), ("calf", calf)):
            mine = (p[:, 0] > 0) if side == "l" else (p[:, 0] < 0)
            h += weight(f"{bone}_{side}") * mine * fn(Limb(rig, f"{bone}_{side}"), p, n)
    h = np.where(flat(p), np.minimum(h, 0.0), h)
    img = np.zeros(size * size)
    img[hit] = h
    full = np.zeros(size * size, bool)
    full[hit] = True
    return _dilate(img, full, size, PAD)


def apply(body, rig, flat=lambda p: np.zeros(len(p), bool)):
    """Add the relief to the body: a Displace modifier after the subdivision."""
    h = relief(body, rig, flat)
    lo, hi = float(h.min()), float(h.max())
    span = max(hi - lo, 1e-6)
    img = bpy.data.images.new("Relief", SIZE, SIZE, float_buffer=True, is_data=True)
    img.colorspace_settings.name = "Non-Color"
    px = np.repeat(((h - lo) / span).reshape(-1, 1), 4, axis=1)
    px[:, 3] = 1.0
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.pack()
    tex = bpy.data.textures.new("Relief", "IMAGE")
    tex.image = img
    tex.extension = "EXTEND"
    mod = body.modifiers.new("Relief", "DISPLACE")
    mod.texture = tex
    mod.texture_coords = "UV"
    mod.uv_layer = body.data.uv_layers.active.name
    mod.direction = "NORMAL"
    mod.mid_level = -lo / span  # texel value of zero relief
    mod.strength = span
    mod.show_viewport = False  # only the render carries it: the rig, contacts and checks stay fast (the
    # relief is a few mm, and none of it lies where the bar or the hands touch)
    return mod
