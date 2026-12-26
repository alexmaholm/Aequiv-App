"""Close-ups for checking a clip by eye: both hands, both shoulders and both feet from several sides,
at a few frames, on one contact sheet per frame."""
import subprocess
from pathlib import Path

import bpy
from mathutils import Vector

import stage
from rig import world

VIEWS = {
    "hand_r": {"front": (0.0, -0.45, 0.05), "top": (-0.05, -0.08, 0.45), "under": (-0.1, 0.1, -0.45), "back": (-0.2, 0.45, 0.1)},
    "hand_l": {"front": (0.0, -0.45, 0.05), "back": (0.2, 0.45, 0.1)},
    "upperarm_r": {"rear": (-0.25, 0.6, 0.15), "front": (-0.2, -0.65, 0.1)},
    "upperarm_l": {"rear": (0.25, 0.6, 0.15)},
    "foot_r": {"side": (-0.5, -0.2, 0.1), "front": (0.0, -0.5, 0.15)},
    "foot_l": {"side": (0.5, -0.2, 0.1)},
}


def render(rig, out_dir, frames):
    """Writes out_dir/closeup-<frame>.png (a 4-wide grid of every view) and returns the paths."""
    sc = bpy.context.scene
    keep = (sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath, sc.camera)
    sc.render.resolution_x = sc.render.resolution_y = 400
    out_dir = Path(out_dir)
    sheets = []
    for f in frames:
        sc.frame_set(f)
        shots = []
        for bone, views in VIEWS.items():
            c = world(rig, bone)
            for name, off in views.items():
                stage.camera(c + Vector(off), c, lens=50)
                path = out_dir / f"cu-{f:04d}-{bone}-{name}.png"
                sc.render.filepath = str(path)
                bpy.ops.render.render(write_still=True)
                shots.append(path)
        sheet = out_dir / f"closeup-{f:04d}.png"
        _sheet(shots, sheet)
        sheets.append(sheet)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath, sc.camera = keep
    return sheets


def _sheet(shots, out, cols=4):
    rows = -(-len(shots) // cols)
    args, chains = [], []
    for i, p in enumerate(shots):
        args += ["-i", str(p)]
        chains.append(f"color=0xF4F5F7:s=400x400[b{i}];[b{i}][{i}]overlay=shortest=1[o{i}]")
    blanks = rows * cols - len(shots)
    for k in range(blanks):
        chains.append(f"color=0xF4F5F7:s=400x400:d=0.04[o{len(shots) + k}]")
    grid = "".join(f"[o{i}]" for i in range(rows * cols))
    layout = "|".join(f"{(i % cols) * 400}_{(i // cols) * 400}" for i in range(rows * cols))
    chains.append(f"{grid}xstack=inputs={rows * cols}:layout={layout}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, "-filter_complex", ";".join(chains),
                    "-frames:v", "1", str(out)], check=True)
