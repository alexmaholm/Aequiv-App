"""The pec deck: seated, each arm on its own lever that turns about an upright axle over the shoulder."""
import math

import equipment
import kit
from cables import Seated
from kit import SX, UP, Matrix, Vector, mix, rad
from machines import SOFT, Chair


def levers(axle, reach, low, high, drop):
    """For each side an arm out from the top of the axle, a hanger down and an upright handle `reach` from the axle."""
    tube, out = equipment.tube, {}
    for side in "lr":
        top = Vector((SX[side] * axle.x, axle.y, high))
        end = reach + 0.075
        shaft = tube("Shaft", top + Vector((reach, 0, low - high - 0.075)), top + Vector((reach, 0, low - high + 0.075)), equipment.BAR_RADIUS, "iron")
        meshes = [shaft, tube("Axle", top + Vector((0, 0, -0.03)), top + Vector((0, 0, 0.09)), 0.035, "iron"),
                  tube("Arm", top, top + Vector((end, 0, 0)), 0.02), equipment.ball("Joint", 0.02, top + Vector((end, 0, 0)), "steel"),
                  tube("Arm", top + Vector((end, 0, 0)), top + Vector((end, 0, low - high - 0.085)), 0.0145),
                  *[tube("Arm", top + Vector((reach, 0, low - high + z)), top + Vector((end, 0, low - high + z)), 0.0125) for z in (-0.085, 0.085)],
                  *[equipment.ball("Joint", 0.0148, top + Vector((end, 0, low - high + z)), "steel") for z in (-0.085,)]]
        out[side] = (equipment.group(f"Lever_{side}", meshes, at=top), shaft, top)
    return out


def swing(ctx, rear=False):
    """`rear`: the chest against the pad and the arms open instead of closing."""
    if rear:
        sit = Seated(ctx, top=0.50, feet=-0.16, width=0.27, toes=26)
        P = sit.P
        still = lambda: sit.pose(5, gaze=2)
        still()
        a = P.head("upperarm_l").copy()
        front = sit.chest(a.z - 0.20) + 0.012
        tube = equipment.tube
        meshes = [equipment.block("Seat", (0.32, 0.34, 0.09), (0, 0.03, 0.455)), tube("Post", (0, 0.05, 0.41), (0, 0.05, 0.03), 0.032),
                  equipment.block("ChestPad", (0.24, 0.08, 0.36), (0, front - 0.04, a.z - 0.24), turn=5), tube("Post", (0, front - 0.17, 0.03), (0, front - 0.17, a.z + 0.60), 0.034),
                  tube("Strut", (0, front - 0.17, a.z - 0.22), (0, front - 0.06, a.z - 0.22), 0.024), tube("Beam", (0, front - 0.17, 0.026), (0, 0.32, 0.026), 0.026),
                  *[tube("Foot", (-0.30, y, 0.026), (0.30, y, 0.026), 0.026) for y in (front - 0.17, 0.32)]]
        post = front - 0.17
    else:
        chair = Chair(ctx, lean=4)
        P, a, meshes = chair.P, chair.shoulder, chair.meshes
        still = chair.pose
        post = chair.post
    high, reach, low = a.z + 0.62, 0.535, a.z - 0.045
    axle = Vector((a.x, a.y, high))
    arms = levers(axle, reach, low, high, 0)
    tube = equipment.tube
    meshes += [tube("Beam", (-axle.x - 0.03, a.y, high + 0.11), (axle.x + 0.03, a.y, high + 0.11), 0.03),
               tube("Beam", (0, a.y, high + 0.11), (0, post, high + 0.11), 0.03), tube("Post", (0, post, 0.4), (0, post, high + 0.125), 0.034)]
    frame = equipment.group("Machine", meshes)
    first, last = (84, 2) if rear else (-2, 86)
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, s):
        still()
        turn, out = rad(mix(first, last, s)), {}
        for side in "lr":
            x = SX[side]
            root, _, top = arms[side]
            m = Matrix.Translation(top) @ Matrix.Rotation(-turn if x > 0 else math.pi + turn, 4, "Z")
            at = m @ Vector((reach, 0, low - high))
            open_ = 1 - s if not rear else s
            P.hold(side, at, UP, Vector((x * 0.55, mix(0.2, 0.9, open_), mix(-0.8, -0.35, open_))), blade=(0, mix(12, -10, open_)))
            out[root], out[grips[side]] = m, kit.bar_matrix(at, UP)
        return out

    held = [kit.Held(s, arms[s][1], grips[s]) for s in "lr"]
    work, helping = (["delt_rear", "upper_back"], ["traps", "delt_side"]) if rear else (["chest"], ["delt_front"])
    return kit.make(ctx, pose, kit.reps(1.15, 0.35), work, helping, P=P, held=held, static=[frame], soft=SOFT, camera=Vector((-2.8, -3.0, 0.9)),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] in ("pecdeck.base.none", "revpecdeck.base.none"):
        return swing(ctx, rear=entry["key"].startswith("rev"))
    raise NotImplementedError(f"{entry['key']}: not made yet")
