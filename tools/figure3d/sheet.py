"""Quick look at clips before rendering them: per clip a row of frames in flat shading with the muscles painted.
Writes .figure3d-out/sheets/<slug>.png and prints two lines per clip: SHEET, the render's own checks, and NATURAL,
body parts that sink into each other or hover over the floor.

    blender -b --python tools/figure3d/sheet.py -- <slug,slug|pattern> [--frames 5]"""
import argparse
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import checks  # noqa: E402
import motion  # noqa: E402
import natural  # noqa: E402
import render  # noqa: E402

SIZE = 400


def paint(ob):
    """Show the working muscles in the flat shading: coral, and pale coral for the helping ones."""
    n = len(ob.data.vertices)
    d, d2 = np.empty(n), np.empty(n)
    ob.data.attributes["work_d"].data.foreach_get("value", d)
    ob.data.attributes["work_d2"].data.foreach_get("value", d2)
    c = np.ones((n, 4)) * ((0.42, 0.42, 0.44, 1) if ob.name.endswith("body") else (0.05, 0.05, 0.05, 1))
    c[d2 > 0] = (0.62, 0.33, 0.3, 1)
    c[d > 0] = (0.8, 0.11, 0.07, 1)
    a = ob.data.color_attributes.new("paint", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", c.ravel())
    ob.data.color_attributes.active_color = a


def coarse():
    for ob in bpy.data.objects:
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels = 0


def shoot(path, frame):
    sc = bpy.context.scene
    sc.frame_set(frame)
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def join(paths, dest):
    ims = [bpy.data.images.load(str(p)) for p in paths]
    w, h = ims[0].size
    out = np.concatenate([np.array(i.pixels[:]).reshape(h, w, 4) for i in ims], axis=1)
    im = bpy.data.images.new("Sheet", out.shape[1], out.shape[0])
    im.pixels = out.ravel()
    im.filepath_raw, im.file_format = str(dest), "PNG"
    im.save()


def sheet(entry, out, frames, step):
    t = time.time()
    body, rig, clip = render.build(entry, motion.load(entry["pattern"]), out)
    coarse()
    report = checks.run_checks(body, rig, clip.unique(step), clip.contacts, clip.anchors, step=1,
                               allow_touch=clip.allow_touch, solids=clip.show, soft=clip.soft, flies=clip.flies)
    print("SHEET", entry["slug"], "OK" if report.ok else "FAIL " + " | ".join(report.failures),
          {k: v for k, v in report.worst.items() if k.startswith(("contact", "pierce")) and v},
          "balance", clip.balance, f"{time.time() - t:.0f}s", flush=True)
    print("NATURAL", entry["slug"], natural.describe(body, clip.unique(), clip.show), flush=True)
    for ob in (body, bpy.data.objects["AequivAthlete.shorts"]):
        paint(ob)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    s = sc.display.shading
    s.light, s.show_cavity, s.color_type, s.show_object_outline = "STUDIO", True, "VERTEX", False
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.render.film_transparent = False
    sc.world.color = (0.9, 0.91, 0.92)
    s.background_type, s.background_color = "VIEWPORT", (0.9, 0.91, 0.92)
    bpy.data.objects["Floor"].hide_render = True
    unique = clip.unique()
    picks = [unique[round(i * (len(unique) - 1) / (frames - 1))] for i in range(frames)] if frames > 1 else [unique[-1]]
    paths = []
    for f in picks:
        paths.append(out / f"_{entry['slug']}_{f}.png")
        shoot(paths[-1], f)
    join(paths, out / f"{entry['slug']}.png")
    for p in paths:
        p.unlink()


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("which")
    p.add_argument("--frames", type=int, default=4)
    p.add_argument("--step", type=int, default=4)
    a = p.parse_args(argv)
    out = render.OUT / "sheets"
    out.mkdir(parents=True, exist_ok=True)
    want = a.which.split(",")
    for e in render.manifest():
        if e["slug"] in want or e["pattern"] in want:
            try:
                sheet(e, out, a.frames, a.step)
            except NotImplementedError as why:
                print("SKIPPED", why, flush=True)
            except Exception:
                print("CRASH", e["slug"], flush=True)
                traceback.print_exc()


if __name__ == "__main__" and "--" in sys.argv:
    main(sys.argv[sys.argv.index("--") + 1:])
