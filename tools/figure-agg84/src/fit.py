"""Fit MPFB detail targets and pose to the reference silhouettes (front + side).

Run: FIT_ROUNDS=4 Blender -b -P fit.py
Builds the figure once, then varies shape-key target values and a few pose angles,
renders flat alpha silhouettes and maximises IoU against the reference masks.
Writes the best values to fit_result.json (read by build_figure.py).
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_figure as bf  # noqa: E402
import measure  # noqa: E402

REF_DIR = os.path.expanduser("~/Developer/aequiv/assets/figure-reference")
OUT = os.path.join(HERE, "out", "fit")
SCALE = 1.0 if os.environ.get("FIT_STAGE") == "head" else 0.5  # body fits at half resolution

# Symmetric parameters: value in [-1, 1]; >0 drives the "-incr" target, <0 the "-decr" one.
PAIRED = ["upperarm-muscle", "upperarm-scale-horiz", "upperarm-scale-depth", "lowerarm-muscle",
          "lowerarm-scale-horiz", "upperleg-muscle", "upperleg-scale-horiz", "upperleg-scale-depth",
          "lowerleg-muscle", "lowerleg-scale-horiz", "lowerleg-scale-depth", "upperarm-shoulder-muscle"]
SINGLE = ["torso-muscle-dorsi", "torso-scale-horiz", "torso-scale-depth", "measure-shoulder-dist",
          "torso-vshape", "torso-muscle-pectoral", "head-scale-horiz", "head-scale-vert",
          "head-scale-depth", "neck-scale-horiz", "neck-scale-depth", "measure-neck-height",
          "hip-scale-horiz", "hip-scale-depth", "measure-waist-circ", "measure-ankle-circ",
          "buttocks-volume", "stomach-tone"]
POSE = {"clavicle_drop_deg": (0.0, -10, 25), "arm_extra_deg": (0.0, -15, 15),
        "leg_in_deg": (3.0, -2, 8), "side_arm_out_deg": (9.0, 3, 20),
        "forearm_out_deg": (0.0, -15, 20), "spine_pitch_deg": (0.0, -10, 10),
        "neck_pitch_deg": (0.0, -15, 15)}
# Bounds where ref-front/ref-side plainly show the anatomy; the silhouette alone would trade it away.
ANATOMY = {"upperarm-shoulder-muscle": (0.0, 1.0), "torso-muscle-pectoral": (0.2, 1.0),
           "torso-vshape": (-0.3, 0.6), "buttocks-volume": (0.0, 1.0),
           "lowerarm-scale-horiz": (-1.0, 0.4), "lowerleg-scale-horiz": (-1.0, 0.4),
           "measure-ankle-circ": (-1.0, 0.4), "measure-neck-height": (-0.4, 1.0),
           "head-scale-vert": (-1.0, 0.4)}
LIMIT = 1.0  # past 1 the targets fit the silhouette but break the anatomy (neck, wrists)
PENALTY = 0.0008  # per unit^2 of target value: prefer modest shapes over silhouette-chasing extremes


HEAD = ["LR:cheek-bones-incr|cheek-bones-decr", "LR:cheek-volume-incr|cheek-volume-decr",
        "LR:cheek-trans-up|cheek-trans-down", "chin-bones-incr|chin-bones-decr",
        "chin-height-incr|chin-height-decr", "chin-jaw-drop-incr|chin-jaw-drop-decr",
        "chin-prognathism-incr|chin-prognathism-decr", "chin-prominent-incr|chin-prominent-decr",
        "chin-width-incr|chin-width-decr", "eyebrows-trans-forward|eyebrows-trans-backward",
        "eyebrows-trans-up|eyebrows-trans-down", "forehead-scale-vert-incr|forehead-scale-vert-decr",
        "forehead-temple-incr|forehead-temple-decr", "forehead-trans-forward|forehead-trans-backward",
        "nose-scale-depth-incr|nose-scale-depth-decr", "nose-scale-horiz-incr|nose-scale-horiz-decr",
        "nose-scale-vert-incr|nose-scale-vert-decr", "nose-trans-forward|nose-trans-backward",
        "nose-trans-up|nose-trans-down", "nose-hump-incr|nose-hump-decr",
        "mouth-trans-forward|mouth-trans-backward", "mouth-scale-horiz-incr|mouth-scale-horiz-decr",
        "head-scale-horiz-incr|head-scale-horiz-decr", "head-scale-vert-incr|head-scale-vert-decr",
        "head-scale-depth-incr|head-scale-depth-decr", "head-back-scale-depth-incr|head-back-scale-depth-decr",
        "neck-scale-horiz-incr|neck-scale-horiz-decr", "neck-scale-depth-incr|neck-scale-depth-decr",
        "measure-neck-height-incr|measure-neck-height-decr", "LR:ear-scale-incr|ear-scale-decr"]
STAGE = os.environ.get("FIT_STAGE", "body")


def param_list():
    if STAGE == "head":
        return HEAD
    return PAIRED + SINGLE


def target_names(param):
    """Return (positive targets, negative targets) for a parameter."""
    if "|" in param:
        lr = param.startswith("LR:")
        pos, neg = param.removeprefix("LR:").split("|")
        sides = ("l-", "r-") if lr else ("",)
        return [s + pos for s in sides], [s + neg for s in sides]
    if param in PAIRED:
        return ([f"{s}-{param}-incr" for s in ("l", "r")], [f"{s}-{param}-decr" for s in ("l", "r")])
    return [f"{param}-incr"], [f"{param}-decr"]


def initial_params(p):
    """Start from the values build_figure currently uses."""
    params = {}
    for name in param_list():
        pos, neg = target_names(name)
        params[name] = p["targets"].get(pos[0], 0.0) - p["targets"].get(neg[0], 0.0)
    if STAGE != "head":
        for k, (default, _, _) in POSE.items():
            params[k] = p.get(k, default)
    return params


def ensure_targets(basemesh):
    """Load every fitted target at weight 0; drop parameters whose targets do not exist."""
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService as TS
    keys = basemesh.data.shape_keys.key_blocks
    usable = []
    for name in param_list():
        pos, neg = target_names(name)
        paths = {t: TS.target_full_path(t) for t in pos + neg}
        if not all(paths.values()):
            print(f"FIT skip {name}: missing {[t for t, v in paths.items() if not v]}", flush=True)
            continue
        for t, path in paths.items():
            if t not in keys:
                TS.load_target(basemesh, path, weight=0.0, name=t)
            keys[t].slider_max = LIMIT
        usable.append(name)
    return usable


def resolved_targets(params, names):
    out = {}
    for name in names:
        pos, neg = target_names(name)
        for t in pos:
            out[t] = round(max(params[name], 0.0), 3)
        for t in neg:
            out[t] = round(max(-params[name], 0.0), 3)
    return out


def apply_params(basemesh, params, names):
    keys = basemesh.data.shape_keys.key_blocks
    for t, v in resolved_targets(params, names).items():
        keys[t].value = v


def rotate_about_y(arm, bone, degrees):
    pb = arm.pose.bones[bone]
    head = pb.head.copy()
    pb.matrix = (Matrix.Translation(head) @ Matrix.Rotation(math.radians(degrees), 4, "Y")
                 @ Matrix.Translation(-head) @ pb.matrix)
    bpy.context.view_layer.update()


def pose(arm, params, view):
    bf.pose_for_view({**params}, view)


def head_band(mask):
    """Keep the head and neck: the top 17% of the figure, blank everywhere else."""
    rows = np.flatnonzero(mask.any(1))
    top, bottom = rows[0], rows[-1]
    out = np.zeros_like(mask)
    end = int(top + 0.17 * (bottom - top))
    out[top:end] = mask[top:end]
    return out


def save_result(best, params, names):
    result = {"iou": best, "stage": STAGE, "params": params,
              "targets": resolved_targets(params, names),
              "pose": {k: params[k] for k in POSE if k in params}}
    with open(os.path.join(HERE, f"fit_result_{STAGE}.json"), "w") as f:
        json.dump(result, f, indent=1)


def align(ref, ours):
    """Scale `ours` so its figure spans the same rows as `ref`, centre on mass; return IoU."""
    def bbox(m):
        rows = np.flatnonzero(m.any(1))
        top, bottom = rows[0], rows[-1]
        # Centre on the torso band: the floor shadow and feet would pull a whole-mask centroid.
        # Centre on the lower legs: arms reach into the torso band and a pose error there
        # would otherwise be learnt as a body-shape change.
        band = m[int(top + 0.66 * (bottom - top)):int(top + 0.84 * (bottom - top))]  # above the floor shadow
        return top, bottom, np.nonzero(band)[1].mean()
    rt, rb, rc = bbox(ref)
    ot, ob, oc = bbox(ours)
    s = (ob - ot) / max(rb - rt, 1)
    yy, xx = np.mgrid[0:ref.shape[0], 0:ref.shape[1]]
    sy = np.clip(np.round(ot + (yy - rt) * s).astype(int), 0, ours.shape[0] - 1)
    sx = np.clip(np.round(oc + (xx - rc) * s).astype(int), 0, ours.shape[1] - 1)
    # Score rows from just above the soles: the reference's floor shadow lives below that.
    scored = (yy >= rt) & (yy <= rb - 0.04 * (rb - rt))
    ref = ref & scored
    best = (-1.0, None)
    for dx in range(-14, 15, 2):  # the reference is not exactly centred on the camera axis
        warped = np.roll(ours[sy, sx], dx, axis=1) & scored
        iou = (warped & ref).sum() / max((warped | ref).sum(), 1)
        if iou > best[0]:
            best = (iou, warped)
    return best


def main():
    rounds = int(os.environ.get("FIT_ROUNDS", "4"))
    os.makedirs(OUT, exist_ok=True)
    p = bf.params()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    basemesh = bf.build_human(p)
    zs = [v.co.z for v in basemesh.data.vertices]
    height = max(zs) - min(zs)
    cam, cam_z = bf.setup_stage(p, height)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "FLAT"
    scene.display.shading.color_type = "SINGLE"
    scene.render.film_transparent = True
    scene.render.resolution_percentage = int(SCALE * 100)
    for o in bpy.data.objects:
        if o.type == "MESH" and o != basemesh:
            o.hide_render = True  # shells and proxies are baked to the start shape; the body alone is fitted
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    names = ensure_targets(basemesh)

    refs = {}
    for view in ("front", "side"):
        px = measure.load(os.path.join(REF_DIR, f"ref-{view}.jpg"))
        m = measure.ref_mask(px, edge_only_below=0.58 if view == "front" else None)
        m = m[::2, ::2] if SCALE == 0.5 else m
        refs[view] = head_band(m) if STAGE == "head" else m
        measure.save_mask(refs[view], os.path.join(OUT, f"ref_{view}.png"))

    from bl_ext.blender_org.mpfb.services.rigservice import RigService

    def evaluate(params, save=None):
        apply_params(basemesh, params, names)
        for pb in arm.pose.bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        RigService.refit_existing_armature(arm, basemesh)  # joints follow the new shape, as in the real build
        score = -PENALTY * sum(params[n] ** 2 for n in names)
        for view in ("front", "side"):
            pose(arm, params, view)
            path = os.path.join(OUT, f"cur_{view}.png")
            bf.place_camera(cam, cam_z, view, p)
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            ours = measure.render_mask(measure.load(path))
            if STAGE == "head":
                ours = head_band(ours)
            for img in list(bpy.data.images):
                if img.filepath == path:
                    bpy.data.images.remove(img)
            iou, warped = align(refs[view], ours)
            score += iou
            if save:
                diff = np.zeros(refs[view].shape + (4,), dtype=np.float32)
                diff[..., 0] = warped & ~refs[view]   # red: ours only
                diff[..., 2] = refs[view] & ~warped   # blue: reference only
                diff[..., 1] = (warped & refs[view]) * 0.5
                diff[..., 3] = 1
                img = bpy.data.images.new("d", diff.shape[1], diff.shape[0])
                img.pixels.foreach_set(diff[::-1].ravel())
                img.filepath_raw = os.path.join(OUT, f"{save}_{view}.png")
                img.file_format = "PNG"
                img.save()
        return score / 2

    params = {k: v for k, v in initial_params(p).items() if k in names or k in POSE}
    best = evaluate(params, save="start")
    print(f"FIT start iou={best:.4f}", flush=True)
    t0 = time.time()
    step = 0.4
    for rnd in range(rounds):
        improved = False
        for name in list(params):
            lo, hi = ANATOMY.get(name, (-LIMIT, LIMIT))
            scale = 1.0
            if name in POSE:
                _, lo, hi = POSE[name]
                scale = 10.0
            for direction in (1, -1):
                trial = dict(params)
                trial[name] = min(max(params[name] + direction * step * scale, lo), hi)
                if trial[name] == params[name]:
                    continue
                score = evaluate(trial)
                if score > best + 1e-4:
                    best, params, improved = score, trial, True
                    print(f"FIT r{rnd} {name}={trial[name]:+.2f} iou={best:.4f}", flush=True)
                    break
        if not improved:
            step /= 2
        print(f"FIT round {rnd} done step={step:.3f} iou={best:.4f} t={time.time() - t0:.0f}s", flush=True)
        save_result(best, params, names)
    evaluate(params, save="end")
    print(f"FIT final iou={best:.4f}", flush=True)


main()
