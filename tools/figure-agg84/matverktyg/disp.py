"""disp.py -- a.npz b.npz: where two builds differ on the back (b - a, plates coordinates, y = backward), as mm tables.
Table 1: mean y move of back-facing skin per |x| (columns) and z (rows). Table 2: the back outline (largest y per z) of a and b."""
import sys
import numpy as np

a, b = (np.load(p) for p in sys.argv[sys.argv.index("--") + 1:][:2])
pa, pb, nor = a["plates"], b["plates"], a["nor0"]
assert pa.shape == pb.shape, "different meshes"
d = (pb - pa) * 1000.0
ax, z = np.abs(pa[:, 0]), pa[:, 2]
back = nor[:, 1] > 0.15
xs, zs = np.arange(0.0, 0.27, 0.02), np.arange(1.72, 1.40, -0.02)
print("dy mm, back-facing skin   |x| ->  " + " ".join(f"{x:5.2f}" for x in xs))
for z0 in zs:
    row = []
    for x0 in xs:
        m = back & (np.abs(ax - x0) < 0.01) & (np.abs(z - z0) < 0.01)
        row.append(f"{d[m, 1].mean():5.1f}" if m.sum() > 3 else "    .")
    print(f"z {z0:.2f}                          " + " ".join(row))
print("\nback outline (largest y, mm) per z:   a      b    b-a   (|x| of a's outline)")
for z0 in np.arange(1.70, 1.40, -0.01):
    m = np.abs(z - z0) < 0.005
    ia, ib = np.argmax(np.where(m, pa[:, 1], -9)), np.argmax(np.where(m, pb[:, 1], -9))
    print(f"z {z0:.2f}   {pa[ia, 1] * 1000:6.1f} {pb[ib, 1] * 1000:6.1f} {1000 * (pb[ib, 1] - pa[ia, 1]):5.1f}   {ax[ia]:.3f}")
