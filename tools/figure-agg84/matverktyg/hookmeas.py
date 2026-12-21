"""hookmeas.py -- a.gray ...: how sharp the back-view armpit folds are (boxes B and C): mean |high-pass| in the two windows, 600x700 gray."""
import sys
import numpy as np
W, H = 600, 700
for p in sys.argv[sys.argv.index("--") + 1:]:
    g = np.fromfile(p, np.uint8).reshape(H, W).astype(float)
    k = np.exp(-0.5 * (np.arange(-24, 25) / 8.0) ** 2); k /= k.sum()                 # gaussian blur, sigma 8, as the high-pass sheets
    bl = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, g)
    bl = np.apply_along_axis(lambda c: np.convolve(c, k, "same"), 0, bl)
    hp = np.abs(g - bl)
    left, right = hp[470:580, 60:200].mean(), hp[470:580, 400:540].mean()
    top = hp[400:470, 120:480].mean()
    print(f"{p.split('/')[-2]:4s}  B {left:5.2f}  C {right:5.2f}  A {top:5.2f}")
