"""Silhouette IoU against the reference, chin and up removed. Run: Blender -b -P iou.py"""
import os, sys, numpy as np
sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")
import measure as m
R = "/Users/alexholm/Developer/aequiv/assets/figure-reference/"
O = os.environ.get("OUT", "/Users/alexholm/Developer/ai-media/aequiv-figure/out/")
S = O
CUT = 0.87  # drop everything above the chin: face and hair are not scored

def norm(mask):
    rows = np.flatnonzero(mask.any(1)); top, bot = rows[0], rows[-1]
    ys, xs = np.nonzero(mask)
    s = 1000 / (bot - top)
    cv = np.zeros((1001, 1600), bool)
    H, W = mask.shape
    yy = np.clip((np.arange(1001) / s + top).round().astype(int), 0, H - 1)
    xx = ((np.arange(1600) - 800) / s + W / 2).round().astype(int)
    ok = (xx >= 0) & (xx < W)
    cv[:, ok] = mask[np.ix_(yy, xx[ok])]
    cv[: int(1000 * (1 - CUT))] = False
    return cv

for view in ("front", "side"):
    rm = m.ref_mask(m.load(R + f"ref-{view}.jpg"))
    if view == "side":  # legs overlap in profile, so fill each row below the hips from edge to edge
        for y in range(int(0.58 * len(rm)), len(rm)):
            xs = np.flatnonzero(rm[y])
            if len(xs): rm[y, xs[0]:xs[-1] + 1] = True
    a = norm(rm)
    b = norm(m.render_mask(m.load(O + f"{view}_clay_rgba.png")))
    best = max((((a & np.roll(b, d, 1)).sum() / (a | np.roll(b, d, 1)).sum(), d) for d in range(-120, 121, 2)))
    c = np.roll(b, best[1], 1)
    img = np.zeros((1001, 1600, 4), np.float32); img[..., 3] = 1
    img[a & c, :3] = 0.7; img[a & ~c, 0] = 1; img[c & ~a, 1] = 1
    out = bpy_img = m.bpy.data.images.new("d", 1600, 1001)
    out.pixels.foreach_set(img[::-1].ravel()); out.filepath_raw = S + f"iou_{view}.png"; out.file_format = "PNG"; out.save()
    print(f"IOU {view} {best[0]:.4f} shift={best[1]}")
