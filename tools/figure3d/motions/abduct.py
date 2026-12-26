"""The seated machines that open or close the legs: each leg turns about an upright axle under the hip."""
import equipment
import kit
from kit import SX, Matrix, Vector, mix, rad
from machines import SOFT, Chair, grips

TOP = 0.50


def build(entry, ctx):
    opens = entry["key"] == "abduct.base.none"
    if not opens and entry["key"] != "abduct.adduct.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    chair = Chair(ctx, top=TOP, lean=14, edge=-0.30)
    P, tube, block = chair.P, equipment.tube, equipment.block
    hips = {s: P.head(f"thigh_{s}").copy() for s in "lr"}

    def legs(deg):
        for side in "lr":
            x = SX[side]
            q = Matrix.Rotation(rad(x * deg), 3, "Z")
            knee = Vector((x * 0.015, -1, -0.02)).normalized() * P.length[f"thigh_{side}"]
            P.leg(side, hips[side] + q @ (knee + P.length[f"calf_{side}"] * Vector((0, -0.16, -0.987))), q @ Vector((0, -1, 0.7)))
            P.foot(side, deg + 4, -4)

    chair.pose(legs=False)
    legs(0)
    near = hips["l"].y - 0.47
    skin = [p for p in chair.skin.points("thigh_l", "calf_l") if abs(p.y - near) < 0.07 and abs(p.z - hips["l"].z) < 0.05]
    side_of = max(p.x for p in skin) + 0.026 if opens else min(p.x for p in skin) - 0.026
    link = side_of + (0.055 if opens else 0.0)
    foot, low = P.head("foot_l"), TOP - 0.20
    arms = {}
    for side in "lr":
        m = lambda x, y, z: (SX[side] * x, y, z)
        axle = m(hips["l"].x, hips["l"].y, 0)
        arms[side] = (equipment.group(f"Lever_{side}", [
            block("Pad", (0.055, 0.19, 0.17), m(side_of, near, hips["l"].z)), tube("Hub", m(hips["l"].x, axle[1], low - 0.03), m(hips["l"].x, axle[1], low + 0.03), 0.04, "iron"),
            tube("Arm", m(hips["l"].x, axle[1], low), m(link, near, low), 0.02), equipment.ball("Joint", 0.0205, m(link, near, low), "steel"),
            tube("Arm", m(link, near, low), m(link, near, hips["l"].z + 0.05), 0.018), tube("Arm", m(link, near, low), m(foot.x, foot.y + 0.105, foot.z - kit.ANKLE - 0.022), 0.016),
            block("FootRest", (0.12, 0.31, 0.02), m(foot.x + 0.008, foot.y - 0.035, foot.z - kit.ANKLE - 0.012), "steel", 0.006, turn=4)], at=axle), Vector(axle))
    meshes, held, hold = grips(P, (0.235, -0.02, TOP - 0.01), (0, -1, 0), (0.5, 1, 0))
    frame = equipment.group("Machine", [*chair.meshes, *meshes, tube("Beam", (-0.12, hips["l"].y, low - 0.05), (0.12, hips["l"].y, low - 0.05), 0.024),
                                        tube("Leg", (0, hips["l"].y, low - 0.05), (0, hips["l"].y, 0.03), 0.026)])
    first, last = (4, 37) if opens else (37, 5)

    def pose(P, s):
        chair.pose(legs=False)
        legs(mix(first, last, s))
        hold()
        return {g: Matrix.Translation(at) @ Matrix.Rotation(rad(SX[side] * mix(first, last, s)), 4, "Z") for side, (g, at) in arms.items()}

    return kit.make(ctx, pose, kit.reps(1.1, 0.35), ["glute_side"] if opens else ["adductors"], ["glutes"] if opens else [], P=P, held=held, static=[frame],
                    planted=(), camera=Vector((-2.5, -3.3, 0.9)), soft={**SOFT, "Pad": 0.012, "FootRest": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso")])
