"""Fit the body outline to the reference, height band by height band.

warp.json holds passes of edge offsets. `Blender -b -P conform.py -- <render_dir>` appends one pass measured
from that render; build_figure.py applies all passes to the sculpted mesh. Arm and hand weights are left
alone below the shoulders (the arms are posed, not warped).
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.environ.get("WARP") or os.path.join(HERE, "warp.json")
ROWS = np.arange(140, 901, 10)      # 0 = top of head, 1000 = sole; above 140 is head, below 900 feet
ARMPIT = (200, 240, 320, 360)       # front outline is arm, not trunk, between these rows: fade out and back
UNIT = 1 / 1000                     # one measuring unit as a fraction of body height
MAX_STEP = 12.0                     # units per pass


def runs(row):
    xs = np.flatnonzero(row)
    if not len(xs):
        return []
    return [(g[0] - 800, g[-1] - 800) for g in np.split(xs, np.flatnonzero(np.diff(xs) > 2) + 1)]


def core(row):
    """Outer and inner edges of trunk or legs: [left outer, left inner, right inner, right outer]."""
    r = runs(row)
    for lo, hi in r:
        if lo < 0 < hi and hi - lo > 40:
            return [lo, -2, 2, hi]
    legs = [(lo, hi) for lo, hi in r if -130 < (lo + hi) / 2 < 130 and hi - lo > 8]
    return [*legs[0], *legs[1]] if len(legs) == 2 else None


def smooth(a, sigma=3.0):
    k = np.exp(-0.5 * (np.arange(-8, 9) / sigma) ** 2)
    return np.convolve(np.pad(a, 8, mode="edge"), k / k.sum(), mode="valid")


def fill(values):
    """Interpolate rows where the two outlines had different shapes."""
    values = np.array(values, float)
    out = []
    for col in values.T:
        ok = ~np.isnan(col)
        out.append(smooth(np.interp(ROWS, ROWS[ok], col[ok])))
    return np.array(out).T


def measure(render_dir):
    sys.path.insert(0, HERE)
    head = open(os.path.join(HERE, "iou.py")).read().split("for view in")[0]
    g = {}
    exec(head, g)
    m, norm, ref_dir = g["m"], g["norm"], g["R"]
    out = {}
    for view in ("front", "side"):
        a = norm(m.ref_mask(m.load(ref_dir + f"ref-{view}.jpg")))
        b = norm(m.render_mask(m.load(os.path.join(render_dir, f"{view}_clay_rgba.png"))))
        src, delta = [], []
        for y in ROWS:
            if view == "front":
                ref, our = core(a[y]), core(b[y])
                if ref is None or our is None or (ref[1] == -2) != (our[1] == -2):
                    src.append([np.nan] * 4)
                    delta.append([np.nan] * 4)
                    continue
                d = np.clip(np.subtract(ref, our), -MAX_STEP, MAX_STEP)
                src.append(our)
                delta.append(d)
            else:  # front and back edge; the best IoU shift of the whole figure is not a shape error
                shift = max((((a & np.roll(b, s, 1)).sum(), s) for s in range(-120, 121, 2)))[1] if y == ROWS[0] else shift
                ra, rb = np.flatnonzero(a[y]), np.flatnonzero(b[y])
                our = [rb[0] - 800, rb[-1] - 800]
                ref = [ra[0] - 800 - shift, ra[-1] - 800 - shift]
                src.append(our)
                delta.append(np.clip(np.subtract(ref, our), -MAX_STEP, MAX_STEP))
        out[view] = {"src": fill(src).tolist(), "delta": fill(delta).tolist()}
    gate = np.interp(ROWS, ARMPIT, [1.0, 0.0, 0.0, 1.0])
    out["front"]["delta"] = (np.array(out["front"]["delta"]) * gate[:, None]).tolist()
    out["side"]["delta"] = (np.array(out["side"]["delta"]) * np.interp(ROWS, [180, 240], [0.0, 1.0])[:, None]).tolist()
    return out


def apply(objects, height):
    """Move vertices by every stored pass. Front offsets act on x, side offsets on y."""
    if not os.path.exists(PATH):
        return
    passes = json.load(open(PATH))
    unit = height * UNIT
    for obj in objects:
        me = obj.data
        arm_groups = {g.index for g in obj.vertex_groups if "Arm" in g.name or "Hand" in g.name}
        arm = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in arm_groups)) for v in me.vertices])
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        row = 1000 * (1 - co[:, 2] / height)
        fade = np.clip((row - 130) / 20, 0, 1) * np.clip((930 - row) / 40, 0, 1)
        trunk = (1.0 - arm) * fade
        for p in passes:
            for axis, view in ((0, "front"), (1, "side")):
                src, delta = np.array(p[view]["src"]), np.array(p[view]["delta"])
                pos = co[:, axis] / unit
                s = np.stack([np.interp(row, ROWS, src[:, i]) for i in range(src.shape[1])], 1)
                d = np.stack([np.interp(row, ROWS, delta[:, i]) for i in range(delta.shape[1])], 1)
                move = np.array([np.interp(x, sx, dx) for x, sx, dx in zip(pos, s, d)])
                co[:, axis] += move * unit * trunk
        me.vertices.foreach_set("co", co.ravel())
        me.update()


if __name__ == "__main__":
    render_dir = sys.argv[sys.argv.index("--") + 1]
    passes = json.load(open(PATH)) if os.path.exists(PATH) else []
    passes.append(measure(render_dir))
    json.dump(passes, open(PATH, "w"))
    print(f"CONFORM pass {len(passes)} stored")
