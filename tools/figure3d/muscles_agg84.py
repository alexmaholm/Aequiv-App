"""The muscles of the approved figure, agg84, traced on flat pictures of its own relief. Torso muscles are
outlines seen from the front or the back; limb muscles are spindles in the limb's own coordinates. Each
gives, per skin point in the rest pose, how far inside the muscle it lies (metres, negative outside)."""
import numpy as np

# Outlines on 1000 px pictures 0.8 m wide, middle x 500 = the spine, y 500 = 1.4 m up. Right half; mirrored.
FRONT, BACK = -1, 1
OUTLINES = {
    "chest": (FRONT, [(508, 312), (560, 300), (620, 292), (676, 300), (708, 336), (730, 378), (741, 404), (722, 434),
                      (690, 461), (642, 484), (590, 490), (540, 484), (511, 474)]),
    "delt_front": (FRONT, [(674, 268), (694, 232), (760, 205), (830, 225), (880, 270), (905, 330), (905, 400), (892, 446),
                           (866, 424), (830, 398), (790, 385), (750, 392), (730, 352), (706, 312)]),
    "delt_side": (FRONT, [(760, 200), (840, 212), (915, 270), (965, 360), (960, 440), (905, 462), (872, 420),
                          (850, 350), (810, 280)]),
    "abs": (FRONT, [(470, 548), (582, 550), (602, 577), (606, 650), (600, 722), (588, 795), (572, 900), (470, 900)]),
    "obliques": (FRONT, [(622, 585), (655, 556), (720, 545), (760, 600), (740, 700), (730, 800), (740, 900),
                         (590, 900), (602, 800), (616, 720)]),
    "neck_traps": (FRONT, [(568, 128), (600, 150), (650, 180), (700, 205), (712, 228), (672, 240), (610, 228),
                           (580, 190)]),
    "traps": (BACK, [(470, 150), (545, 135), (590, 158), (650, 192), (705, 212), (706, 240), (640, 272), (598, 330),
                     (566, 400), (536, 480), (508, 575), (470, 600)]),
    "upper_back": (BACK, [(470, 262), (600, 270), (690, 282), (732, 330), (744, 400), (738, 440), (680, 466),
                          (592, 482), (556, 505), (536, 575), (470, 600)]),
    "lats": (BACK, [(556, 505), (592, 482), (680, 466), (738, 440), (790, 430), (780, 540), (745, 620), (715, 690),
                    (668, 738), (600, 805), (566, 770), (556, 650)]),
    "delt_rear": (BACK, [(700, 226), (760, 200), (840, 212), (905, 262), (930, 350), (915, 430), (872, 418), (828, 392),
                         (775, 372), (736, 326), (704, 276)]),
    "lower_back": (BACK, [(470, 560), (536, 570), (562, 620), (572, 700), (568, 780), (580, 900), (470, 900)]),
}
# Spindles on a limb: (upper bone, lower bone, from, to, middle angle, half width in degrees, sharpness of the ends)
# t runs 0 at the upper joint to 1 at the lower; angle 0 = front, +90 = outside, 180 = back, -90 = inside.
SPINDLES = {
    "biceps": ("upperarm", "lowerarm", 0.28, 0.95, -8, 62),
    "triceps": ("upperarm", "lowerarm", 0.24, 0.93, 178, 84),
    "forearms": ("lowerarm", "hand", 0.00, 0.72, 0, 400),
    "quads": ("thigh", "calf", 0.10, 0.93, 14, 84),
    "hams": ("thigh", "calf", 0.16, 0.93, 178, 62),
    "adductors": ("thigh", "calf", 0.06, 0.66, -92, 40),
    "calves": ("calf", "foot", 0.03, 0.62, 180, 88),
    "shins": ("calf", "foot", 0.08, 0.72, 28, 34),
}
GROUPS = {  # what the movements ask for
    "shoulders": ("delt_front", "delt_side", "delt_rear"),
    "back": ("lats", "upper_back"),
    "traps": ("traps", "neck_traps"),
    "core": ("abs", "obliques"),
}
FACING = 0.06  # metres of distance per unit of turn: how softly a muscle ends where the body turns away


def _inside(px, pz, poly):
    """Signed distance to a closed outline: positive inside."""
    n = len(poly)
    best = np.full(px.shape, 1e9)
    odd = np.zeros(px.shape, bool)
    for i in range(n):
        ax, az = poly[i]
        bx, bz = poly[(i + 1) % n]
        dx, dz = bx - ax, bz - az
        t = np.clip(((px - ax) * dx + (pz - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, (px - ax - t * dx) ** 2 + (pz - az - t * dz) ** 2)
        cross = ((az > pz) != (bz > pz)) & (px < (bx - ax) * (pz - az) / (bz - az + 1e-12) + ax)
        odd ^= cross
    return np.where(odd, 1, -1) * np.sqrt(best)


def smooth(points, rounds=2):
    """Chaikin's corner cutting: the traced corners become curves."""
    p = np.array(points, float)
    for _ in range(rounds):
        q = np.roll(p, -1, 0)
        p = np.stack((0.75 * p + 0.25 * q, 0.25 * p + 0.75 * q), 1).reshape(-1, 2)
    return p


def outline(co, name):
    facing, pixels = OUTLINES[name]
    poly = [((x - 500) * 8e-4, 1.4 - (y - 500) * 8e-4) for x, y in smooth(pixels)]
    d = _inside(np.abs(co[:, 0]), co[:, 2], poly)
    # which way the body turns, from its round shape and not from the relief: the edge stays clean
    wide, deep, y0 = (0.075, 0.075, 0.031) if name.startswith("delt") else (0.17, 0.125, -0.03)
    x = np.abs(co[:, 0]) - (0.235 if name.startswith("delt") else 0.0)
    a, b = x / wide, (co[:, 1] - y0) / deep
    past = -0.3 if name == "upper_back" else 0.35  # how far round the side it goes: not into the armpit, where a raised arm bares it
    return np.minimum(d, (facing * b / np.maximum(np.hypot(a, b), 1e-6) + past) * FACING)


def spindle(co, rig, name):
    upper, lower, t0, t1, middle, half = SPINDLES[name]
    out = np.full(len(co), -1.0)
    for side, sx in (("l", 1.0), ("r", -1.0)):
        a = np.array(rig.data.bones[f"{upper}_{side}"].head_local)
        b = np.array(rig.data.bones[f"{lower}_{side}"].head_local)
        axis = b - a
        length = np.linalg.norm(axis)
        u = axis / length
        front = np.array((0.0, -1.0, 0.0))
        front -= front @ u * u
        front /= np.linalg.norm(front)
        outer = np.array((sx, 0.0, 0.0))
        outer -= outer @ u * u + outer @ front * front
        outer /= np.linalg.norm(outer)
        r = co - a
        t = r @ u / length
        r = r - np.outer(r @ u, u)
        radius = np.linalg.norm(r, axis=1)
        near = (np.sign(co[:, 0]) == sx) & (radius < (0.20 if upper == "thigh" else 0.10)) & (t > t0 - 0.2) & (t < t1 + 0.2)
        angle = np.degrees(np.arctan2(r @ outer, r @ front)) - middle
        angle = np.abs((angle + 180) % 360 - 180)
        k = np.clip(1 - np.abs((t - (t0 + t1) / 2) / ((t1 - t0) / 2)) ** 2.4, 0, 1) ** 0.5  # rounded ends
        d = np.minimum((half * k - angle) * np.radians(1) * np.maximum(radius, 0.03),
                       np.minimum(t - t0, t1 - t) * length)
        out = np.where(near, np.maximum(out, d), out)
    return out


def glutes(co, rig):
    hip = np.array(rig.data.bones["thigh_l"].head_local)
    x, y = np.abs(co[:, 0]), co[:, 1]
    d = (1 - np.hypot((x - 0.10) / 0.105, (co[:, 2] - (hip[2] - 0.055)) / 0.125)) * 0.1
    seat = np.maximum(x - 0.06, np.minimum(y - 0.06, co[:, 2] - (hip[2] - 0.06)))
    # not to the front nor between the legs; a soft minimum, so the borders meet in curves instead of corners
    parts = np.stack([d, y - 0.018, seat])
    return -0.014 * np.log(np.exp(-np.clip(parts, -0.2, 0.2) / 0.014).sum(0))


def glute_side(co, rig):
    """Gluteus medius: the outside of the hip, over the joint. It lifts the leg to the side."""
    hip = np.array(rig.data.bones["thigh_l"].head_local)
    x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]
    d = (1 - np.hypot((y - 0.0) / 0.075, (z - (hip[2] - 0.005)) / 0.095)) * 0.075
    return np.minimum(d, x - 0.11)


def distance(co, rig, names):
    """The largest distance inside any of the named muscles, per point. `name@l` or `name@r` is one side only."""
    one = {n for n in names if "@" in n}
    if one:
        parts = [distance(co, rig, [n for n in names if n not in one])] if len(one) < len(names) else []
        for n in one:
            muscle, side = n.split("@")
            parts.append(np.minimum(distance(co, rig, [muscle]), co[:, 0] * (1 if side == "l" else -1)))
        return np.max(parts, 0)
    flat = [m for n in names for m in GROUPS.get(n, (n,))]
    out = np.full(len(co), -1.0)
    for n in flat:
        d = outline(co, n) if n in OUTLINES else glutes(co, rig) if n == "glutes" else glute_side(co, rig) if n == "glute_side" else spindle(co, rig, n)
        out = np.maximum(out, d)
    if set(flat) & set(OUTLINES):
        # an outline seen from the front also covers whatever hangs in front of it: keep torso muscles off the arms
        torso = [n for n in flat if n in OUTLINES and not n.startswith("delt")]
        if torso and len(torso) == len(flat):
            out = np.where(np.abs(co[:, 0]) > 0.25, -1.0, out)
    return out
