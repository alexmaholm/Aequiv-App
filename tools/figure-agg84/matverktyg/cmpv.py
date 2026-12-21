"""cmpv.py -- v6.npz b1.npz c.npz v6_g40.gray: for v6's near-shoulder edge vertices (3/4 view), how far v6 and c moved them (mm) and c's hs position shift (px)"""
import sys
import numpy as np
args = sys.argv[sys.argv.index("--") + 1:]
pa, pb, pc, gray = args[:4]
ang = args[4] if len(args) > 4 else "40"
a, b, c = (np.load(p) for p in (pa, pb, pc))
img = np.frombuffer(open(gray, "rb").read(), np.uint8).reshape(700, 600)
for row in range(350 + int((1.66 - 1.65) * 1105), 350 + int((1.66 - 1.47) * 1105), 8):
    col = np.nonzero(img[row] > 40)[0].max()
    near = (np.hypot(a[f"px{ang}"][:, 0] - col, a[f"px{ang}"][:, 1] - row) < 3.0) & (a[f"face{ang}"] > -0.15)
    k = np.nonzero(near)[0][np.argmin(a[f"depth{ang}"][near])]
    d = c[f"px{ang}"][k] - a[f"px{ang}"][k]
    print(f"z {1.66 - (row - 350) / 1105:.3f} |x| {abs(a['plates'][k, 0]):.3f} nor {a['nor0'][k].round(2)} v6 {1000 * (a['plates'][k, 1] - b['plates'][k, 1]):5.1f}"
          f" c {1000 * (c['plates'][k, 1] - b['plates'][k, 1]):5.1f}  c-v6 px {d.round(1)}  c-v6 plates mm {(1000 * (c['plates'][k] - a['plates'][k])).round(1)}")
