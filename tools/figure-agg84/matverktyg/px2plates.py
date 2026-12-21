"""px2plates.py -- <probe.npz> <angle> x,y ...: plates (x, z) of the nearest visible vertex at each render pixel"""
import sys
import numpy as np
args = sys.argv[sys.argv.index("--") + 1:]
P = np.load(args[0]); angle = args[1]
px, face, depth, flat = P[f"px{angle}"], P[f"face{angle}"], P[f"depth{angle}"], P["plates"]
ok = (face > 0.2) & (flat[:, 1] < 0.05)
for s in args[2:]:
    x, y = map(float, s.split(","))
    d = np.hypot(px[:, 0] - x, px[:, 1] - y)
    near = ok & (d < 2.0)
    v = np.flatnonzero(near)[np.argmin(depth[near])]
    print(f"pixel {x:.0f},{y:.0f} -> plates x {flat[v, 0]:+.3f} z {flat[v, 2]:.3f} y {flat[v, 1]:+.3f}")
