"""border.py -- <prefix>: per |x|, the z of the darkest band (shadow under the pec) between z 1.38 and 1.50, ref vs ours, views 0 and 40"""
import sys
import numpy as np
X0, Z1, MM = -0.24, 1.68, 0.0015
prefix = sys.argv[sys.argv.index("--") + 1]
for angle in (0, 40):
    f = np.load(f"{prefix}_{angle}.npz")
    print(f"== view {angle}: z of the shadow under the pec (ref | ours), and its depth below grey")
    for ax in np.arange(0.01, 0.18, 0.01):
        row = []
        for key in ("ref", "ours"):
            a = f[key]
            for sx in (-1, 1):
                c = int((sx * ax - X0) / MM)
                col = a[:, max(c - 2, 0):c + 3].mean(1)
                col = np.convolve(col, np.ones(3) / 3, "same")
                r0, r1 = int((Z1 - 1.50) / MM), int((Z1 - 1.38) / MM)
                seg = col[r0:r1]
                k = int(np.argmin(np.where(seg > 5, seg, 999)))
                row.append(f"{Z1 - (r0 + k + 0.5) * MM:.3f}/{128 - seg[k]:3.0f}")
        print(f"x {ax:.2f}  ref L {row[0]} R {row[1]}   ours L {row[2]} R {row[3]}")
