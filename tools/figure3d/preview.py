"""Fast shape preview of the standing figure: four angles and the reference in one sheet, body parts lettered so the
owner can say "D smalare". Solid shading, not the look of the clips; judge that with `render.py --pose`.

    npm run figure3d:preview    writes .figure3d-out/preview/sheet.png, and compare.png (last sheet above the new one)
    npm run figure3d:preview -- --zoom ben    one region, the clips' 3/4 view beside the reference: zoom-ben.png
"""
import subprocess
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

import stage
from rig import world

W, H = 500, 900
LENS = 85
REF = Path(__file__).resolve().parents[2] / ".figure-spike" / "referens" / "ref1.png"
# name, direction from the figure to the camera
VIEWS = (("front", (0, -1, 0.05)), ("threequarter", (-2.2, -3.6, 0.6)), ("side", (-1, 0, 0.05)), ("back", (0, 1, 0.05)))
# label: (bone, from, to) along the bone, and the half width in metres. All on the front view, the figure's right
# side (left in the picture). What each letter is shaped by (figure.py ATHLETE targets, anatomy.py functions):
PARTS = {
    "A_hals": ([("neck_01", 0, 1), ("head", 0, 1)], 0.09),  # neck-circ; egg_head()
    "B_axel": ([("upperarm_r", -0.1, 0.12)], 0.07),  # shoulder-muscle, shoulder-dist; upperarm()
    "C_bröst": ([("spine_03", 0.85, 1.45)], 0.12),  # pectoral, dorsi; torso()
    "D_mage": ([("spine_01", 0.2, 1), ("spine_02", 0, 1)], 0.11),  # waist-circ, underbust, stomach-tone; torso()
    "E_överarm": ([("upperarm_r", 0.35, 0.85)], 0.06),  # upperarm-muscle/circ/scale; upperarm()
    "F_underarm": ([("lowerarm_r", 0.12, 0.8)], 0.05),  # lowerarm-*; forearm()
    "G_hand": ([("hand_r", 0, 1), ("middle_03_r", 1, 1)], 0.05),  # hand-scale, finger diameter
    "H_höft": ([("pelvis", 0, 0), ("thigh_r", 0.2, 0.2)], 0.13),  # hips-circ, hip-scale; shorts()
    "I_lår": ([("thigh_r", 0.38, 0.92)], 0.09),  # thigh-circ, upperleg-muscle/fat; thigh()
    "J_underben": ([("calf_r", 0.12, 0.85)], 0.07),  # lowerleg-muscle/fat; calf()
    "K_fot": ([("foot_r", 0, 1), ("ball_r", 1, 1)], 0.07),
}


# region: (bottom, top) in metres, the letters shown, and the matching crop of the reference (w:h:x:y)
ZOOMS = {"ben": ((-0.1, 1.02), "HIJK", "340:540:420:475"),
         "hoft": ((0.6, 1.32), "DHI", "270:400:440:380")}


def _box(sc, cam, rig, bones, half):
    xs, ys = [], []
    right = cam.matrix_world.to_3x3() @ Vector((1, 0, 0))
    for bone, a, b in bones:
        for t in (a, b):
            p = world(rig, bone).lerp(world(rig, bone, tail=True), t)
            for side in (-half, half):
                v = world_to_camera_view(sc, cam, p + right * side)
                xs.append(v.x * W)
                ys.append((1 - v.y) * H)
    x, y = max(0, min(xs)), max(0, min(ys))
    return x, y, min(W, max(xs)) - x, max(14, min(H, max(ys)) - y)


def _boxes(png, specs):
    subprocess.run(["swift", str(Path(__file__).with_name("rutor.swift")), str(png), str(png), *specs], check=True)


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True)


def _solid(sc):
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.view_settings.view_transform = "Standard"
    shading = sc.display.shading
    shading.light, shading.color_type = "STUDIO", "OBJECT"
    shading.show_cavity, shading.cavity_type = True, "BOTH"  # makes the grooves readable
    shading.show_specular_highlight = False
    for ob in sc.objects:
        ob.color = (0.07, 0.07, 0.08, 1) if ob.name == "Shorts" else (0.55, 0.55, 0.57, 1)
        if getattr(ob, "is_shadow_catcher", False):
            ob.hide_render = True


def sheet(rig, out_dir, zoom=None):
    out_dir = Path(out_dir)
    sc = bpy.context.scene
    _solid(sc)
    (low, high), letters, crop = ZOOMS[zoom] if zoom else ((None, None), None, "520:960:345:65")
    stem = f"zoom-{zoom}" if zoom else "sheet"
    new, old = out_dir / f"{stem}.png", out_dir / f"{stem}-prev.png"
    if new.exists():
        new.replace(old)
    panels = []
    lettered = "threequarter" if zoom else "front"
    for name, direction in VIEWS:
        if zoom and name != lettered:  # the users only ever see this angle
            continue
        if zoom:  # 36 mm sensor along the taller side
            target = Vector((0, 0, (low + high) / 2))
            cam = stage.camera(target + Vector(direction).normalized() * (high - low) * 1.08 * LENS / 36, target, LENS)
            bpy.context.view_layer.update()
        else:
            cam = stage.fit_camera(direction, LENS, [rig], frames=[1], margin=0.04)
        sc.render.filepath = str(out_dir / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        panels.append(out_dir / f"{name}.png")
        if name == lettered:
            specs = []
            for label, (bones, half) in PARTS.items():
                if letters and label[0] not in letters:
                    continue
                x, y, w, h = _box(sc, cam, rig, bones, half)
                assert w > 5, f"box {label} is outside the picture"
                specs.append(f"{label} {x:.0f} {y:.0f} {w:.0f} {h:.0f}")
            _boxes(panels[-1], specs)
    if REF.exists():  # the owner's picture, local only
        ref = out_dir / "ref.png"
        _ffmpeg("-i", REF, "-f", "lavfi", "-i", "color=white:s=1024x1024", "-filter_complex",
                f"[1][0]overlay,crop={crop},scale={W}:{H}:force_original_aspect_ratio=decrease,"
                f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:white", "-frames:v", "1", ref)
        panels.insert(0 if zoom else 1, ref)
    n = len(panels)
    inputs = [a for p in panels for a in ("-i", p)]
    # same pixel format first: hstack would otherwise take the first panel's and drop the renders' transparency
    graph = f"color=white:s={W * n}x{H}[bg];" + "".join(f"[{i}]format=rgba[p{i}];" for i in range(n))
    graph += "".join(f"[p{i}]" for i in range(n))
    _ffmpeg(*inputs, "-filter_complex", f"{graph}hstack=inputs={n}[fg];[bg][fg]overlay=shortest=1", "-frames:v", "1", new)
    if old.exists():
        both = out_dir / (f"compare-{zoom}.png" if zoom else "compare.png")
        _ffmpeg("-i", old, "-i", new, "-filter_complex", "vstack", "-frames:v", "1", both)
        _boxes(both, [f"FÖRE 1 1 {W * n - 2} {H - 2}", f"NU 1 {H + 1} {W * n - 2} {H - 2}"])
