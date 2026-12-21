"""Compare our renders (out/hs/h90,h25,h180) with the user's target (ref/mal_a,b,c.png, our own renders re-edited by an image model).
Fits scale+offset on the skull, then prints per-row left/right edge differences in target pixels and writes overlays
(target = red, ours = cyan, overlap = white): out/target_<tag>_<view>.png.   Run: Blender -b -P measure_target.py -- <tag>"""
import os
import sys
import bpy
import numpy as np

HERE = "/Users/alexholm/Developer/ai-media/aequiv-figure/"
TAG = sys.argv[sys.argv.index("--") + 1]


def load(p):
    im = bpy.data.images.load(p)
    w, h = im.size
    return np.array(im.pixels[:]).reshape(h, w, 4)[::-1]


def edges(m):
    l = np.full(m.shape[0], np.nan); r = l.copy()
    for y in range(m.shape[0]):
        xs = np.flatnonzero(m[y])
        if len(xs) > 3:
            l[y], r[y] = xs[0], xs[-1]
    return l, r


for key, ours_f, tgt_f in (("profil", "h90", "mal_a"), ("trekvart", "h25", "mal_b"), ("back", "h180", "mal_c")):
    t = load(HERE + f"ref/{tgt_f}.png")[:, :, :3].mean(2) > 0.30   # the rim glow is brighter than the black background
    o = load(HERE + os.environ.get("HS_DIR", "out/hs_t") + f"/{ours_f}.png")[:, :, 3] > 0.5
    th, tw = t.shape
    ty, tx = np.nonzero(t[: int(th * 0.5)])
    t_top = ty.min()
    oy, ox = np.nonzero(o)
    o_top = oy.min()
    # head region of the target: crown down to 0.45 of the picture; fit the same crown-anchored region of ours
    tl, tr = edges(t)
    ol, orr = edges(o)
    best = None
    for s in np.linspace(0.6, 1.0, 81):
        rows = np.arange(0, int(0.30 * th))                       # skull rows below the crown
        ti = t_top + rows
        oi = np.round(o_top + rows / s).astype(int)
        ok = (oi < len(ol)) & ~np.isnan(ol[oi]) & ~np.isnan(tl[ti])
        if ok.sum() < 50:
            continue
        dxl = tl[ti][ok] - ol[oi][ok] * s
        dxr = tr[ti][ok] - orr[oi][ok] * s
        dx = float(np.mean((dxl + dxr) / 2))
        err = float(np.mean(np.abs(dxl - dx)) + np.mean(np.abs(dxr - dx)))
        if best is None or err < best[0]:
            best = (err, s, dx)
    err, s, dx = best; print("PARAMS", key, t_top, o_top, round(s,4), round(dx,2))
    print(f"== {key}: scale {s:.3f} skull fit error {err:.2f} px (target px); head width in target {np.nanmax(tr[t_top:t_top+int(.3*th)]-tl[t_top:t_top+int(.3*th)]):.0f}")
    print("row-from-crown  tgt_L ours_L dL | tgt_R ours_R dR")
    for rr in range(150, int(th - t_top) - 10, 10):
        ti, oi = t_top + rr, int(round(o_top + rr / s))
        if ti >= th or oi >= len(ol) or np.isnan(ol[oi]) or np.isnan(tl[ti]):
            continue
        a, b = ol[oi] * s + dx, orr[oi] * s + dx
        print(f"{rr:5d}  {tl[ti]:6.0f} {a:6.0f} {a - tl[ti]:+5.0f} | {tr[ti]:6.0f} {b:6.0f} {b - tr[ti]:+5.0f}")
    ours = np.zeros((th, tw), bool)
    ys, xs = np.nonzero(o)
    Y = np.round(t_top + (ys - o_top) * s).astype(int); X = np.round(xs * s + dx).astype(int)
    k = (Y >= 0) & (Y < th) & (X >= 0) & (X < tw)
    ours[Y[k], X[k]] = True
    for _ in range(2):
        ours = ours | np.roll(ours, 1, 0) | np.roll(ours, 1, 1)
    rgb = np.zeros((th, tw, 4), np.float32)
    rgb[..., 0] = t; rgb[..., 1] = ours; rgb[..., 2] = ours; rgb[..., 3] = 1
    img = bpy.data.images.new(key, tw, th)
    img.pixels = rgb[::-1].ravel().tolist()
    img.filepath_raw = HERE + f"out/target_{TAG}_{key}.png"; img.file_format = "PNG"; img.save()
