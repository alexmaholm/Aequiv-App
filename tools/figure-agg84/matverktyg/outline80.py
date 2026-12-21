"""outline80.py -- a.npz b.npz a_gNN.gray [angle max|min]: which skin makes the back edge of the 80 degree view in build a, per row.
Prints the edge vertex in plates coordinates (|x|, z, normal) and how far a moved it back compared with b (mm)."""
import sys
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
pa_path, pb_path, gray = args[:3]
angle, side = (args[3], args[4]) if len(args) > 4 else ("80", "max")
a, b = np.load(pa_path), np.load(pb_path)
img = np.frombuffer(open(gray, "rb").read(), np.uint8).reshape(700, 600)
px, face, depth = a[f"px{angle}"], a[f"face{angle}"], a[f"depth{angle}"]
pl, nor = a["plates"], a["nor0"]
moved = (a["plates"][:, 1] - b["plates"][:, 1]) * 1000
print(" z(row)   col  |x|    z     nor_y  nor_out nor_z  moved mm")
for row in range(350 + int((1.66 - 1.68) * 1105), 350 + int((1.66 - 1.44) * 1105), 8):
    cols = np.nonzero(img[row] > 40)[0]
    if not len(cols):
        continue
    col = cols.max() if side == "max" else cols.min()
    near = (np.hypot(px[:, 0] - col, px[:, 1] - row) < 3.0) & (face > -0.15)
    if not near.any():
        print(f"{1.66 - (row - 350) / 1105:.3f}  {col:4d}  no vertex")
        continue
    k = np.nonzero(near)[0][np.argmin(depth[near])]
    out = nor[k, 0] * np.sign(pl[k, 0])
    print(f"{1.66 - (row - 350) / 1105:.3f}  {col:4d}  {abs(pl[k, 0]):.3f}  {pl[k, 2]:.3f}  {nor[k, 1]:5.2f}  {out:5.2f}  {nor[k, 2]:5.2f}  {moved[k]:6.1f}")
