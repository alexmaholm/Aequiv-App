"""Hanging from a bar: still, or lifting knees or straight legs."""
import kit
from kit import SX, Vector, mix
from motions.vpull import Hanging, clip


def leg_angles(h, hip, knee, out=4.0, toes=35.0):
    """Both legs by their angles: thighs `hip` degrees forward from hanging, knees bent `knee`."""
    P = h.P
    left, up, fwd = P.body_axes()
    for side in "lr":
        x = SX[side]
        a = P.head(f"thigh_{side}")
        d = lambda deg: (kit.math.cos(kit.rad(deg)) * Vector((0, 0, -1)) + kit.math.sin(kit.rad(deg)) * Vector((0, -1, 0))
                         + Vector((x * kit.math.sin(kit.rad(out)), 0, 0))).normalized()
        joint = a + P.length[f"thigh_{side}"] * d(hip)
        ankle = joint + P.length[f"calf_{side}"] * d(hip - knee)
        off = (joint - a) - (joint - a).project(ankle - a)
        P.leg(side, ankle, off if off.length > 0.005 else (fwd * kit.math.cos(kit.rad(hip)) + Vector((0, 0, kit.math.sin(kit.rad(hip))))))
        P.foot(side, 4, toes - (hip - knee))


def build(entry, ctx):
    key = entry["key"]
    h = Hanging(ctx, half=0.25)
    grip = dict(blade=(24, 0), pole=(0.7, -0.2, -0.7))
    if key == "hang.deadhang.none":
        def pose(P, s):
            h.pose(mix(0.588, 0.584, s), pitch=mix(0, 1, s), gaze=4, **grip)
            h.legs(bend=12, back=0)
            return {}
        return clip(ctx, h, pose, kit.hold(3.0), ["forearms"], ["back"])
    if key == "hang.base.none":
        def pose(P, s):
            h.pose(0.586, back=mix(0, 0.05, s), pitch=mix(0, -14, s), spine=mix(0, 26, s), gaze=mix(2, 18, s), **grip)
            leg_angles(h, mix(2, 104, s), mix(10, 108, s), toes=mix(38, 20, s))
            return {}
        return clip(ctx, h, pose, kit.reps(1.05, 0.25), ["abs"], ["obliques", "quads"])
    if key == "hang.hanglegs.none":
        def pose(P, s):
            h.pose(0.586, back=mix(0, 0.08, s), pitch=mix(0, -16, s), spine=mix(0, 16, s), gaze=mix(2, 12, s), **grip)
            leg_angles(h, mix(2, 86, s), mix(8, 5, s), toes=40)
            return {}
        return clip(ctx, h, pose, kit.reps(1.25, 0.2), ["abs"], ["obliques", "quads"])
    raise NotImplementedError(f"{key}: not made yet")
