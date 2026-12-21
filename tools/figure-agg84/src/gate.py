"""Regression gate: every head/neck build must pass this before a picture is shown.
Run: Blender -b -P gate.py -- <tag> <baseline_blend> <current_blend> <current_renders_dir> [<baseline_tag>]
 1. body lock : how far the surface moved from the baseline blend, per height band (nearest-vertex distance, metres)
 2. regions   : silhouette error vs the user's target (3 views), per region, left and right edge, in target px
 3. hump      : sign changes of the back contour's curvature in profile (more than the target = a hump)
Writes out/gate_<tag>.json; with <baseline_tag> it prints the change per region (positive = worse)."""
import json
import sys
import bpy
import numpy as np
from mathutils import kdtree

HERE = "/Users/alexholm/Developer/ai-media/aequiv-figure/"
a = sys.argv[sys.argv.index("--") + 1:]
TAG, BASE_BLEND, CUR_BLEND, RENDERS = a[0], a[1], a[2], a[3]
BASE_TAG = a[4] if len(a) > 4 else None
BODY = "AequivAthlete.body"

# ---------------------------------------------------------------- 1. body lock
def verts(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    me = bpy.data.objects[BODY].data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


base = verts(BASE_BLEND)
cur = verts(CUR_BLEND)
tree = kdtree.KDTree(len(base))
for i, c in enumerate(base):
    tree.insert(c.tolist(), i)
tree.balance()
d = np.array([tree.find(c.tolist())[2] for c in cur])
print("== body lock (surface distance to baseline, mm)")
BANDS = [(0.0, 1.20), (1.20, 1.40), (1.40, 1.50), (1.50, 1.60), (1.60, 1.70), (1.70, 2.0)]
lock = {}
for lo, hi in BANDS:
    m = (cur[:, 2] >= lo) & (cur[:, 2] < hi)
    if m.sum():
        lock[f"{lo:.2f}-{hi:.2f}"] = [float(d[m].max() * 1000), float(np.percentile(d[m], 99) * 1000)]
        print(f"  z {lo:.2f}-{hi:.2f}: max {d[m].max()*1000:6.1f}  p99 {np.percentile(d[m], 99)*1000:6.1f}  ({m.sum()} verts)")
low = np.flatnonzero(d > 0.001)
LOCK_Z = 1.50   # nothing below this height may move more than 1 mm
print("  lowest z with >1 mm change:", f"{cur[low, 2].min():.3f}" if len(low) else "none")
print("  BODY LOCK:", "FAIL" if len(low) and cur[low, 2].min() < LOCK_Z else "PASS", f"(limit z {LOCK_Z})")


# ---------------------------------------------------------------- 2. silhouettes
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


REGIONS = [("skull", 40, 200), ("chin", 205, 245), ("neck", 245, 330), ("upper back", 330, 440), ("shoulder", 440, 540)]
res, curv = {}, {}
for key, ours_f, tgt_f in (("profil", "h90", "mal_a"), ("trekvart", "h25", "mal_b"), ("back", "h180", "mal_c")):
    t = load(HERE + f"ref/{tgt_f}.png")[:, :, :3].mean(2) > 0.30
    o = load(f"{RENDERS}/{ours_f}.png")[:, :, 3] > 0.5
    th, tw = t.shape
    t_top = np.nonzero(t[: int(th * 0.5)])[0].min()
    o_top = np.nonzero(o)[0].min()
    tl, tr = edges(t); ol, orr = edges(o)
    best = None
    for s in np.linspace(0.6, 1.0, 81):
        rows = np.arange(0, int(0.30 * th))
        ti = t_top + rows; oi = np.round(o_top + rows / s).astype(int)
        ok = (oi < len(ol)) & ~np.isnan(ol[oi]) & ~np.isnan(tl[ti])
        if ok.sum() < 50:
            continue
        dxl = tl[ti][ok] - ol[oi][ok] * s; dxr = tr[ti][ok] - orr[oi][ok] * s
        dx = float(np.mean((dxl + dxr) / 2))
        err = float(np.mean(np.abs(dxl - dx)) + np.mean(np.abs(dxr - dx)))
        if best is None or err < best[0]:
            best = (err, s, dx)
    _, s, dx = best
    rowdata = {}
    for rr in range(40, int(th - t_top) - 5, 10):
        ti, oi = t_top + rr, int(round(o_top + rr / s))
        if ti >= th or oi >= len(ol) or np.isnan(ol[oi]) or np.isnan(tl[ti]):
            continue
        L = (ol[oi] * s + dx) - tl[ti]; R = (orr[oi] * s + dx) - tr[ti]
        # a target edge on the crop border is not a contour: do not score it
        rowdata[rr] = (None if tl[ti] <= 2 else float(L), None if tr[ti] >= tw - 3 else float(R), float(orr[oi] * s + dx), float(tr[ti]))
    print(f"== {key} (scale {s:.3f}): mean |edge error| in target px, left / right")
    res[key] = {}
    for name, lo, hi in REGIONS:
        Ls = [abs(v[0]) for r_, v in rowdata.items() if lo <= r_ <= hi and v[0] is not None]
        Rs = [abs(v[1]) for r_, v in rowdata.items() if lo <= r_ <= hi and v[1] is not None]
        res[key][name] = [float(np.mean(Ls)) if Ls else None, float(np.mean(Rs)) if Rs else None]
        f = lambda x: "  n/a" if x is None else f"{x:5.1f}"
        print(f"  {name:10s} {f(res[key][name][0])} / {f(res[key][name][1])}   ({len(Ls)}/{len(Rs)} rows)")
    # --- 3. hump: curvature sign changes of the back contour (right edge) from the nape down, ours and target
    if key == "profil":
        def changes(xs):
            xs = np.array(xs, float)
            if len(xs) < 7:
                return 0
            xs = np.convolve(xs, np.ones(3) / 3, "valid")
            dd = xs[2:] - 2 * xs[1:-1] + xs[:-2]
            sg = [np.sign(v) for v in dd if abs(v) > 1.5]
            return int(sum(1 for i in range(1, len(sg)) if sg[i] != sg[i - 1]))
        rows = sorted(r_ for r_ in rowdata if r_ >= 300)
        ours_back = [rowdata[r_][2] for r_ in rows]
        tgt_rows = [r_ for r_ in rows if rowdata[r_][1] is not None]
        tgt_back = [rowdata[r_][3] for r_ in tgt_rows]
        curv = {"ours_all": changes(ours_back), "ours_same_rows_as_target": changes([rowdata[r_][2] for r_ in tgt_rows]), "target": changes(tgt_back)}
        print(f"  hump check (curvature sign changes, back contour): ours whole {curv['ours_all']}, ours on target's rows {curv['ours_same_rows_as_target']}, target {curv['target']}")
        print("  back contour x (ours / target) every 40 rows:", [(r_, round(rowdata[r_][2]), None if rowdata[r_][1] is None else round(rowdata[r_][3])) for r_ in rows[::4]])

out = {"lock": lock, "regions": res, "hump": curv}
json.dump(out, open(HERE + f"out/gate_{TAG}.json", "w"), indent=1)

if BASE_TAG:
    b = json.load(open(HERE + f"out/gate_{BASE_TAG}.json"))
    print(f"== change vs {BASE_TAG} (positive = worse, flagged if > 3 px)")
    for key in res:
        for name in res[key]:
            for side, i in (("L", 0), ("R", 1)):
                x, y = res[key][name][i], b["regions"].get(key, {}).get(name, [None, None])[i]   # a baseline from before a region was renamed has no such entry
                if x is not None and y is not None and abs(x - y) > 1.0:
                    print(f"  {key:9s} {name:10s} {side}: {y:5.1f} -> {x:5.1f}  ({x - y:+.1f}){'   <-- WORSE' if x - y > 3 else ''}")
