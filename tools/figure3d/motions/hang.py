"""Hanging from a bar: still, or lifting knees or straight legs."""
import equipment
import keys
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


def turned_legs(h, hip, knee, turn, toes=30.0):
    """Both legs together, turned `turn` degrees to its left: thighs `hip` degrees up from hanging, knees bent `knee`."""
    P = h.P
    r = kit.Matrix.Rotation(kit.rad(turn), 3, "Z")
    for side in "lr":
        x = SX[side]
        d = lambda deg: r @ Vector((x * 0.060, -kit.math.sin(kit.rad(deg)), -kit.math.cos(kit.rad(deg)))).normalized()
        a = P.head(f"thigh_{side}")
        ankle = a + P.length[f"thigh_{side}"] * d(hip) + P.length[f"calf_{side}"] * d(hip - knee)
        P.leg(side, ankle, r @ Vector((0, -kit.math.cos(kit.rad(hip)), kit.math.sin(kit.rad(hip)))))
        P.foot(side, 3 + x * turn, toes - (hip - knee))


def captain(ctx):
    """In the frame: the forearms on pads, the back against one, the knees come up."""
    from machines import grips, leg_by, sagittal
    P, tube, block = kit.Poser(ctx.rig), equipment.tube, equipment.block
    skin = kit.Skin(ctx, P)
    hip = 1.265

    def trunk(s):
        P.reset()
        P.hips((0, 0, hip + 0.012 * s), pitch=mix(0, -9, s))
        P.spine(mix(1, 19, s))
        P.gaze(mix(2, 14, s))
        for side in "lr":
            x = Vector((SX[side] * 0.03, 0, 0))
            leg_by(P, side, sagittal(mix(-3, 101, s)) + x, sagittal(mix(-9, 4, s)) + x, point=mix(26, 12, s))

    trunk(0)
    a = P.head("upperarm_l").copy()
    wide, low = a.x + 0.045, a.z - 0.262
    meshes, held, hold = grips(P, (wide, a.y - 0.335, low + 0.012), (0, 0, 1), (0.35, 0.5, -1))
    hold()
    under = low - min(p.z for p in skin.points("lowerarm_l") if a.y - 0.22 < p.y < a.y - 0.02)
    behind = max(p.y for p in skin.points("spine", "clavicle", "pelvis") if abs(p.x) < 0.14)
    top, post = low - under + 0.004, behind + 0.17
    frame = equipment.group("Frame", [block("BackPad", (0.28, 0.07, 0.66), (0, behind + 0.029, a.z - 0.20)), *meshes, *[m for x in (wide, -wide) for m in (
        block("ArmPad", (0.105, 0.335, 0.055), (x, a.y - 0.095, top - 0.0275)), tube("Rail", (x, a.y - 0.345, top - 0.077), (x, post, top - 0.077), 0.022), tube("Horn", (x, a.y - 0.335, top - 0.077), (x, a.y - 0.335, low - 0.055), 0.013),
        tube("Post", (x, post, 0.03), (x, post, top - 0.077), 0.030), tube("Foot", (x, post + 0.22, 0.028), (x, post - 0.62, 0.028), 0.028))],
        tube("Cross", (-wide, post, top - 0.077), (wide, post, top - 0.077), 0.026), tube("Cross", (-wide, post + 0.10, 0.028), (wide, post + 0.10, 0.028), 0.026), tube("Column", (0, post, top - 0.077), (0, post, a.z + 0.05), 0.026), tube("Stay", (0, post, a.z - 0.10), (0, behind + 0.05, a.z - 0.10), 0.020)])

    def pose(P, s):
        trunk(s)
        hold(blade=(6, 2))
        return {}

    return kit.make(ctx, pose, kit.reps(1.1, 0.25), ["abs"], ["obliques", "quads"], P=P, held=held, static=[frame], planted=(), camera=Vector((-3.0, -2.9, 0.5)), soft={"ArmPad": 0.02, "BackPad": 0.03},
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg"), ("leg", "arm")])


def build(entry, ctx):
    if entry["key"] == "hang.captain.none":
        return captain(ctx)
    key = entry["key"]
    h = Hanging(ctx, half=0.25)
    grip = dict(blade=(24, 0), pole=(0.7, -0.2, -0.7))
    if key == "hang.deadhang.none":
        def pose(P, s):
            h.pose(mix(0.588, 0.584, s), pitch=mix(0, 1, s), gaze=4, **grip)
            h.legs(bend=12, back=0)
            return {}
        return clip(ctx, h, pose, kit.hold(3.0), ["back", "forearms"], [])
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
    if key == "hang.kneetwist.none":
        way = keys.tracks({"up": {0.04: 0, 0.21: 1, 0.27: 1, 0.46: 0, 0.54: 0, 0.71: 1, 0.77: 1, 0.96: 0}, "turn": {0.0: 0, 0.23: 1, 0.27: 1, 0.5: 0, 0.73: -1, 0.77: -1}})
        def pose(P, t):
            v = way(t)
            s, turn = v["up"], 30 * v["turn"]
            h.pose(0.586, back=mix(0, 0.05, s), pitch=mix(0, -14, s), spine=mix(0, 24, s), gaze=mix(2, 16, s), turn=turn, **grip)
            turned_legs(h, mix(2, 106, s), mix(10, 112, s), 1.35 * turn, toes=mix(38, 20, s))
            return {}
        return clip(ctx, h, pose, keys.pulse(3.2, lambda t: 0.25 + 0.75 * way(t)["up"]), ["abs", "obliques"], ["quads"])
    if key == "hang.hangwiper.none":
        way = keys.track({0.0: -1, 0.05: -1, 0.45: 1, 0.55: 1, 0.95: -1})
        def pose(P, t):
            turn = 29 * way(t)
            h.pose(0.586, back=0.10, pitch=-22, spine=16, gaze=12, turn=turn, **grip)
            turned_legs(h, 93, 5, 1.75 * turn, toes=40)
            return {}
        return clip(ctx, h, pose, keys.rounds(3.4), ["obliques", "abs"], ["quads"])
    raise NotImplementedError(f"{key}: not made yet")
