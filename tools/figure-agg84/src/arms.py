"""Slightly fuller arms. The photo reference (ref-side.jpg) has arms about as thick as ours but a slimmer trunk, so this stays small
and even from shoulder to wrist: copying the drawn target's arm (ref/mal_a.png) gave swollen arms with a step at the elbow.
Each section across the bone is stretched as a whole, so the arm keeps its shape and the bones stay where they are."""
import numpy as np

from plates import _links, _smooth, smoothstep

# along the arm (0 shoulder, 1 elbow, 2 wrist): metres added behind, metres added in front, width factor
GROW = ((-0.45, 0.000, 0.000, 1.00), (-0.15, 0.012, 0.000, 1.00), (0.15, 0.018, 0.002, 1.02), (0.50, 0.014, 0.003, 1.04), (1.00, 0.009, 0.004, 1.05),
        (1.30, 0.007, 0.005, 1.06), (1.65, 0.004, 0.003, 1.04), (2.00, 0.000, 0.000, 1.00))
HALF = 0.075           # m, half the arm's depth before
SOFTEN = 25            # smoothing rounds on the movement, so it runs evenly into the chest and back


def thicken(body, rig):
    me = body.data
    i, j, count = _links(me)
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    names = {g.index: g.name for g in body.vertex_groups}
    to_mesh = body.matrix_world.inverted() @ rig.matrix_world
    along, behind, front, width = np.array(GROW).T
    move = np.zeros_like(co)
    for side in ("Left", "Right"):
        joint = [np.array(to_mesh @ rig.data.bones[f"mixamorig:{side}{b}"].head_local) for b in ("Arm", "ForeArm", "Hand")]
        share = {f"mixamorig:{side}Arm": (0, 1.0), f"mixamorig:{side}Shoulder": (0, 0.35), f"mixamorig:{side}ForeArm": (1, 1.0)}
        member = np.zeros((2, len(co)))
        for n, v in enumerate(me.vertices):
            for g in v.groups:
                part, w = share.get(names[g.group], (0, 0.0))
                member[part, n] += w * g.weight
        for part in (0, 1):
            axis = joint[part + 1] - joint[part]
            length = np.linalg.norm(axis)
            axis = axis / length
            rel = co - joint[part]
            s = rel @ axis
            off = rel - np.outer(s, axis)
            t = part + np.clip(s / length, -1.0 if part == 0 else 0.0, 1.0)
            back = (1.0 + np.clip(off[:, 1] / HALF, -1.0, 1.0)) / 2
            near = np.minimum(member[part], 1.0) * smoothstep((0.17 - np.linalg.norm(off, axis=1)) / 0.05)
            move[:, 1] += near * (back * np.interp(t, along, behind) - (1.0 - back) * np.interp(t, along, front))
            move[:, [0, 2]] += (near * (np.interp(t, along, width) - 1.0))[:, None] * off[:, [0, 2]]
    move = _smooth(move, i, j, count[:, None], SOFTEN)
    assert 0.008 < move[:, 1].max() < 0.02, f"arms moved {move[:, 1].max()}"
    me.vertices.foreach_set("co", (co + move).ravel())
    me.update()
    print(f"ARMS grown up to {move[:, 1].max() * 1000:.1f} mm behind")
