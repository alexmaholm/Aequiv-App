"""Reference above, our figure below, same scale (2 px per mm) with a 50 mm grid, for tracing muscle borders.
Run: Blender -b -P tracegrid.py -- <blend> <out_prefix>   Frame: across -0.30..0.30 m, z 1.72..1.34 m."""
import math
import os
import sys
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
blend, prefix = sys.argv[sys.argv.index("--") + 1:][:2]
W, H, S = 0.60, 0.38, 2000            # metres, metres, pixels per metre
TOP = float(os.environ.get("TG_TOP", "1.72"))
# view: (picture, camera angle, metres per picture pixel, crown row, picture column of the body's middle)
VIEWS = {"rakt": ("mal_b", 0, 0.001023, 33, 218.0), "front": ("mal_b", 25, 0.001023, 33, 218.0), "side": ("mal_a", 90, 0.001124, 31, 229.97), "back": ("mal_c", 180, 0.001095, 33, 228.0)}


def pixels(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]


def grid(a):
    a = a.copy()
    for k in range(0, int(W * 20) + 1):
        x = min(int(k * 0.05 * S), a.shape[1] - 1)
        a[:, x, :3] = (1, .3, .3) if k * 50 % 100 == 0 else (.3, .7, .3)
    for k in range(int(math.floor(TOP * 20)), 0, -1):
        y = int((TOP - k * 0.05) * S)
        if 0 <= y < a.shape[0]:
            a[y, :, :3] = (1, .3, .3) if k % 2 == 0 else (.3, .7, .3)
    return a


bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
for o in scene.objects:
    if o.is_shadow_catcher:
        o.hide_render = True
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.single_color = "STUDIO", "SINGLE", (0.6, 0.6, 0.6)
sh.show_cavity, sh.cavity_type = True, "WORLD"
scene.render.resolution_x, scene.render.resolution_y = int(W * S), int(H * S)
cam = scene.camera
cam.data.ortho_scale = W
for name, (ref, angle, mpp, crown, mid) in VIEWS.items():
    r = math.radians(angle)
    cam.location = (4 * math.sin(r), -4 * math.cos(r), TOP - H / 2)
    cam.rotation_euler = (math.radians(90), 0, r)
    scene.render.filepath = f"{HERE}out/_tg.png"
    bpy.ops.render.render(write_still=True)
    ours = pixels(scene.render.filepath)
    ours[..., :3] *= ours[..., 3:]
    src = pixels(f"{HERE}ref/{ref}.png")
    yy, xx = np.mgrid[0:int(H * S), 0:int(W * S)]
    row = crown + (1.934 - (TOP - yy / S)) / mpp
    col = mid + (xx / S - W / 2) / mpp
    ok = (row >= 0) & (row < src.shape[0] - 1) & (col >= 0) & (col < src.shape[1] - 1)
    r0, c0 = np.clip(row.astype(int), 0, src.shape[0] - 2), np.clip(col.astype(int), 0, src.shape[1] - 2)
    fr, fc = (row - r0)[..., None], (col - c0)[..., None]
    t = (src[r0, c0] * (1 - fr) * (1 - fc) + src[r0 + 1, c0] * fr * (1 - fc) + src[r0, c0 + 1] * (1 - fr) * fc + src[r0 + 1, c0 + 1] * fr * fc)
    t = np.where(ok[..., None], t, 0)
    both = np.concatenate([grid(t), grid(ours)], 0)
    both[..., 3] = 1
    im = bpy.data.images.new("x", both.shape[1], both.shape[0])
    im.pixels = both[::-1].ravel()
    im.filepath_raw, im.file_format = f"{prefix}_{name}.png", "PNG"
    im.save()
b = bpy.data.objects["AequivAthlete.body"]
print("MODS", [(m.name, m.type) for m in b.modifiers], len(b.data.vertices), b.data.shape_keys)
