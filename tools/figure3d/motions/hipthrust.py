"""Hip thrusts: the shoulder blades on the edge of a bench, the hips rise until the body is level."""
import math

import equipment
import hands
import kit
from kit import LEFT, SX, Vector, mix, rad

CAMERA = Vector((-2.4, -3.1, 0.7))
TOP = 0.40  # the bench's height
EDGE = 0.34  # its near edge, from the middle of the feet's hips


def thrust(ctx, load):
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    bench = equipment.group("Bench", [equipment.block("Seat", (1.0, 0.32, 0.09), (0, EDGE + 0.16, TOP - 0.045)),
                                      *[equipment.tube("Leg", (x, EDGE + 0.16, TOP - 0.09), (x, EDGE + 0.16, 0.03), 0.028) for x in (-0.36, 0.36)],
                                      *[equipment.tube("Foot", (x, EDGE - 0.02, 0.026), (x, EDGE + 0.34, 0.026), 0.026) for x in (-0.36, 0.36)]])
    bar = equipment.barbell(plate=0.18, half=0.58) if load == "barbell" else equipment.dumbbell() if load == "dumbbell" else None
    if not load:
        hands.use(P, "loose")
    along = 0.33  # from the hip joints up the back to where the edge presses
    deep = [0.12]

    def trunk(s):
        """The back pivots on the bench's edge: level at the top, the hips hanging in front of it at the bottom."""
        tilt = mix(38, 1.5, s)  # degrees the shoulders are higher than the hips
        P.reset()
        d = Vector((0, math.cos(rad(tilt)), math.sin(rad(tilt))))
        up = Vector((0, -d.z, d.y))
        rest = Vector((0, EDGE + 0.05 * s, TOP)) + deep[0] * up
        P.hips(rest - along * d, pitch=-90 + tilt)
        P.spine(0, neck=mix(14, 30, s))
        return d, up

    for _ in range(5):  # lie on the edge, not in it
        trunk(1.0)
        deep[0] += TOP - 0.012 - min(p.z for p in skin.points("spine", "clavicle") if EDGE - 0.01 < p.y < EDGE + 0.25)
    trunk(0.0)

    def pose(P, s):
        d, up = trunk(s)
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * 0.17, EDGE - along - 0.50, kit.ANKLE)), Vector((x * 0.25, -0.4, 1)))
            P.foot(side, 14)
        crease = P.hip_middle() + mix(0.085, 0.045, s) * d + (lay + 0.012 * (1 - s)) * up  # folded, the thighs push it up the belly
        out = {}
        if load == "barbell":
            for side in "lr":
                x = SX[side]
                P.hold(side, crease + x * 0.33 * LEFT, -x * LEFT, Vector((x, 0.6, -0.5)))
            out[bar] = kit.bar_matrix(crease)
        elif load == "dumbbell":
            out[bar] = kit.bar_matrix(crease)
        else:
            for side in "lr":
                x = SX[side]
                at = kit.on_body(P, "pelvis", (x * 0.150, -0.155, 1.12))
                P.arm(side, at, Vector((x, 0.4, -0.4)))
                P.hand(side, -d + Vector((-x * 0.5, 0, 0)), -up)
        return out

    lay = 0.14
    trunk(1.0)
    belly = max(p.z for p in skin.points("pelvis", "thigh", "spine") if abs(p.y - (P.hip_middle().y + 0.045)) < 0.03 and abs(p.x) < 0.2)
    lay = belly - P.hip_middle().z + equipment.BAR_RADIUS + 0.003
    held = kit.bar_held(bar, 0.33) if load == "barbell" else ()
    return kit.make(ctx, pose, kit.reps(1.05, 0.4), ["glutes"], ["hams"], P=P, held=held, static=[bench], camera=CAMERA,
                    soft={"Seat": 0.05}, allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso"), ("arm", "torso")], slack=0.006)


def build(entry, ctx):
    key = entry["key"]
    if key == "hipthrust.base.barbell":
        return thrust(ctx, "barbell")
    raise NotImplementedError(f"{key}: not made yet")
