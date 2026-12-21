"""Read the target's silhouettes (ref/mal_a.png profile, ref/mal_c.png back) into targetref.py, in metres.
Rows are rows below the crown; scales come from measure2.py. Run: Blender -b -P trace_target.py"""
import bpy
import numpy as np

HERE = "/Users/alexholm/Developer/ai-media/aequiv-figure/"
CROWN, PX = 1.934, 0.000854          # crown height; metres per pixel in our own 600x700 head renders


def mask(name):
    im = bpy.data.images.load(HERE + f"ref/{name}.png")
    w, h = im.size
    return np.array(im.pixels[:]).reshape(h, w, 4)[::-1][:, :, :3].mean(2) > 0.30


side, back = mask("mal_a"), mask("mal_c")
out = []
for r in range(0, 262):
    xs = np.flatnonzero(side[31 + r])
    z = CROWN - r * PX / 0.76
    out.append((round(z, 5), round(float((xs[0] - 1.97) / 0.76 - 300) * PX, 5), round(float((xs[-1] - 1.97) / 0.76 - 300) * PX, 5)))
half = []
for r in range(0, 270):
    xs = np.flatnonzero(back[33 + r])
    half.append((round(CROWN - r * PX / 0.78, 5), round(float(xs[-1] - xs[0] + 1) / 2 / 0.78 * PX, 5)))


def even(values, until, sigma=7.0):
    """Take out the one-pixel steps of the trace, which show as faint rings on the skull; rows after `until` (chin, shoulders) stay exact."""
    v = np.array(values)
    k = np.exp(-(np.arange(-20, 21) / sigma) ** 2 / 2)
    line = np.linspace(v[0], v[-1], len(v))
    soft = line + np.convolve(np.pad(v - line, 20, mode="reflect", reflect_type="odd"), k / k.sum(), "valid")
    rows = np.arange(len(v))
    keep = np.clip((rows - 18) / 20.0, 0, 1) * np.clip((until - rows) / 15.0, 0, 1)       # the round crown stays exact as well
    return [round(float(x), 5) for x in v + (soft - v) * keep]


out = list(zip([z for z, _, _ in out], even([a for _, a, _ in out], 195), even([b for _, _, b in out], 255)))
half = list(zip([z for z, _ in half], even([h for _, h in half], 200)))
with open(HERE + "targetref.py", "w") as f:
    f.write('"""The target silhouette in metres, written by trace_target.py. SIDE = (z, front y, back y), HALF = (z, half width from behind)."""\n')
    f.write(f"SIDE = {tuple(out)}\nHALF = {tuple(half)}\n")
for r in range(196, 262, 3):
    print("ROW", r, out[r])
