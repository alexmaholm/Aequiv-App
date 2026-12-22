"""Overhead presses: from the shoulders to straight arms over the head."""
import equipment
import kit
from kit import FORWARD, LEFT, SX, Vector, ease, mix, mixv


def barbell(ctx):
    bar = equipment.barbell()
    half = 0.29

    P = kit.Poser(ctx.rig)

    def pose(P, s, blade):
        kit.stand(P)
        z = mix(1.475, 2.195, s)
        past = ease((z - 1.76) / 0.34)  # clear of the face first, then back over the shoulders
        at = Vector((0, mix(-0.205, -0.03, past), z))
        P.gaze(mix(-7, 0, past))
        return {bar: kit.on_bar(P, at, half, mixv((0.42, -0.30, -1), (0.5, -1, -0.1), s), tilt=mix(18, 6, s), blade=blade)}

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(), ["shoulders"], ["triceps"], P=P, held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso")])


def dumbbells(ctx, arnold=False, seated=False):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    P, how = kit.Poser(ctx.rig), {}
    up = Vector()
    if seated:  # upright against the back of a bench: the same press from a lower shoulder
        from cables import SEAT, Seated
        kit.stand(P)
        up = -P.head("upperarm_l")
        sit = Seated(ctx, top=0.46, feet=-0.43)
        P = sit.P
        sit.pose(-7)
        up += P.head("upperarm_l")
        up.x = 0
        behind = max(p.y - 0.123 * (p.z - 0.46) for p in sit.skin.points("spine", "clavicle") if p.z < 1.0)
        bench = equipment.bench(angle=83, height=0.46, seat=0.40, back=0.70, hinge=behind - 0.006, width=0.30)
        how = dict(static=[bench], soft={**SEAT, "BackPad": 0.03}, camera=Vector((-2.3, -3.4, 0.75)))

    def pose(P, s, blade):
        sit.pose(-7) if seated else kit.stand(P)
        out = {}
        for side in "lr":
            x = SX[side]
            thumb = -x * LEFT
            start, pole = Vector((x * 0.365, -0.10, 1.635)), Vector((x * 0.7, -0.45, -1))
            if arnold:  # palms start facing the body, elbows in front; the thumbs pass the face as the arms open out
                turn = ease(s / 0.8)
                thumb = Vector((x * kit.math.cos(kit.math.pi * turn), kit.math.sin(kit.math.pi * turn), 0))
                start = mixv((x * 0.235, -0.27, 1.53), (x * 0.365, -0.10, 1.635), turn)
                pole = mixv((x * 0.15, -0.5, -1), pole, turn)
            at = mixv(start, (x * 0.215, -0.02, 2.200), s)
            at.x += x * 0.05 * kit.math.sin(kit.math.pi * s)
            at += up
            P.hold(side, at, thumb, mixv(pole, (x * 0.5, -1, -0.1), s), tilt=mix(12, 4, s), blade=blade)
            out[gear[side]] = kit.bar_matrix(at, thumb)
        return out

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.7 if arnold else 1.2), ["shoulders"], ["triceps"], P=P, held=kit.each_held(gear),
                    allow=[("upperarm", "torso")], **how)


def build(entry, ctx):
    if entry["key"] == "ohp.base.barbell":
        return barbell(ctx)
    if entry["key"] == "ohp.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "ohp.seatedpress.dumbbell":
        return dumbbells(ctx, seated=True)
    if entry["key"] == "ohp.arnold.dumbbell":
        return dumbbells(ctx, arnold=True)
    raise NotImplementedError(f"{entry['key']}: not made yet")
