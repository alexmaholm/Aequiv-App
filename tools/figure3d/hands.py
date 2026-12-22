"""The hand poses every movement shares, stored in hands.json so no clip has to search for them:
"grip" closed round a 30 mm bar (found by grip.wrap on agg84's own skin), "flat" for a palm on the floor and
"loose" for an empty hand. Rebuild the grip after changing the figure's hand:

    blender -b --python tools/figure3d/hands.py -- build"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bpy  # noqa: E402
from mathutils import Matrix, Quaternion  # noqa: E402

STORE = Path(__file__).with_name("hands.json")
DIGITS = ("thumb", "index", "middle", "ring", "pinky")
LOOSE = {1: 14, 2: 18, 3: 12}  # degrees each finger joint curls in an empty hand
THUMB = {1: 20, 2: 6, 3: 4}  # and how far the thumb is held out from a flat hand, which then rests on all of its palm


def load(poser, name="grip"):
    """Give a Poser the finger pose `name` and where a held bar lies in each hand."""
    if not STORE.is_file():
        return
    data = json.loads(STORE.read_text())
    use(poser, name, data)
    poser.bar_in_hand = {s: Matrix(m) for s, m in data["bar"].items()}


def use(poser, name, data=None, sides="lr"):
    data = data or json.loads(STORE.read_text())
    poser.fingers.update({b: Matrix(m) for b, m in data[name].items() if b[-1] in sides})


def blend(poser, a, b, w, sides="lr"):
    """The fingers part way, `w` 0..1, from the pose `a` to the pose `b`: for a hand that opens or closes in a clip."""
    data = json.loads(STORE.read_text()) if not hasattr(poser, "poses") else poser.poses
    poser.poses = data
    poser.fingers.update({n: Matrix(data[a][n]).lerp(Matrix(data[b][n]), w) for n in data[a] if n[-1] in sides})


def on_ball(poser):
    """Palms on a ball the size of a head or larger: the fingers follow it, the thumbs are held out as on a floor."""
    blend(poser, "loose", "flat", 0.35)
    poser.fingers.update({n: Matrix(m) for n, m in poser.poses["flat"].items() if n.startswith("thumb")})


def thumbs_out(loose):
    """The thumbs turned the other way than they curl."""
    out = {}
    for n, i in ((f"thumb_0{i}_{s}", i) for i in THUMB for s in "lr"):
        axis = Matrix(loose[n]).to_quaternion().to_axis_angle()[0]
        out[n] = [list(r) for r in Quaternion(axis, -math.radians(THUMB[i])).to_matrix().to_4x4()]
    return out


def build():
    """Close both hands on a bar with the arms hanging, palms forward, and store the joints."""
    import equipment
    import figure
    import grip
    from rig import world
    import motions.curl as curl

    body, rig = figure.load_agg84()
    figure.show_skin(False)
    names = [f"{d}_0{i}_{s}" for d in DIGITS for i in (1, 2, 3) for s in "lr"]
    flat = {n: [list(r) for r in rig.pose.bones[n].matrix_basis] for n in names}
    axes = {s: grip.curl_axes(rig, s, grip.palm_now(rig, s)) for s in "lr"}
    for side in "lr":
        for digit in DIGITS:
            axis, sign = axes[side][digit]
            for i in (1, 2, 3):
                e = [0.0, 0.0, 0.0]
                e[axis] = sign * math.radians(LOOSE[i] * (0.5 if digit == "thumb" else 1))
                grip._set(rig, f"{digit}_0{i}_{side}", e)
    bpy.context.view_layer.update()
    loose = {n: [list(r) for r in rig.pose.bones[n].matrix_basis] for n in names}
    for n in names:
        rig.pose.bones[n].matrix_basis = Matrix.Identity(4)
    bar = {}
    for side, sx in (("l", 1), ("r", -1)):
        bell = curl.arm(rig, side, sx, axes[side])
        bpy.context.view_layer.update()
        m = (rig.matrix_world @ rig.pose.bones[f"hand_{side}"].matrix).inverted() @ bell.matrix_world
        bar[side] = [list(r) for r in m]
    closed = {n: [list(r) for r in rig.pose.bones[n].matrix_basis] for n in names}
    STORE.write_text(json.dumps({"bar": bar, "grip": closed, "flat": {**flat, **thumbs_out(loose)}, "loose": loose}))
    print("HANDS stored", equipment.BAR_RADIUS, world(rig, "hand_l"))


if __name__ == "__main__" and sys.argv[-1] == "build":
    build()
