"""Compare figure silhouettes of the reference and our render, row by row.

Run: Blender -b --python measure.py -- <ref.jpg> <render_rgba.png> <out_prefix>
Prints, per height fraction (0 = soles, 1 = top of head), the widths of every
horizontal run of the figure as fractions of figure height, for both images,
and writes both masks as PNGs for a visual check.
"""
import sys

import bpy
import numpy as np


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, img.channels)[::-1]
    return px


def ref_mask(px, edge_only_below=0.58):
    """Figure = pixels that differ from the smooth backdrop. Backdrop estimated per row from the edges."""
    lum = px[:, :, :3].mean(2)
    h, w = lum.shape
    # The backdrop has a radial falloff: fit a quadratic surface to the outer margins.
    yy, xx = np.mgrid[0:h, 0:w]
    u, v = xx / w - 0.5, yy / h - 0.5
    basis = np.stack([np.ones_like(u), u, v, u * u, v * v, u * v], -1)
    margin = (xx < 0.1 * w) | (xx > 0.9 * w) | (yy < 0.05 * h)
    coef, *_ = np.linalg.lstsq(basis[margin], lum[margin], rcond=None)
    bg = basis @ coef
    # Blur a little so JPEG noise does not read as an outline.
    padded = np.pad(lum, 2, mode="edge")
    smooth = sum(padded[dy:dy + h, dx:dx + w] for dy in range(5) for dx in range(5)) / 25
    gy, gx = np.gradient(smooth)
    # Below the crotch the leg gap and floor shadow are darker than the backdrop, so only edges bound them there.
    similar = (np.hypot(gx, gy) < 0.01) & ((np.abs(lum - bg) < 0.035) | (yy > (edge_only_below or 2.0) * h))
    # Flood the backdrop in from the borders; whatever it cannot reach is the figure,
    # so lit skin that happens to match the backdrop brightness stays inside the figure.
    reach = np.zeros_like(similar)
    reach[0], reach[-1], reach[:, 0], reach[:, -1] = similar[0], similar[-1], similar[:, 0], similar[:, -1]
    while True:
        grown = reach.copy()
        grown[1:] |= reach[:-1]
        grown[:-1] |= reach[1:]
        grown[:, 1:] |= reach[:, :-1]
        grown[:, :-1] |= reach[:, 1:]
        grown &= similar
        if (grown == reach).all():
            break
        reach = grown
    return clean(~reach)


def render_mask(px):
    return clean(px[:, :, 3] > 0.5)


def clean(mask):
    # fill gaps inside each row run smaller than 4 px, drop specks narrower than 4 px
    out = np.zeros_like(mask)
    for y in range(mask.shape[0]):
        xs = np.flatnonzero(mask[y])
        if len(xs) == 0:
            continue
        runs = np.split(xs, np.flatnonzero(np.diff(xs) > 4) + 1)
        for r in runs:
            if r[-1] - r[0] >= 3:
                out[y, r[0]:r[-1] + 1] = True
    return out


def runs(row):
    xs = np.flatnonzero(row)
    if len(xs) == 0:
        return []
    return [(r[0], r[-1]) for r in np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)]


def profile(mask, shadow_rows_cut=True):
    rows = np.flatnonzero(mask.any(1))
    top, bottom = rows[0], rows[-1]
    height = bottom - top
    table = {}
    for f in np.arange(0.02, 0.99, 0.02):
        y = int(round(bottom - f * height))
        table[round(float(f), 2)] = [(round((b - a) / height, 4), round(((a + b) / 2 - mask.shape[1] / 2) / height, 3))
                                     for a, b in runs(mask[y])]
    return top, bottom, table


def save_mask(mask, path):
    h, w = mask.shape
    img = bpy.data.images.new("m", w, h)
    rgba = np.repeat(mask[::-1].reshape(-1, 1).astype(np.float32), 4, 1)
    rgba[:, 3] = 1
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def main():
    ref_path, ren_path, prefix = sys.argv[sys.argv.index("--") + 1:][:3]
    rm, om = ref_mask(load(ref_path)), render_mask(load(ren_path))
    save_mask(rm, prefix + "_refmask.png")
    save_mask(om, prefix + "_ourmask.png")
    rt, rb, rtab = profile(rm)
    ot, ob, otab = profile(om)
    print(f"REF top={rt} bottom={rb}  OUR top={ot} bottom={ob}")
    print("frac  | ref widths x1000 (centre)          | ours")
    fmt = lambda rs: " ".join(f"{w*1000:4.0f}({c*1000:+4.0f})" for w, c in rs)
    for f in rtab:
        print(f"MEAS {f:.2f} | {fmt(rtab[f]):38s} | {fmt(otab.get(f, []))}")


if __name__ == "__main__":
    main()
