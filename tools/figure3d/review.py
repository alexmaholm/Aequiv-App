"""Review reel: the given clips one after another, each played twice under a label with its slug and
the names of every exercise that shows it, so a clip shared by exercises that look different is
caught. Runs with the system python3 (no Blender):

    python3 tools/figure3d/review.py squat--base--barbell lunge--base--dumbbell ...
"""
import datetime
import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLIPS = ROOT / "src" / "assets" / "clips"
OUT = ROOT / ".figure3d-out"


def label(entry):
    names = ", ".join(e["name"] for e in entry["exercises"])
    return entry["slug"] + "\n" + "\n".join(textwrap.wrap(names, 46))


def _label_png(text, path):
    subprocess.run(["swift", str(HERE / "label.swift"), text, str(path)], check=True)


def main(slugs):
    manifest = {e["slug"]: e for e in json.loads((HERE / "clips.json").read_text())}
    OUT.mkdir(exist_ok=True)
    out = OUT / f"review-{datetime.datetime.now():%Y%m%d-%H%M}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for i, slug in enumerate(slugs):
            png = Path(tmp) / f"l{i}.png"
            _label_png(label(manifest[slug]), png)
            part = Path(tmp) / f"p{i}.mp4"
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", "1", "-i", str(CLIPS / f"{slug}.mp4"),
                            "-i", str(png), "-filter_complex", "[0][1]overlay=0:0,format=yuv420p",
                            "-c:v", "libx264", "-crf", "22", "-r", "30", str(part)], check=True)
            parts.append(part)
        lst = Path(tmp) / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    print(out)
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
