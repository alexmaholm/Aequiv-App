"""Reverse hyper: chest down on a high bench, the legs swing up behind until they are level."""
import equipment
import kit
from floorwork import Prone
from kit import SX, Vector, mix
from machines import SIDE, grips, leg_by, sagittal


def build(entry, ctx):
    if entry["key"] != "revhyper.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lie = Prone(ctx, angle=0, height=1.08, up_pad=0.325)
    P = lie.P
    lie.trunk(gaze=62)
    a = P.head("upperarm_l")
    meshes, held, hold = grips(P, (0.215, a.y - 0.125, a.z - 0.455), (-1, 0, 0), (0.75, 0.6, 0.1))
    bar = (a.y - 0.125, a.z - 0.455)
    rail = equipment.group("Rail", [equipment.tube("HandleBar", (-0.29, *bar), (0.29, *bar), 0.0145, "iron"), equipment.tube("Stem", (0, *bar), (0, bar[0] + 0.20, bar[1]), 0.018), *meshes])

    def pose(P, s):
        lie.trunk(gaze=62)
        h, bend = mix(69, -4, s), mix(12, 4, s)
        for side in "lr":
            x = Vector((SX[side] * 0.03, 0, 0))
            leg_by(P, side, sagittal(h - 90) + x, sagittal(h - 90 - bend) + x, point=mix(16, 34, s))
        hold(blade=(0, 6))
        return {}

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["glutes"], ["hams", "lower_back"], P=P, held=held, static=[lie.gear, rail], planted=(), camera=SIDE,
                    soft={"Seat": 0.045, "Back": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])
