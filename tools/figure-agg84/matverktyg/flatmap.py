"""flatmap.py -- <probe.npz> <our_dir> <out_prefix>: the reference and our render, high-passed, laid onto the plates' front plane (x, z),
with our pec outline, nipple point and a 5 cm grid, so a border can be traced in the same coordinates plates.py uses.
Views: 0 = ref/mal_c (front), 40 = ref/mal_b (3/4). Run in Blender (numpy, mathutils)."""
import os
import subprocess
import sys

import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, os.environ.get("PL_DIR", "/Users/alexholm/Developer/ai-media/aequiv-figure"))
import plates

S = "/Users/alexholm/Developer/ai-media/aequiv-figure/matverktyg"
FF = "/opt/homebrew/bin/ffmpeg"
X0, X1, Z0, Z1, MM = -0.24, 0.24, 1.30, 1.68, 0.0015
probe, ours, prefix = sys.argv[sys.argv.index("--") + 1:][:3]
P = np.load(probe)
flat = P["plates"]


def gray(path):
    return np.fromfile(path, np.uint8).reshape(700, 600).astype(float)


def highpass(a, r=10):
    b = a.copy()
    for _ in range(3):                                   # three box blurs ~ a gaussian
        k = np.ones(2 * r + 1) / (2 * r + 1)
        b = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 0, b)
        b = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), 1, b)
    return np.clip(128 + 3 * (a - b), 0, 255)


def visible(angle):
    px, depth, face = P[f"px{angle}"], P[f"depth{angle}"], P[f"face{angle}"]
    ix, iy = np.round(px[:, 0]).astype(int), np.round(px[:, 1]).astype(int)
    ok = (face > 0.2) & (ix >= 0) & (ix < 600) & (iy >= 0) & (iy < 700) & (flat[:, 2] > Z0 - 0.02) & (flat[:, 2] < Z1 + 0.02) & (flat[:, 1] < 0.05)
    key = np.clip(iy, 0, 699) * 600 + np.clip(ix, 0, 599)
    best = np.full(700 * 600, 1e9)
    np.minimum.at(best, key[ok], depth[ok])
    return ok & (depth <= best[key] + 0.008), ix, iy


def lay(img, angle):
    vis, ix, iy = visible(angle)
    idx = np.flatnonzero(vis)
    tree = KDTree(len(idx))
    for k, v in enumerate(idx):
        tree.insert((flat[v, 0], flat[v, 2], 0.0), k)
    tree.balance()
    w, h = int((X1 - X0) / MM), int((Z1 - Z0) / MM)
    out = np.zeros((h, w))
    for r in range(h):
        z = Z1 - (r + 0.5) * MM
        for c in range(w):
            co, k, dist = tree.find((X0 + (c + 0.5) * MM, z, 0.0))
            if dist < 0.004:
                v = idx[k]
                out[r, c] = img[iy[v], ix[v]]
    return out


def rgb(a):
    return np.repeat(a[:, :, None], 3, 2)


def mark(im, pts, col, closed):
    line = plates.curve(pts, closed, 16)
    for sx in (1, -1):
        for x, z in line:
            c, r = int((sx * x - X0) / MM), int((Z1 - z) / MM)
            if 0 <= r < im.shape[0] and 0 <= c < im.shape[1]:
                im[r, c] = col


def decorate(a):
    im = rgb(a)
    for k in range(-4, 5):
        im[:, int((k * 0.05 - X0) / MM)] = (60, 120, 60) if k else (160, 60, 60)
    for z in np.arange(1.30, 1.70, 0.05):
        r = int((Z1 - z) / MM)
        if 0 <= r < im.shape[0]:
            im[r, :] = (60, 120, 60) if round(z * 100) % 10 else (160, 60, 60)
    mark(im, plates.PLATES["pec"][3], (255, 40, 40), True)
    mark(im, plates.RIDGES["collarbone"][3], (40, 200, 255), False)
    for sx in (1, -1):
        c, r = int((sx * plates.NIPPLE[0] - X0) / MM), int((Z1 - plates.NIPPLE[1]) / MM)
        im[r - 2:r + 3, c - 2:c + 3] = (255, 220, 0)
    return im


if __name__ == "__main__":
    assert abs(highpass(np.full((200, 200), 90.0))[100, 100] - 128) < 1e-6         # flat stays mid grey
    for angle, ref in ((0, "refF"), (40, "refQ")):
        ra, rb = lay(highpass(gray(f"{S}/{ref}.gray")), angle), lay(highpass(gray(f"{ours}/g{angle}.gray")), angle)
        np.savez(f"{prefix}_{angle}.npz", ref=ra, ours=rb)
        a, b = decorate(ra), decorate(rb)
        both = np.concatenate([a, np.full((a.shape[0], 6, 3), 255.0), b], 1).astype(np.uint8)
        raw = f"{prefix}_{angle}.rgb"
        both.tofile(raw)
        subprocess.run([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{both.shape[1]}x{both.shape[0]}", "-i", raw,
                        "-vf", "scale=iw*2:ih*2:flags=neighbor", "-frames:v", "1", "-update", "1", f"{prefix}_{angle}.png"], check=True)
        print("FLATMAP", f"{prefix}_{angle}.png", both.shape)
