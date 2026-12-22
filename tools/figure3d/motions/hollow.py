"""Hollow hold: a shallow dish, arms and legs long and just off the floor."""
import numpy as np

import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, mix


def rolling(P, skin, body, most, steps=9):
    """How a stiff body rolls on the floor: (degrees, y, z) to turn and move it, the point that touches standing still."""
    out = {0: (0.0, 0.0)}
    for way in (1, -1):
        y = z = 0.0
        for i in range(1, steps + 1):
            deg, last = way * most * i / steps, way * most * (i - 1) / steps
            tip(P, body, last, y, z)
            pts = skin.points("pelvis", "spine", "clavicle", "thigh")
            on = min(pts, key=lambda p: p.z)
            q = kit.Quaternion((1, 0, 0), kit.rad(deg - last))
            moved = q @ on - on  # what the turn about the origin does to that point
            offset = q @ Vector((0, y, z)) - moved
            y, z = offset.y, offset.z
            tip(P, body, deg, y, z)
            z -= skin.low("pelvis", "spine", "clavicle", "thigh") + 0.001
            out[deg] = (y, z)
    return sorted((k, *v) for k, v in out.items())


def tip(P, body, deg, y, z):
    body()
    P.turn("pelvis", kit.Quaternion((1, 0, 0), kit.rad(deg)), Vector((0, 0, 0)))
    P.shift("pelvis", Vector((0, y, z)))


def rock(ctx):
    """The hollow hold, rolling from the seat to the shoulders and back."""
    lying = Supine(ctx)
    P = lying.P

    def body():
        lying.trunk(curl=36, neck=5)
        for side in "lr":
            lying.leg_to(side, 3, 24, out=3.5, toes=42)
            x, a = SX[side], kit.rad(58)
            P.stretch(side, Vector((x * 0.12, kit.math.sin(a), kit.math.cos(a))).normalized(), Vector((x, -0.4, 0)))
            P.hand(side, (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized(), Vector((-x, 0, 0)))

    deg, ys, zs = zip(*rolling(P, lying.skin, body, 15))

    def pose(P, t):
        a = 15 * kit.math.sin(2 * kit.math.pi * t)
        tip(P, body, a, float(np.interp(a, deg, ys)), float(np.interp(a, deg, zs)))
        return {}

    return kit.make(ctx, pose, kit.cycle(1.5), ["abs"], ["obliques", "quads"], P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso")])


def build(entry, ctx):
    if entry["key"] == "hollow.rock.none":
        return rock(ctx)
    if entry["key"] != "hollow.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    lying = Supine(ctx)

    def pose(P, s):
        lying.trunk(curl=mix(27, 30, s), neck=7)
        for side in "lr":
            lying.leg_to(side, 3, mix(18, 20, s), out=3.5, toes=42)
            x = SX[side]
            a = kit.rad(mix(66, 64, s))
            d = Vector((x * 0.12, kit.math.sin(a), kit.math.cos(a))).normalized()
            P.stretch(side, d, Vector((x, -0.4, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, 0, 0)))
        return {}

    return kit.make(ctx, pose, kit.hold(3.0), ["abs"], ["obliques", "quads"], P=lying.P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso")])
