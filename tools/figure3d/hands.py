"""The hand poses every movement shares, stored in hands.json so no clip has to search for them:
"grip" closed round a 30 mm bar (found by grip.wrap on agg84's own skin), "flat" for a palm on the floor,
"loose" for an empty hand and "hook" for a bar that lies out on the fingers of a hand bent back under it. The first
three were made once for agg84 (commits d3989a6 and b2d650d); "hook" is built from them:

    blender -b --python tools/figure3d/hands.py -- hook"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402

STORE = Path(__file__).with_name("hands.json")
DIGITS = ("thumb", "index", "middle", "ring", "pinky")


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


def hook(poser, w=1.0, sides="lr"):
    """A barbell on the front of the shoulders: the hands go, by `w` 0..1, from closed round the bar to bent back under it
    with the bar out on the fingers."""
    blend(poser, "grip", "hook", w, sides)
    poser.bar_in_hand.update({s: Matrix(poser.poses["bar"][s]).lerp(Matrix(poser.poses["hook_bar"][s]), w) for s in sides})


def on_ball(poser):
    """Palms on a ball the size of a head or larger: the fingers follow it, the thumbs are held out as on a floor."""
    blend(poser, "loose", "flat", 0.35)
    poser.fingers.update({n: Matrix(m) for n, m in poser.poses["flat"].items() if n.startswith("thumb")})


HOOK = (0.120, 0.014)  # where the bar lies: along the hand from the wrist, and out from the palm


def build_hook():
    """Hook the fingers round a bar that lies on them, and store the joints beside the other poses."""
    import equipment
    import figure
    import grip

    body, rig = figure.load_agg84()
    figure.show_skin(False)
    data = json.loads(STORE.read_text())
    pose, place = {n: [list(r) for r in Matrix(m).lerp(Matrix(data["grip"][n]), 0.5)] for n, m in data["loose"].items() if n.startswith("thumb")}, {}
    for side in "lr":
        hand = rig.matrix_world @ rig.pose.bones[f"hand_{side}"].matrix
        along, palm = (hand.to_3x3() @ v for v in grip.rest_frame(rig, side))
        at = hand.translation + HOOK[0] * along + HOOK[1] * palm
        axes = grip.curl_axes(rig, side, palm)
        print("HOOK", side, grip.wrap(rig, side, axes, at, along.cross(palm), equipment.BAR_RADIUS, palm, along, back=0.65))
        axis, sign = axes["pinky"]
        for i, deg in enumerate((-25, 15, 10), 1):  # too short to reach round the bar: it rests under it
            e = [0.0, 0.0, 0.0]
            e[axis] = sign * math.radians(deg)
            grip._set(rig, f"pinky_0{i}_{side}", e)
        bpy.context.view_layer.update()
        pose |= {n: [list(r) for r in rig.pose.bones[n].matrix_basis] for n in (f"{d}_0{i}_{side}" for d in DIGITS[1:] for i in (1, 2, 3))}
        bar, slide = Matrix(data["bar"][side]), hand.inverted().to_3x3() @ along.cross(palm)
        spot = hand.inverted() @ at
        bar.translation = spot + (bar.translation - spot).dot(slide) * slide
        place[side] = [list(r) for r in bar]
    STORE.write_text(json.dumps({**data, "hook": pose, "hook_bar": place}))


if __name__ == "__main__" and sys.argv[-1] == "hook":
    build_hook()
