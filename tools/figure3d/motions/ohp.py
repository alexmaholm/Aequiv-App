"""Overhead presses: from the shoulders to straight arms over the head."""
import equipment
import kit
from kit import FORWARD, LEFT, SX, Vector, ease, mix, mixv


def barbell(ctx):
    bar = equipment.barbell()
    half = 0.29

    def pose(P, s):
        kit.stand(P)
        z = mix(1.475, 2.085, s)
        past = ease((z - 1.80) / 0.24)  # clear of the face first, then back over the shoulders
        at = Vector((0, mix(-0.205, -0.03, past), z))
        P.gaze(mix(-7, 0, past))
        return {bar: kit.on_bar(P, at, half, mixv((0.42, -0.30, -1), (0.5, -1, -0.1), s), tilt=mix(18, 6, s))}

    return kit.make(ctx, pose, kit.reps(), ["shoulders"], ["triceps"], held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso")])


def dumbbells(ctx, arnold=False):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out = {}
        for side in "lr":
            x = SX[side]
            thumb = -x * LEFT
            start, pole = Vector((x * 0.365, -0.10, 1.635)), Vector((x * 0.7, -0.45, -1))
            if arnold:  # palms start facing the body, elbows in front, and open out on the way up
                turn = ease(s / 0.6)
                thumb = Vector((x * kit.math.cos(kit.math.pi * turn), -kit.math.sin(kit.math.pi * turn), 0))
                start = mixv((x * 0.235, -0.27, 1.53), (x * 0.365, -0.10, 1.635), turn)
                pole = mixv((x * 0.15, -0.5, -1), pole, turn)
            at = mixv(start, (x * 0.205, -0.02, 2.085), s)
            at.x += x * 0.05 * kit.math.sin(kit.math.pi * s)
            P.hold(side, at, thumb, mixv(pole, (x * 0.5, -1, -0.1), s), tilt=mix(12, 4, s))
            out[gear[side]] = kit.bar_matrix(at, thumb)
        return out

    return kit.make(ctx, pose, kit.reps(), ["shoulders"], ["triceps"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "ohp.base.barbell":
        return barbell(ctx)
    if entry["key"] == "ohp.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "ohp.arnold.dumbbell":
        return dumbbells(ctx, arnold=True)
    raise NotImplementedError(f"{entry['key']}: not made yet")
