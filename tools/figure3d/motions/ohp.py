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


def dumbbells(ctx, arnold=False, seated=False, kneeling=False, sides="lr"):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in sides}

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

    if kneeling:  # the right knee down, the left foot flat in front
        from floorwork import Kneeling
        kit.stand(P)
        up = -P.head("upperarm_l")
        sit = Kneeling(ctx, width=0.11)
        P = sit.P
        up += P.head("upperarm_l")
        how = dict(planted=("foot_l", "ball_l"), camera=Vector((-2.8, -3.2, 0.6)))

    def kneel():
        sit.pose()
        P.leg("l", Vector((0.12, -0.53, kit.ANKLE)), Vector((0.05, -1, 0.3)))
        P.foot("l", 4)
    if sides == "r":
        import hands
        from motions.lunge import arms_down
        hands.use(P, "loose", sides="l")

    def pose(P, s, blade):
        sit.pose(-7) if seated else kneel() if kneeling else kit.stand(P)
        if sides == "r":
            arms_down(P, sides="l")
        out = {}
        for side in sides:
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

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.7 if arnold else 1.2), ["shoulders"] if sides == "lr" else ["shoulders@r"], ["triceps"] if sides == "lr" else ["triceps@r"], P=P, held=kit.each_held(gear),
                    allow=[("upperarm", "torso"), ("leg", "torso")], **how)


def band(ctx):
    """Standing on the band: it runs up in front of the forearms, so the hands go up a little wide."""
    from bands import Band, piece
    P = kit.Poser(ctx.rig)
    foot = (0.270, -0.12, 0.012)
    rubber, under = Band(foot, longer=0.045), piece("Under", (-foot[0], *foot[1:]), foot)

    def pose(P, s, blade):
        kit.stand(P, width=0.18)
        at = mixv((0.345, -0.160, 1.60), (0.405, -0.115, 2.150), s)
        at.x += 0.05 * kit.math.sin(kit.math.pi * s)
        return rubber.lay(P, at, -LEFT, mixv((0.35, 0.1, -1), (0.7, 0.05, -0.3), s), tilt=4, blade=blade)

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.1), ["shoulders"], ["triceps"], P=P, held=rubber.held(), static=[under],
                    soft={"Under": 0.014}, allow=[("upperarm", "torso")])


def push(ctx):
    """A short dip of the knees throws the bar up, the arms finish it."""
    import keys
    bar, half, P = equipment.barbell(), 0.29, kit.Poser(ctx.rig)
    way = keys.tracks({"dip": {0: 0, 0.06: 0, 0.17: 1, 0.27: 0, 0.88: 0, 0.95: 0.28}, "z": {0: 1.475, 0.17: 1.475, 0.265: 1.60, 0.46: 2.184, 0.62: 2.184, 0.90: 1.475}})

    def pose(P, t):
        v = way(t)
        s = (v["z"] - 1.475) / 0.72
        kit.lower(P, mix(kit.HIP - 0.002, 0.930, v["dip"]), 0.02 * v["dip"], 3 * v["dip"], 0.13, 14, gaze=0)
        past = ease((v["z"] - 1.76) / 0.34)
        at = Vector((0, mix(-0.205, -0.03, past), v["z"] - (kit.HIP - 0.002 - P.hip_middle().z)))
        P.gaze(mix(-7, 0, past))
        return {bar: kit.on_bar(P, at, half, mixv((0.42, -0.30, -1), (0.5, -1, -0.1), s), tilt=mix(18, 6, s), blade=(mix(0, 27, ease(s)), mix(4, 0, s)))}

    return kit.make(ctx, pose, kit.cycle(2.7), ["shoulders"], ["triceps", "quads", "glutes"], P=P, held=kit.bar_held(bar, half), jerk=9, allow=[("upperarm", "torso")])


def bradford(ctx):
    """The bar goes just over the head, from in front to behind the neck and back."""
    bar, half, P = equipment.barbell(), 0.37, kit.Poser(ctx.rig)
    kit.stand(P)
    crown = max(p.z for p in kit.Skin(ctx, P).points("head"))

    def pose(P, t):
        kit.stand(P)
        c = kit.math.cos(2 * kit.math.pi * t)  # +1 in front, -1 behind
        c = c * (1.22 - 0.22 * c * c)
        y = mix(-0.195, 0.165, 0.5 - 0.5 * c)
        over = kit.math.sqrt(max(0.0, 1 - abs(c) ** 2.6))
        z = mix(mix(1.515, 1.585, 0.5 - 0.5 * c), crown + 0.050, over)
        P.gaze(mix(mix(-6, 9, 0.5 - 0.5 * c), 2, over))
        return {bar: kit.on_bar(P, Vector((0, y, z)), half, (0.75, mix(-0.30, 0.05, 0.5 - 0.5 * c), -1), tilt=mix(16, 6, over), blade=(mix(2, 18, over), mix(4, -14, 0.5 - 0.5 * c)))}

    return kit.make(ctx, pose, kit.cycle(3.4), ["shoulders"], ["triceps", "traps"], P=P, held=kit.bar_held(bar, half), allow=[("upperarm", "torso"), ("upperarm", "head")])


def on_floor(ctx):
    """Sitting on the floor with the legs straight ahead, the bar pressed from the shoulders."""
    from machines import leg_by, sagittal
    bar, half, P = equipment.barbell(), 0.29, kit.Poser(ctx.rig)
    skin, hip, knee, heel = kit.Skin(ctx, P), [0.11], [0.13], 0.084
    slope = lambda fall, long: 90 - kit.math.degrees(kit.math.asin(fall / long))
    kit.stand(P)
    before = P.head("upperarm_l").copy()

    def sit():
        P.reset()
        P.hips((0, 0, hip[0]), pitch=-1)
        for side in "lr":
            out = Vector((SX[side] * 0.10, 0, 0))
            leg_by(P, side, sagittal(slope(hip[0] - knee[0], P.length["thigh_l"])) + out, sagittal(slope(knee[0] - heel, P.length["calf_l"])) + out, 14)

    for _ in range(4):
        sit()
        hip[0] -= min(p.z for p in skin.points("pelvis", "thigh")) - 0.001
        knee[0] -= 1.6 * (min(p.z for p in skin.points("calf")) - 0.001)
    sit()
    up = P.head("upperarm_l") - before
    up.x = 0

    def pose(P, s, blade):
        sit()
        z = mix(1.475, 2.195, s)
        past = ease((z - 1.76) / 0.34)
        P.gaze(mix(-7, 0, past))
        return {bar: kit.on_bar(P, Vector((0, mix(-0.205, -0.03, past), z)) + up, half, mixv((0.42, -0.30, -1), (0.5, -1, -0.1), s), tilt=mix(18, 6, s), blade=blade)}

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(), ["shoulders"], ["triceps", "core"], P=P, held=kit.bar_held(bar, half), planted=(), camera=Vector((-2.6, -3.1, 0.9)),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def kettlebell(ctx, side="r"):
    """From the rack at the shoulder, the bell on the outside of the forearm, straight up; the palm turns forward on the way."""
    import hands
    from motions.lunge import arms_down
    P, bell, x, other = kit.Poser(ctx.rig), equipment.kettlebell(horn=0.12), SX[side], "l" if side == "r" else "r"
    hands.use(P, "loose", sides=other)

    def pose(P, s, blade):
        kit.stand(P)
        arms_down(P, sides=other)
        turn = kit.rad(mix(96, 4, ease(s / 0.85)))  # the thumb from behind to inward
        thumb = Vector((-x * kit.math.cos(turn), kit.math.sin(turn), 0))
        at = mixv((x * 0.240, -0.175, 1.600), (x * 0.222, -0.015, 2.200), s)
        at.x += x * 0.120 * kit.math.sin(kit.math.pi * s)
        P.hold(side, at, thumb, mixv((x * 0.10, -0.15, -1), (x * 0.6, -0.9, -0.1), s), blade=blade)
        along = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
        palm = along.cross(thumb) if side == "l" else thumb.cross(along)
        return {bell: equipment.on_the_back(at, thumb, along, palm)}

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.45), [f"shoulders@{side}"], [f"triceps@{side}", "core"], P=P, held=[kit.Held(side, equipment.parts(bell)[0], bell)], soft={"Bell": 0.012},
                    allow=[("upperarm", "torso"), ("arm", "torso")])


def waiter(ctx, side="r"):
    """Walking with a kettlebell held straight up over one shoulder."""
    import dataclasses
    import gait
    import keys
    P, bell, x, other = kit.Poser(ctx.rig), equipment.kettlebell(horn=0.12), SX[side], "l" if side == "r" else "r"
    import hands
    hands.use(P, "loose", sides=other)
    style = dataclasses.replace(gait.WALK, seconds=1.13, front=-0.33, back=0.35, lean=2, turn=5, swing=((0.28, 0.25, 0.05, 48), (0.55, -0.06, 0.035, 14), (0.82, -0.35, 0.035, -12)), strike=-17, push=44)
    stride = gait.Stride(ctx, P, style)

    def pose(P, t):
        stride.pose(t, twist=0.8)
        ahead, bend = stride.swing(other, t)
        keys.arm(P, other, 14, 0.7 * ahead, 0.5 * bend, 10)
        P.blade(side, 27, 0)
        a = P.head(f"upperarm_{side}")
        P.blade(side, -27, 0)
        at, thumb = a + Vector((-x * 0.004, -0.012, 0.590)), Vector((-x, 0.05, 0)).normalized()
        P.hold(side, at, thumb, Vector((x * 0.7, -0.8, -0.1)), blade=(27, 0))
        along = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
        return {bell: equipment.on_the_back(at, thumb, along, along.cross(thumb) if side == "l" else thumb.cross(along))}

    return kit.make(ctx, pose, kit.cycle(style.seconds), [f"shoulders@{side}", "core"], [f"triceps@{side}", f"traps@{side}"], P=P, held=[kit.Held(side, equipment.parts(bell)[0], bell)], camera=gait.CAMERA, planted=(),
                    allow=[*gait.TOUCH, ("upperarm", "head")], jerk=keys.FLING, flies=True, soft={"Bell": 0.012})


def landmine(ctx):
    """One end of the bar in a corner on the floor: the other, in both hands, goes from the chest up and ahead, the body leaning in
    over the front foot."""
    P, tube, m = kit.Poser(ctx.rig), equipment.tube, kit.math
    root, long = Vector((0, -2.027, 0.04)), 2.146  # from the corner to the middle between the hands
    bar = equipment.group("Bar", [tube("Shaft", (long - 0.13, 0, 0), (long + 0.10, 0, 0), equipment.BAR_RADIUS, "iron"), tube("Rod", (0, 0, 0), (long - 0.12, 0, 0), 0.0145, "iron"), equipment.ball("Corner", 0.034, (0, 0, 0), "iron"),
                                  equipment.ball("Tip", 0.0152, (long + 0.10, 0, 0), "iron"), tube("Collar", (long - 0.225, 0, 0), (long - 0.20, 0, 0), 0.04, "iron"), *[tube(f"Plate{i}", (long - d - 0.045, 0, 0), (long - d, 0, 0), 0.15, "rubber", 96) for i, d in enumerate((0.235, 0.29))]])
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    still = equipment.group("Base", [equipment.block("Base", (0.24, 0.24, 0.02), (0, root.y, 0.01), "steel", 0.004)])

    def pose(P, s):
        P.reset()
        P.hips((0, mix(0.03, -0.10, s), mix(0.985, 0.975, s)), pitch=mix(4, 17, s))
        P.gaze(-3)
        P.leg("l", Vector((0.12, -0.22, kit.ANKLE)), Vector((0.05, -1, 0)))
        P.foot("l", 6)
        P.on_toes("r", (-0.12, 0.27, kit.BALL + 0.005), mix(30, 38, s), 6, Vector((-0.05, -1, 0)))
        a = m.radians(mix(35.9, 51.1, s))
        d = Vector((0, m.cos(a), m.sin(a)))
        turn = kit.Matrix((d, LEFT.cross(d) * -1, LEFT)).transposed()
        out = {bar: kit.Matrix.Translation(root) @ turn.to_4x4()}
        for side, at in (("r", long + 0.047), ("l", long - 0.047)):
            x = SX[side]
            P.hold(side, root + at * d, d, Vector((x * mix(0.55, 0.45, s), mix(0.15, -0.2, s), -1)), blade=(mix(0, 14, s), mix(4, 14, s)))
            out[grips[side]] = kit.bar_matrix(root + at * d, d)
        return out

    return kit.make(ctx, pose, kit.reps(1.15, 0.2), ["shoulders"], ["chest", "triceps"], P=P, held=[kit.Held(s, equipment.parts(bar)[0], grips[s]) for s in "lr"], static=[still], camera=Vector((-3.1, -2.5, 0.6)),
                    planted=("foot_l", "ball_l", "ball_r"), allow=[("upperarm", "torso"), ("hand", "hand"), ("arm", "arm"), ("hand", "arm")])


def viking(ctx):
    """Standing between two levers that hang on a frame behind: the handles go straight up from the shoulders."""
    from machines import Arms, swing
    P = kit.Poser(ctx.rig)
    kit.stand(P)
    a = P.head("upperarm_l")
    at, pivot = Vector((a.x + 0.045, a.y - 0.124, a.z + 0.045)), (1.05, 1.80)
    arms = Arms(pivot, at, (0, 1, 0), aside=0.115, end=-1)
    rise = swing(pivot, at, 0.545)

    def pose(P, s, blade):
        kit.stand(P)
        return arms.hold(P, mix(0, rise, s), mixv((0.35, -0.10, -1), (0.6, -0.7, -0.2), s), tilt=mix(12, 4, s), blade=blade)

    return kit.make(ctx, kit.gliding(P, pose), kit.reps(1.15, 0.2), ["shoulders"], ["triceps"], P=P, held=arms.held(), static=[equipment.group("Stand", arms.stand(0.45, 1.45))], allow=[("upperarm", "torso")])


def build(entry, ctx):
    more = {"ohp.pushpress.barbell": push, "ohp.bradford.barbell": bradford, "ohp.zpress.barbell": on_floor, "ohp.base.kettlebell": kettlebell, "ohp.waiters.kettlebell": waiter,
            "ohp.landminepress.barbell": landmine, "ohp.viking.none-machine": viking}.get(entry["key"])
    if more:
        return more(ctx)
    lift = {"ohp.cleanpress.barbell": "clean_press", "ohp.snatch.dumbbell": "snatch", "ohp.thruster.dumbbell": "thruster", "ohp.thrusterone.dumbbell": "thruster_one"}.get(entry["key"])
    if lift:
        from motions import lifts
        return getattr(lifts, lift)(ctx)
    if entry["key"] in ("ohp.devil.dumbbell", "ohp.manmaker.dumbbell"):
        from motions import burpee
        return burpee.build(entry, ctx)
    if entry["key"] == "ohp.onearm.dumbbell":
        return dumbbells(ctx, sides="r")
    if entry["key"] == "ohp.kneelpress.dumbbell":
        return dumbbells(ctx, kneeling=True)
    if entry["key"] == "ohp.base.barbell":
        return barbell(ctx)
    if entry["key"] == "ohp.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "ohp.seatedpress.dumbbell":
        return dumbbells(ctx, seated=True)
    if entry["key"] == "ohp.seatedpress.none-machine":
        from motions.machinepress import build as machine
        return machine(entry, ctx)
    if entry["key"] == "ohp.base.band":
        return band(ctx)
    if entry["key"] == "ohp.arnold.dumbbell":
        return dumbbells(ctx, arnold=True)
    raise NotImplementedError(f"{entry['key']}: not made yet")
