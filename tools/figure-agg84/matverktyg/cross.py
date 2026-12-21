"""cross.py -- <prefix> <angle>: high-pass value across x (-0.20..0.20 per cm) at several heights, ref row above ours (128 = flat; <128 darker)"""
import sys
import numpy as np
X0, Z1, MM = -0.24, 1.68, 0.0015
prefix, angle = sys.argv[sys.argv.index("--") + 1:][:2]
f = np.load(f"{prefix}_{angle}.npz")
xs = np.arange(-0.20, 0.201, 0.01)
print("x       " + " ".join(f"{x*100:4.0f}" for x in xs))
for z in (1.58, 1.56, 1.54, 1.52, 1.50, 1.48, 1.46, 1.45, 1.44, 1.43, 1.42, 1.41, 1.40, 1.39, 1.38):
    r = int((Z1 - z) / MM)
    for key in ("ref", "ours"):
        a = f[key][max(r - 1, 0):r + 2].mean(0)
        v = [a[max(int((x - X0) / MM) - 1, 0):int((x - X0) / MM) + 2].mean() for x in xs]
        print(f"{z:.2f} {key[:3]} " + " ".join(f"{int(round(t - 128)):4d}" if t > 5 else "   ." for t in v))
