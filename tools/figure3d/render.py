"""Render 3D exercise clips for the app.

    blender -b --python tools/figure3d/render.py -- --clip <slug> [--frames 1,62] [--closeups]
    blender -b --python tools/figure3d/render.py -- --family squat,lunge
    blender -b --python tools/figure3d/render.py -- --all-using grip

Per clip: build the movement (motions/<pattern>.py), run the automatic checks, write
.figure3d-out/<slug>/report.json, and only if every check passes render it and write
src/assets/clips/<slug>.mp4 and <slug>.jpg (the first frame). --frames renders just those frames
as PNGs for a look, without writing a clip. Exits 2 if any clip fails its checks."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402

import checks  # noqa: E402
import closeups  # noqa: E402
import figure  # noqa: E402
import motion  # noqa: E402
import stage  # noqa: E402

ROOT = HERE.parents[1]
CLIPS = ROOT / "src" / "assets" / "clips"
OUT = ROOT / ".figure3d-out"
BG = "0xF4F5F7"


def manifest():
    return json.loads((HERE / "clips.json").read_text())


def select(entries, clip=None, family=None, all_using=None, loader=motion.load):
    """The entries to render: one slug, the patterns of a family, or every clip whose movement
    relies on a shared part (after that part changed)."""
    if clip:
        return [e for e in entries if e["slug"] == clip]
    if family:
        return [e for e in entries if e["pattern"] in family]
    if all_using:
        picked = []
        for e in entries:
            try:
                mod = loader(e["pattern"])
            except (ImportError, KeyError):
                continue
            if all_using in getattr(mod, "USES", []):
                picked.append(e)
        return picked
    return []


def build(entry, module, out_dir, engine="cycles"):
    body, rig, effort = figure.setup(1, str(out_dir / "f"), muscles=(), engine=engine)
    clip = module.build(entry, motion.Ctx(body, rig, effort))
    figure.light_muscles(body, clip.muscles, clip.secondary)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, clip.frames
    direction, lens = clip.camera
    stage.fit_camera(direction, lens, [body, *clip.show], frames=range(1, clip.frames + 1, max(1, clip.frames // 15)))
    figure.aim_lights(direction)
    return body, rig, clip


def render_clip(entry, module, clips_dir=CLIPS, out_root=OUT, frames=None, with_closeups=False,
                engine="cycles"):
    out_dir = Path(out_root) / entry["slug"]
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    body, rig, clip = build(entry, module, out_dir, engine)
    report = checks.run_checks(body, rig, clip.unique(2), clip.contacts, clip.anchors, step=1,
                               allow_touch=clip.allow_touch, solids=clip.show, soft=clip.soft, flies=clip.flies)
    (out_dir / "report.json").write_text(report.to_json())
    print("CHECKS", entry["slug"], "ok" if report.ok else report.failures)
    if with_closeups:
        closeups.render(rig, out_dir, frames or [1, clip.frames // 2])
    if not report.ok:
        return report
    sc = bpy.context.scene
    if frames:
        for f in frames:
            sc.frame_set(f)
            _shoot(sc, out_dir / f"f{f:04d}.png", clip.over)
        return report
    same = {}  # (s, effort) -> the first frame that shows it: the way back is the way out in reverse
    for f, at in enumerate(clip.curve or range(clip.frames), start=1):
        path = out_dir / f"f{f:04d}.png"
        if at in same:
            path.hardlink_to(same[at])
            continue
        sc.frame_set(f)
        _shoot(sc, path, clip.over)
        same[at] = path
        print("FRAME", entry["slug"], f, flush=True)
    _encode(out_dir, Path(clips_dir) / entry["slug"], clip.frames)
    return report


def look(entry, module, frames, out_root=OUT):
    """Stills of a clip with the muscles fully lit and no checks, to judge the figure quickly. Never
    for the app: nothing is written to src/assets/clips."""
    out_dir = Path(out_root) / entry["slug"] / "look"
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    build(entry, module, out_dir)
    tree = bpy.data.materials["Skin"].node_tree
    tree.animation_data_clear()  # drop the effort curve: every still shows the muscles at full effort
    tree.nodes["Effort"].outputs[0].default_value = 1.0
    sc = bpy.context.scene
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = str(out_dir / f"f{f:04d}.png")
        bpy.ops.render.render(write_still=True)


FADE = 0.055  # share of the picture over which the floor's shadow dies out towards the edge: inside the camera's margin


def _fade_mask(path):
    """A grey picture that is white in the middle and black at the edges, so the shadow never ends in a cut."""
    import numpy as np
    n = stage.SIZE
    t = np.clip(np.minimum(np.arange(n) + 0.5, n - np.arange(n) - 0.5) / (FADE * n), 0, 1)
    t = t * t * (3 - 2 * t)
    m = np.ones((n, n, 4), np.float32)
    m[..., :3] = np.outer(t, t)[..., None]
    im = bpy.data.images.new("Fade", n, n)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(m.ravel())
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()
    bpy.data.images.remove(im)


FAINT, DARKEST = 0.14, 0.60  # the floor's shadow: what is weaker than FAINT goes, full shadow becomes DARKEST


AWAY = 10.0  # metres added to every place, so that no number in the picture is below zero


def _separate(sc, places=False):
    """Render to layers: the picture, and `Cover`, how much of each pixel the figure and its gear fill; with `places`
    also `Place`, where in the world they are."""
    for name, kind in (("Cover", "VALUE"), ("Place", "COLOR"))[:1 + places]:
        sc.view_layers[0].aovs.add().name = name
        sc.view_layers[0].aovs[name].type = kind
    for m in bpy.data.materials:
        if m.name != "Floor" and m.node_tree:
            n = m.node_tree.nodes.new("ShaderNodeOutputAOV")
            n.aov_name = "Cover"
            n.inputs["Value"].default_value = 1.0
            if places:
                here, far, n = (m.node_tree.nodes.new(f"ShaderNode{x}") for x in ("NewGeometry", "VectorMath", "OutputAOV"))
                far.inputs[1].default_value, n.aov_name = (AWAY,) * 3, "Place"
                m.node_tree.links.new(here.outputs["Position"], far.inputs[0])
                m.node_tree.links.new(far.outputs[0], n.inputs["Color"])
    out = sc.render.image_settings
    out.media_type = "MULTI_LAYER_IMAGE"
    out.file_format, out.color_depth, out.exr_codec = "OPEN_EXR_MULTILAYER", "16", "ZIP"


def _rays(sc):
    """Where the picture is seen from, and the direction through the middle of every pixel."""
    import numpy as np
    turn, n = sc.camera.matrix_world.to_3x3(), sc.render.resolution_x
    right, _, low, top = (np.array(turn @ v) for v in sc.camera.data.view_frame(scene=sc))
    u = (np.arange(n) + 0.5) / n
    way = top + u[None, :, None] * (right - top) + u[:, None, None] * (low - top)
    return np.array(sc.camera.matrix_world.translation), way / np.linalg.norm(way, axis=-1, keepdims=True)


def _shoot(sc, path, over=None):
    """Render the frame to the PNG `path`: the figure untouched, the floor's shadow as one soft pool. The shadow is
    worked on by itself, so the figure's edge pixels do not keep the raw shadow as a jagged dark line."""
    import numpy as np
    import OpenImageIO as oiio
    if "Cover" not in sc.view_layers[0].aovs:
        _separate(sc, places=over is not None)
    layers = path.with_suffix(".exr")
    sc.render.filepath = str(layers)
    bpy.ops.render.render(write_still=True)
    picture = {}  # every layer's channels, by name: Blender writes each layer as a part of its own
    for part in range(oiio.ImageBuf(str(layers)).nsubimages):
        im = oiio.ImageBuf(str(layers), part, 0)
        px = im.get_pixels(oiio.FLOAT)
        picture.update({n: px[..., i] for i, n in enumerate(im.spec().channelnames)})
    layers.unlink()

    def channel(end):
        return next(v for n, v in picture.items() if n.endswith(end))

    alpha = np.clip(channel("Combined.A"), 0, 1)
    cover = np.minimum(np.clip(channel("Cover.X"), 0, 1), alpha)
    shadow = np.clip((alpha - cover) / np.maximum(1 - cover, 1e-3), 0, 1) * (cover < 0.996)
    x = np.clip((shadow - FAINT) / (1 - FAINT), 0, 1)
    whole = cover + (1 - cover) * DARKEST * x * (2 * x / (1 + x))
    light = np.stack([channel(f"Combined.{c}") for c in "RGB"], -1)
    if over:
        place = np.stack([channel(f"Place.{c}") for c in "RGB"], -1) / np.maximum(channel("Cover.X"), 1e-3)[..., None] - AWAY
        light, whole = over(sc.frame_current, *_rays(sc), light, whole, cover, place)
    rgb = light / np.maximum(whole, 1e-4)[..., None]
    rgb = np.clip(rgb, 0, 1)
    rgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)  # the Standard view
    done = np.concatenate([rgb, whole[..., None]], -1)
    buf = oiio.ImageBuf(oiio.ImageSpec(done.shape[1], done.shape[0], 4, oiio.UINT8))
    buf.set_pixels(oiio.ROI(), done.astype(np.float32))
    buf.specmod().attribute("oiio:UnassociatedAlpha", 1)
    if not buf.write(str(path)):
        raise RuntimeError(buf.geterror())


def _encode(out_dir, dest, frames):
    dest.parent.mkdir(parents=True, exist_ok=True)
    fade = out_dir / "fade.png"
    _fade_mask(fade)
    over = (f"[0]format=rgba,split[c][a0];[a0]alphaextract[a];[1]format=gray[m];[a][m]blend=all_mode=multiply:shortest=1[a2];"
            f"[c][a2]alphamerge[f];color={BG}:s=720x720:r=30[bg];[bg][f]overlay=shortest=1")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", str(out_dir / "f%04d.png"),
                    "-framerate", "30", "-loop", "1", "-i", str(fade), "-filter_complex", over + ",format=yuv420p",
                    "-frames:v", str(frames), "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-movflags", "+faststart",
                    "-an", str(dest.with_suffix(".mp4"))], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(out_dir / "f0001.png"), "-i", str(fade),
                    "-filter_complex", over, "-frames:v", "1", "-q:v", "3", "-update", "1",
                    str(dest.with_suffix(".jpg"))], check=True)


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--clip")
    p.add_argument("--family", type=lambda s: s.split(","))
    p.add_argument("--all-using")
    p.add_argument("--frames", type=lambda s: [int(x) for x in s.split(",")])
    p.add_argument("--pose", action="store_true", help="the plain standing figure, stills with --frames")
    p.add_argument("--closeups", action="store_true")
    p.add_argument("--engine", default="cycles", choices=("cycles", "eevee"))
    p.add_argument("--look", action="store_true", help="quick stills with --frames: no checks, full effort")
    p.add_argument("--preview", action="store_true", help="fast solid-shaded sheet of the standing figure")
    p.add_argument("--zoom", help="with --preview: one region, see preview.ZOOMS")
    a = p.parse_args(argv)
    if a.preview:
        import motions.standing as standing
        import preview
        out_dir = OUT / "preview"
        out_dir.mkdir(parents=True, exist_ok=True)  # keeps the last sheet, for before/after
        _, rig, _ = build({"slug": "pose--standing", "key": "pose.standing"}, standing, out_dir)
        preview.sheet(rig, out_dir, a.zoom)
        return 0
    if a.pose:
        import motions.standing as standing
        look({"slug": "pose--standing", "key": "pose.standing"}, standing, a.frames or [1])
        return 0
    entries = select(manifest(), a.clip, a.family, a.all_using)
    if not entries:
        print("No clips match")
        return 1
    if a.look:
        if not a.frames:
            print("--look needs --frames")
            return 1
        for e in entries:
            look(e, motion.load(e["pattern"]), a.frames)
        return 0
    failed, skipped = [], []
    for e in entries:
        try:
            report = render_clip(e, motion.load(e["pattern"]), frames=a.frames, with_closeups=a.closeups,
                                 engine=a.engine)
        except NotImplementedError as why:  # a variant whose equipment is not built yet
            skipped.append(e["slug"])
            print("SKIPPED", e["slug"], why)
            continue
        if not report.ok:
            failed.append(e["slug"])
    print("FAILED" if failed else "ALL OK", failed, "skipped", len(skipped))
    return 2 if failed else 0


if __name__ == "__main__" and "--" in sys.argv:
    sys.exit(main(sys.argv[sys.argv.index("--") + 1:]))
