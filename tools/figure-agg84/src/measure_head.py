"""Measure our head against the reference silhouettes, no eyeballing: -- <tag>
Fits scale+offset on the skull rows (which are traced, so they must agree), then prints the per-row edge
difference below the skull and writes an overlay (reference = red, ours = cyan, overlap = white).
Run: Blender -b -P measure_head.py -- <tag>   (needs out/hs/h90.png and out/hs/h0.png from headshot.py)"""
import sys
import bpy
import numpy as np
HERE_ = "/Users/alexholm/Developer/ai-media/aequiv-figure/"
exec(open(HERE_ + "trace_head.py").read().split("# ---- profile")[0])   # only the helpers: gray, edges, fill, smooth

TAG = sys.argv[sys.argv.index("--") + 1]
HERE = "/Users/alexholm/Developer/ai-media/aequiv-figure/"


def ours_mask(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    return (np.array(im.pixels[:]).reshape(h, w, 4)[::-1, :, 3] > 0.5)


def ours_edges(mask, x0=0, x1=None):
    left, right = [], []
    for y in range(mask.shape[0]):
        xs = np.flatnonzero(mask[y, x0:x1])
        left.append(xs[0] + x0 if len(xs) else np.nan)
        right.append(xs[-1] + x0 if len(xs) else np.nan)
    return np.array(left, float), np.array(right, float)


def fit(ref_l, ref_r, ref_rows, o_l, o_r, crown_ref, head_h):
    """Scale s and offsets so ours matches the reference over the skull (first 55% of the head)."""
    o_rows = np.arange(len(o_l))
    o_top = float(np.flatnonzero(~np.isnan(o_l))[0])
    best = None
    for s in np.linspace(0.3, 2.5, 441):
        for dy in (0.0,):
            rows_in_ref = crown_ref + (o_rows - o_top) * s
            sel = (rows_in_ref >= crown_ref + 12) & (rows_in_ref <= crown_ref + 0.55 * head_h)
            # compare widths-independent: front edge and back edge after the best x offset
            idx = np.flatnonzero(sel & ~np.isnan(o_l))
            if len(idx) < 20:
                continue
            rl = np.interp(rows_in_ref[idx], ref_rows, ref_l)
            rr = np.interp(rows_in_ref[idx], ref_rows, ref_r)
            ol, orr = o_l[idx] * s, o_r[idx] * s
            dx = float(np.mean(((rl - ol) + (rr - orr)) / 2))
            err = float(np.mean(np.abs(rl - ol - dx)) + np.mean(np.abs(rr - orr - dx)))
            if best is None or err < best[0]:
                best = (err, s, dx, o_top)
    return best


def report(name, ref_l, ref_r, ref_rows, o_l, o_r, crown_ref, chin_ref, om_cur=None, ref_img=None):
    err, s, dx, o_top = fit(ref_l, ref_r, ref_rows, o_l, o_r, crown_ref, chin_ref - crown_ref)
    print(f"== {name}: scale {s:.3f}, skull fit error {err:.2f} ref-px")
    print("row   ref_L ours_L dL | ref_R ours_R dR   (ref px; L is the left edge in the image)")
    for rr in range(int(crown_ref) + 20, int(chin_ref) + 41, 8):
        oi = int(round((rr - crown_ref) / s + o_top))
        if not 0 <= oi < len(o_l) or np.isnan(o_l[oi]):
            continue
        rl, rrr = np.interp(rr, ref_rows, ref_l), np.interp(rr, ref_rows, ref_r)
        ol, orr = o_l[oi] * s + dx, o_r[oi] * s + dx
        print(f"{rr:4d}  {rl:6.1f} {ol:6.1f} {ol - rl:+5.1f} | {rrr:6.1f} {orr:6.1f} {orr - rrr:+5.1f}")
    overlay(name, om_cur, ref_img, s, dx, o_top, crown_ref)
    return s, dx, o_top


def overlay(name, om, ref_img, s, dx, o_top, crown_ref):
    h, w = ref_img.shape
    ref_m = ref_img > THR
    ours = np.zeros((h, w), bool)
    ys, xs = np.nonzero(om)
    Y = np.round(crown_ref + (ys - o_top) * s).astype(int)
    X = np.round(xs * s + dx).astype(int)
    ok = (Y >= 0) & (Y < h) & (X >= 0) & (X < w)
    ours[Y[ok], X[ok]] = True
    for _ in range(2):   # close the pinholes the nearest-pixel scaling leaves
        ours = ours | np.roll(ours, 1, 0) | np.roll(ours, 1, 1)
    if name == "front":
        print("shoulder slope, top edge row per column (smaller = higher): col ref ours ours-ref")
        for c in range(0, w, 12):
            r = np.flatnonzero(ref_m[200:, c]); o = np.flatnonzero(ours[200:, c])
            if len(r) and len(o):
                print(f"  {c:3d} {r[0] + 200:4d} {o[0] + 200:4d} {o[0] - r[0]:+4d}")
    rgb = np.zeros((h, w, 4), np.float32)
    rgb[..., 0] = ref_m
    rgb[..., 1] = ours
    rgb[..., 2] = ours
    rgb[..., 3] = 1.0
    img = bpy.data.images.new(name, w, h)
    img.pixels = rgb[::-1].ravel().tolist()
    img.filepath_raw = HERE + f"out/overlay_{TAG}_{name}.png"
    img.file_format = "PNG"
    img.save()


side = gray(HERE + "ref/ny_4.png", 767, 579)
sl, sr = edges(side, 56, 425, 150, 640)
ry = np.arange(56, 425)
crown = float(np.flatnonzero(~np.isnan(sl))[0]) + 56
s_l, s_r = smooth(fill(ry, sl), 3), smooth(fill(ry, sr), 3)
om = ours_mask(HERE + "out/hs/h90.png")
ol, orr = ours_edges(om)
# keep the head+neck column only; below the neck the shoulder widens, so limit to the rows we compare
print("PROFILE (ny_4.png), chin at row 402")
report("profile", s_l, s_r, ry, ol, orr, crown, 402.0, om, side)

front = gray(HERE + "ref/ny_7.png", 336, 571)
fl, fr = edges(front, 104, 330, 40, 300)
fy = np.arange(104, 330)
fcrown = float(np.flatnonzero(~np.isnan(fl))[0]) + 104
f_l, f_r = smooth(fill(fy, fl), 3), smooth(fill(fy, fr), 3)
om = ours_mask(HERE + "out/hs/h0.png")
ol, orr = ours_edges(om)
print("FRONT (ny_7.png), chin at row 298")
report("front", f_l, f_r, fy, ol, orr, fcrown, 298.0, om, front)
