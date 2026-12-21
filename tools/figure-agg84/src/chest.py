"""Chest shaped to the reference photos, measured in their pixels (896x1200).

Because the lower pec edge, nipples and side profile sit on the same pixels as in the photos,
the projected photo shading lands on the matching geometry instead of leaving smudges.
"""
import math

import numpy as np

from faceless import CENTRE_X, unproject

# (columns off the midline, row) of the lower pec border in ref-front.jpg, sternum to armpit.
EDGE = ((2, 346), (10, 361), (24, 369), (45, 373), (64, 373), (80, 369), (92, 360), (102, 345))
# (row, column) of the front outline in ref-side.jpg.
PROFILE = ((265, 429), (290, 411), (310, 400), (330, 391), (350, 386.5), (360, 385.5), (372, 388.5), (385, 388),
           (398, 385.5))
NIPPLE = (70, 357)          # (columns off the midline, row)
PEC_OUT = 3.8               # px the pec stands above the smoothed ribcage
CREASE = 0.7                # px, shallow furrow just under the border
TOP, BOTTOM = 262, 398      # rows the chest is reshaped in
PROFILE_PULL = 0.35         # a full correction turned the chest pointed from the side


def smoothstep(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def pec_relief(across, row):
    """Forward push in px: a plate with a crisp lower border that fades upward, at the sides and sternum."""
    dx = np.abs(across)
    above = np.interp(dx, *zip(*EDGE)) - row
    plate = PEC_OUT * smoothstep((above + 9.0) / 30.0) * smoothstep((row - 265) / 60.0)
    crease = -CREASE * np.exp(-((above + 4.0) / 5.0) ** 2)
    sides = smoothstep(dx / 16.0) * smoothstep((110 - dx) / 22.0)
    nipple = 0.25 * np.exp(-((dx - NIPPLE[0]) ** 2 + (row - NIPPLE[1]) ** 2) / 4.5 ** 2)
    return (plate + crease) * sides + nipple


def shape(body, rig, cam, cam_z, p, place_camera, pose_for_view):
    """Smooth the front of the chest, lay the plate on it, then pull its outline onto the side photo."""
    import bpy
    scene = bpy.context.scene

    def posed(view):
        pose_for_view(p, view)
        place_camera(cam, cam_z, view, p)
        bpy.context.view_layer.update()
        bone = rig.pose.bones["mixamorig:Spine2"]
        return (rig.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ rig.matrix_world.inverted()).inverted()

    back = posed("side")
    side = [(back @ unproject(cam, scene, column, row, 0, 0.0)) for row, column in PROFILE]
    back = posed("front")
    a = back @ unproject(cam, scene, CENTRE_X, TOP, 1, 0.0)
    b = back @ unproject(cam, scene, CENTRE_X, BOTTOM, 1, 0.0)
    metres = (a.z - b.z) / (BOTTOM - TOP)                  # one image pixel

    me = body.data
    n = len(me.vertices)
    co, nor = np.empty(n * 3), np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nor)
    co, nor = co.reshape(-1, 3), nor.reshape(-1, 3)
    ids = {g.index for g in body.vertex_groups if "Arm" in g.name or "Hand" in g.name}
    arm = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in ids)) for v in me.vertices])

    across = co[:, 0] / metres
    row = TOP + (a.z - co[:, 2]) / metres
    front = smoothstep((-nor[:, 1] - 0.05) / 0.35) * (1.0 - smoothstep(arm / 0.6))
    area = front * smoothstep((row - TOP) / 16.0) * smoothstep((BOTTOM - row) / 16.0) * smoothstep((112 - np.abs(across)) / 18.0)

    edges = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", edges)
    i, j = edges.reshape(-1, 2).T
    count = np.maximum(np.bincount(np.r_[i, j], minlength=n), 1)[:, None]
    for _ in range(150):                                   # erase old grooves, lumps and nipples
        total = np.zeros_like(co)
        np.add.at(total, i, co[j])
        np.add.at(total, j, co[i])
        co += (0.8 * area)[:, None] * (total / count - co)

    co[:, 1] -= pec_relief(across, row) * area * metres

    rows = np.array([r for r, _ in PROFILE], float)
    wanted = np.array([v.y for v in side])
    have = np.array([co[(front > 0.5) & (np.abs(across) < 85) & (np.abs(row - r) < 3), 1].min() for r in rows])
    delta = wanted - have
    # The side renders are not centred like the photo, so only the bulge counts: remove offset and lean.
    delta -= delta[0] + (delta[-1] - delta[0]) * (rows - rows[0]) / (rows[-1] - rows[0])   # negative: forward
    row_now = TOP + (a.z - co[:, 2]) / metres
    window = front * smoothstep((110 - np.abs(across)) / 45.0) * smoothstep((row_now - TOP) / 20.0) * smoothstep((412 - row_now) / 20.0)
    co[:, 1] += np.interp(row_now, rows, PROFILE_PULL * np.clip(delta, -0.025, 0.025)) * window

    me.vertices.foreach_set("co", co.ravel())
    me.update()
    print("CHEST profile correction mm", np.round(delta * 1000, 1).tolist())


if __name__ == "__main__":
    rows = np.array([330.0, 390.0, 357.0])
    out = pec_relief(np.array([60.0, 60.0, 0.0]), rows)
    assert out[0] > 2.5 and out[1] <= 0.0 and abs(out[2]) < 0.1     # plate above the edge, none below or at midline
    print("chest self-check ok")
