"""Hip thrusts: the shoulder blades on the edge of a bench, the hips rise until the body is level."""
import math

import numpy as np

import equipment
import hands
import kit
from kit import LEFT, SX, Vector, mix, rad
from machines import Smith, leg_by, sagittal
from motions.lifts import cup

CAMERA = Vector((-2.4, -3.1, 0.7))
TOP = 0.40  # the bench's height
EDGE = 0.34  # its near edge, from the middle of the feet's hips


def thrust(ctx, load, one=False):
    """`load`: barbell, smith, dumbbell, band, machine or None. `one`: the left leg stays in the air."""
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    bench = equipment.group("Bench", [equipment.block("Seat", (1.0, 0.32, 0.09), (0, EDGE + 0.16, TOP - 0.045)),
                                      *[equipment.tube("Leg", (x, EDGE + 0.16, TOP - 0.09), (x, EDGE + 0.16, 0.03), 0.028) for x in (-0.36, 0.36)],
                                      *[equipment.tube("Foot", (x, EDGE - 0.02, 0.026), (x, EDGE + 0.34, 0.026), 0.026) for x in (-0.36, 0.36)]])
    bar = equipment.barbell(plate=0.18, half=0.58) if load == "barbell" else equipment.dumbbell() if load == "dumbbell" else None
    rails = Smith(0.0, height=1.5) if load == "smith" else None
    bar = rails.bar if rails else bar
    over = one or load in ("band", "machine")  # the hands lie across the belly, clear of what presses on the hips and of the thigh in the air
    if over:
        hands.blend(P, "loose", "flat", 0.6)
    elif load is None:
        hands.use(P, "loose")
    if load == "dumbbell":  # a palm against each end, the thumb over its edge and the fingers bent round it
        hands.blend(P, "loose", "grip", 0.9)
        thumbs = {n: m for n, m in P.fingers.items() if n.startswith("thumb")}
        hands.blend(P, "loose", "grip", 0.45)
        P.fingers.update(thumbs)
        far, _, thick = equipment.PLATES[1]
        end = far + thick / 2 + 0.014  # the ball of the thumb reaches further out than where a bar lies in the hand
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
            if one and side == "l":
                leg_by(P, side, sagittal(mix(138, 166, s)) + Vector((0.05, 0, 0)), sagittal(mix(58, 84, s)), point=8)
                continue
            P.leg(side, Vector((x * (0.105 if one else 0.17), EDGE - along - 0.50, kit.ANKLE)), Vector((x * (0.05 if one else 0.25), -0.4, 1)))
            P.foot(side, 6 if one else 14)
        rise = float(np.interp(s, grid, rests))
        crease = P.hip_middle() + mix(0.085, 0.045, s) * d + rise * up  # folded, the thighs push it up the belly
        out = {}
        if load == "dumbbell":
            for side in "lr":
                x, ahead = SX[side], Vector((0, -1, mix(0.55, 0.05, s))).normalized()  # clear of the thigh when the hips are down
                top = ahead.cross(LEFT)
                cup(P, side, crease + x * end * LEFT + 0.030 * ahead + 0.012 * top, 0, x * LEFT - 0.21 * top, ahead, Vector((x, 0.6, -0.3)))
            out[bar] = kit.bar_matrix(crease)
        elif load in ("barbell", "smith"):
            if load == "smith":  # the back rolls a little on the edge and the bar goes straight up
                P.shift("pelvis", Vector((0, -crease.y, 0)))
                crease.y = 0.0
                for side in "lr":
                    P.leg(side, Vector((SX[side] * 0.17, EDGE - along - 0.50, kit.ANKLE)), Vector((SX[side] * 0.25, -0.4, 1)))
                    P.foot(side, 14)
            half = 0.33
            for side in "lr":
                x = SX[side]
                P.hold(side, crease + x * half * LEFT, -x * LEFT, Vector((x, 0.6, -0.5)))
            out[bar] = kit.bar_matrix(crease)
        else:
            for side in "lr":
                x = SX[side]
                P.arm(side, kit.on_body(P, "pelvis", (x * 0.190, -0.230, 1.42 if load == "machine" else 1.32) if over else (x * 0.150, -0.155, 1.12)), Vector((x, 0.4, -0.4)))
                P.hand(side, -0.35 * d + Vector((-x * 0.9, 0, 0)) if over else -d + Vector((-x * 0.5, 0, 0)), -up)
        if pad:
            out[pad] = kit.Matrix.Translation(axle) @ kit.Matrix.Rotation(float(np.interp(s, grid, rests)), 4, "X")
        if wrap:
            here, left, right = wrap.lay()
            out |= {**here, strips["l"]: bands.strip(left, ends["l"], d), strips["r"]: bands.strip(right, ends["r"], d)}
        return out

    lay, wrap, pad, still = 0.14, None, None, [bench]
    grid, rests = (0.0, 1.0), (0.14, 0.14)
    steps, found = [k / 6 for k in range(7)], []
    trunk(1.0)
    belly = max(p.z for p in skin.points("pelvis", "thigh", "spine") if abs(p.y - (P.hip_middle().y + 0.045)) < 0.03 and abs(p.x) < 0.2)
    lay = belly - P.hip_middle().z + equipment.BAR_RADIUS + 0.003
    if load == "dumbbell":  # its weights sink until they touch the lap, which folds round them on the way down
        for s in steps:
            d, up = trunk(s)
            pose(P, s)
            lap, rise = [p for p in skin.points("pelvis", "thigh", "spine") if abs(p.x) < 0.14], 0.26
            for _ in range(12):
                bar.matrix_world = kit.bar_matrix(P.hip_middle() + mix(0.085, 0.045, s) * d + rise * up)
                rise -= equipment.weight_gap(lap, bar) - 0.001
            found.append(rise)
        grid, rests = steps, found
    if load in ("barbell", "smith"):  # and the bar lies in it
        for s in steps:
            d, up = trunk(s)
            pose(P, s)
            m = P.hip_middle()
            lap = [Vector((0, (p - m).dot(d), (p - m).dot(up))) for p in skin.points("pelvis", "thigh", "spine") if abs(p.x) < 0.24]
            found.append(equipment.rests_on(lap, mix(0.085, 0.045, s), equipment.BAR_RADIUS) - 0.001)
        grid, rests = steps, found
    if load == "band":  # over the hips, held down by a dumbbell on each side
        import bands
        ends = {}
        pose(P, 0.6)
        middle = P.hip_middle()
        for side in "lr":
            bell = equipment.dumbbell(f"Weight_{side}")
            bell.matrix_world = kit.Matrix.Translation((SX[side] * 0.44, middle.y + 0.02, 0.0625)) @ kit.Matrix.Rotation(rad(90), 4, "Z")
            still.append(bell)
            ends[side] = Vector((SX[side] * 0.44, middle.y + 0.02, 0.078))
        d, up = trunk(0.6)
        pose(P, 0.6)
        wrap = bands.Wrap(P, skin, "pelvis", middle + 0.055 * d, LEFT.cross(up), ["pelvis", "spine"], (36, 144))
        strips = {s: bands.unit_strip() for s in "lr"}
    if load == "smith":  # the rails stand where the bar rests on the hips
        still.append(rails.frame)
    if load == "machine":  # a padded roller over the hips on two long arms
        d, up = trunk(0.6)
        pose(P, 0.6)
        at = P.hip_middle() + 0.055 * d + (lay - equipment.BAR_RADIUS + 0.046) * up
        axle = Vector((0, at.y - 0.92, 0.17))
        x, far = 0.36, (at - axle).length
        for s in steps:  # how high the arms stand for the roller to lie in the lap, which folds round it on the way down
            pose(P, s)
            lap = [(p.y - axle.y, p.z - axle.z) for p in skin.points("pelvis", "thigh", "spine") if abs(p.x) < 0.24]
            lo, hi = 0.0, rad(70)
            for _ in range(24):
                a = (lo + hi) / 2
                lo, hi = (lo, a) if min(math.hypot(y - far * math.cos(a), z - far * math.sin(a)) for y, z in lap) > 0.043 else (a, hi)
            found.append(hi)
        grid, rests = steps, found
        pad = equipment.group("Lever", [equipment.tube("Roller", (-0.23, far, 0), (0.23, far, 0), 0.05, "pad"), equipment.tube("Axle", (-x - 0.02, far, 0), (x + 0.02, far, 0), 0.015, "iron"),
                                        *[equipment.tube("Arm", (s * x, 0, 0), (s * x, far, 0), 0.02) for s in (-1, 1)]])
        still.append(equipment.group("Machine", [
            *[equipment.tube("Post", (s * x, axle.y, 0.03), (s * x, axle.y, axle.z + 0.02), 0.03) for s in (-1, 1)], equipment.tube("Axle", (-x - 0.04, axle.y, axle.z), (x + 0.04, axle.y, axle.z), 0.022, "iron"),
            *[equipment.tube("Beam", (s * 0.43, axle.y - 0.06, 0.026), (s * 0.43, EDGE + 0.16, 0.026), 0.026) for s in (-1, 1)],
            equipment.tube("Cross", (-0.43, axle.y - 0.03, 0.026), (0.43, axle.y - 0.03, 0.026), 0.024),
            equipment.block("FootPlate", (0.62, 0.34, 0.02), (0, EDGE - along - 0.55, 0.0), "steel", 0.004)]))
    held = kit.bar_held(bar, 0.33) if load in ("barbell", "smith") else ()
    return kit.make(ctx, pose, kit.reps(1.05, 0.4), ["glutes@r" if one else "glutes"], ["hams@r" if one else "hams"], P=P, held=held, static=still, camera=CAMERA,
                    soft={"Seat": 0.05, "Wrap": 0.01, "Band": 0.01, "Roller": 0.012, "FootPlate": 0.012}, planted=kit.FEET if not one else ("foot_r", "ball_r"), allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso"), ("arm", "torso")], slack=0.006)


def build(entry, ctx):
    key = entry["key"]
    if key == "hipthrust.base.barbell":
        return thrust(ctx, "barbell")
    if key == "hipthrust.base.none":
        from motions.bridge import raised
        return raised(ctx)
    load = {"hipthrust.base.band": "band", "hipthrust.base.dumbbell": "dumbbell", "hipthrust.base.none-machine": "machine", "hipthrust.smith.barbell": "smith"}.get(key)
    if load or key == "hipthrust.oneleg.none":
        return thrust(ctx, load, one=load is None)
    raise NotImplementedError(f"{key}: not made yet")
