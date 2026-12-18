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
import muscles  # noqa: E402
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
    figure.work_mask(body, muscles.masks(rig, clip.muscles))
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, clip.frames
    direction, lens = clip.camera
    stage.fit_camera(direction, lens, [body, *clip.show], frames=range(1, clip.frames + 1, 6))
    return body, rig, clip


def render_clip(entry, module, clips_dir=CLIPS, out_root=OUT, frames=None, with_closeups=False,
                engine="cycles"):
    out_dir = Path(out_root) / entry["slug"]
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    body, rig, clip = build(entry, module, out_dir, engine)
    report = checks.run_checks(body, rig, range(1, clip.frames + 1), clip.contacts, clip.anchors,
                               allow_touch=clip.allow_touch)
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
            sc.render.filepath = str(out_dir / f"f{f:04d}.png")
            bpy.ops.render.render(write_still=True)
        return report
    sc.render.filepath = str(out_dir / "f")
    bpy.ops.render.render(animation=True)
    _encode(out_dir, Path(clips_dir) / entry["slug"], clip.frames)
    return report


def _encode(out_dir, dest, frames):
    dest.parent.mkdir(parents=True, exist_ok=True)
    over = f"color={BG}:s=720x720:r=30[bg];[bg][0]overlay=shortest=1,format=yuv420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", "30", "-i", str(out_dir / "f%04d.png"),
                    "-filter_complex", over, "-frames:v", str(frames), "-c:v", "libx264", "-crf", "22",
                    "-movflags", "+faststart", str(dest.with_suffix(".mp4"))], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(out_dir / "f0001.png"), "-filter_complex",
                    f"color={BG}:s=720x720[bg];[bg][0]overlay=shortest=1", "-frames:v", "1", "-q:v", "3",
                    str(dest.with_suffix(".jpg"))], check=True)


def main(argv):
    p = argparse.ArgumentParser()
    p.add_argument("--clip")
    p.add_argument("--family", type=lambda s: s.split(","))
    p.add_argument("--all-using")
    p.add_argument("--frames", type=lambda s: [int(x) for x in s.split(",")])
    p.add_argument("--closeups", action="store_true")
    p.add_argument("--engine", default="cycles", choices=("cycles", "eevee"))
    a = p.parse_args(argv)
    entries = select(manifest(), a.clip, a.family, a.all_using)
    if not entries:
        print("No clips match")
        return 1
    failed = []
    for e in entries:
        report = render_clip(e, motion.load(e["pattern"]), frames=a.frames, with_closeups=a.closeups,
                             engine=a.engine)
        if not report.ok:
            failed.append(e["slug"])
    print("FAILED" if failed else "ALL OK", failed)
    return 2 if failed else 0


if __name__ == "__main__" and "--" in sys.argv:
    sys.exit(main(sys.argv[sys.argv.index("--") + 1:]))
