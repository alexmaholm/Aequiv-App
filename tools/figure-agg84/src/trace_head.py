"""Trace the head outline from the sharp references in ref/ and write it as tables (headref.py).
Profile: ref/ny_4.png (true profile, upright), front: ref/ny_7.png.
Run: Blender -b -P trace_head.py    (ffmpeg for decoding; numpy comes with Blender's Python)"""
import subprocess
import numpy as np

HERE = "/Users/alexholm/Developer/ai-media/aequiv-figure/"
CROWN_ROW, CHIN_ROW = 70.0, 211.0     # where the head sits in the approved body's image rows
NECK_FRONT = 428.0                    # throat column in ref-side.jpg
NECK_HALF = 27.0                      # neck half width under the jaw, in front-view rows
THR = 110                             # head grey is ~190, background ~45, the glow rim is brighter than the head


def gray(path, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w).astype(float)


def smooth(a, sigma):
    """Gaussian smoothing, in source pixels. The reference edge ripples with a period of ~27 px; a box filter
    only halves that, a Gaussian with sigma 10 removes it (those ripples became the bands on the head)."""
    half = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-half, half + 1) / sigma) ** 2)
    return np.convolve(np.pad(a, half, mode="edge"), k / k.sum(), mode="valid")


def edges(img, ys, ye, x0, x1):
    left, right = [], []
    for y in range(ys, ye):
        xs = np.flatnonzero(img[y, x0:x1] > THR)
        left.append(xs[0] + x0 if len(xs) else np.nan)
        right.append(xs[-1] + x0 if len(xs) else np.nan)
    return np.array(left, float), np.array(right, float)


def fill(rows_y, a):
    ok = ~np.isnan(a)
    return np.interp(rows_y, rows_y[ok], a[ok])


# ---- profile, face to the left: ny_4.png is 767x579
side = gray(HERE + "ref/ny_4.png", 767, 579)
ys, ye = 56, 425
sl, sr = edges(side, ys, ye, 150, 640)
Y_CROWN = float(np.flatnonzero(~np.isnan(sl))[0]) + ys
Y_CHIN, Y_NAPE_HOLD = 402.0, 330      # underside of the chin; below this row the back edge is the neck, not the trapezius
ks = (CHIN_ROW - CROWN_ROW) / (Y_CHIN - Y_CROWN)
ry = np.arange(ys, ye)
sl_s, sr_s = smooth(fill(ry, sl), 6), smooth(fill(ry, sr), 10)
sr_s[ry > Y_NAPE_HOLD] = sr_s[ry == Y_NAPE_HOLD][0]
xn = float(np.mean(sl_s[-8:]))
rows = CROWN_ROW + (ry - Y_CROWN) * ks
fcol, bcol = NECK_FRONT + (sl_s - xn) * ks, NECK_FRONT + (sr_s - xn) * ks
print("profile crown y", Y_CROWN, "scale", round(ks, 3), "head depth", round(float((bcol - fcol).max()), 1),
      "last row", round(float(rows[-1]), 1), "neck back col", round(float(bcol[-1]), 1))

# ---- front: ny_7.png is 336x571
front = gray(HERE + "ref/ny_7.png", 336, 571)
fys, fye = 104, 299
fl, fr = edges(front, fys, fye, 40, 300)
FY_CROWN = float(np.flatnonzero(~np.isnan(fl))[0]) + fys
FY_CHIN = 298.0
kf = (CHIN_ROW - CROWN_ROW) / (FY_CHIN - FY_CROWN)
fy = np.arange(fys, fye)
half = smooth(fill(fy, (fr - fl) / 2.0), 8) * kf
frow = CROWN_ROW + (fy - FY_CROWN) * kf
print("front crown y", FY_CROWN, "scale", round(kf, 3), "max half", round(float(half.max()), 1),
      "half at chin", round(float(half[-1]), 1), "row", round(float(frow[-1]), 1))

# ---- tables on whole rows; under the chin the neck takes over
out_rows = np.arange(int(CROWN_ROW), 236)
# The approved body's neck is 4 cm further forward than the reference's throat (measured at the cut: front -0.098 m,
# back +0.08 m): the underside of the jaw ends at the body's throat, so the neck runs straight down instead of in a Z.
BODY_THROAT = 404.0
BODY_NAPE, NAPE_FROM, NAPE_TO = 493.0, 140.0, 215.0   # body neck back col; the nape slides in from the skull to it


UNDER_FROM, UNDER_TO = 200.0, 214.0   # the underside of the jaw slopes back to the throat over this span, no shelf


def throat_front(r, f):
    if r <= UNDER_FROM:
        return f
    f0 = float(np.interp(UNDER_FROM, rows, fcol))
    t = min(1.0, (r - UNDER_FROM) / (UNDER_TO - UNDER_FROM))
    return f0 + (BODY_THROAT - f0) * (t * t * (3 - 2 * t))


def nape_back(r, b):
    if r <= NAPE_FROM:
        return b
    t = min(1.0, (r - NAPE_FROM) / (NAPE_TO - NAPE_FROM))
    return b + (min(b, BODY_NAPE) - b) * (t * t * (3 - 2 * t))


S = [(int(r), round(float(throat_front(r, np.interp(r, rows, fcol))), 1), round(float(nape_back(r, np.interp(r, rows, bcol))), 1)) for r in out_rows]
jaw_row = float(frow[-1])
F = []
TAPER_FROM, TAPER_TO = 184.0, 234.0   # the jaw narrows gradually into the neck over this span, so no collar edge appears
h0 = float(np.interp(TAPER_FROM, frow, half))
for r in out_rows:
    if r <= TAPER_FROM:
        h = float(np.interp(r, frow, half))
    else:
        t = min(1.0, (r - TAPER_FROM) / (TAPER_TO - TAPER_FROM))
        h = h0 + (NECK_HALF - h0) * (t * t * (3 - 2 * t))
    F.append((int(r), round(float(max(h, 0.0)), 1)))
open(HERE + "headref.py", "w").write(
    '"""Head outline traced from ref/ by trace_head.py: (row, front col, back col) and (row, half width)."""\n'
    f"SIDE = {tuple(S)!r}\nFRONT = {tuple(F)!r}\n")
print("wrote headref.py", len(S), "rows")
