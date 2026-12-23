"""Curls: the elbows stay at the sides while the forearms swing up."""
import equipment
import hands
import kit
from kit import DOWN, FORWARD, LEFT, SX, UP, Vector, direction, mix

UPPER = 12  # the upper arm hangs this far out from the body, degrees
CARRY = 6  # the forearm points this much further out: the natural carrying angle, palms forward
LOW, HIGH = 12, 138  # forearm, degrees forward from straight down


def bells():
    return {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}


def arms(P, s, out, gear, thumb_at, high=HIGH, carry=CARRY, low=LOW):
    for side in "lr":
        upper = direction(UPPER, mix(1, 7, s), side)
        fore = direction(UPPER + carry, mix(low, high, s), side)
        out[gear[side]] = P.carry(side, upper, fore, thumb_at(side, s, fore))
    return out


def dumbbells(ctx, thumb_at, carry=CARRY):
    gear = bells()

    def pose(P, s):
        kit.stand(P)
        return arms(P, s, {}, gear, thumb_at, carry=carry)

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], allow=[("upperarm", "torso")],
                    held=kit.each_held(gear))


def palms_up(side, s, fore):
    return SX[side] * LEFT


def palms_in(side, s, fore):  # a hammer grip: the thumb side leads the lift
    return fore.cross(LEFT).normalized()


def barbell(ctx, drag=False):
    bar = equipment.barbell(plate=0.16, half=0.42)
    half = 0.235

    def pose(P, s):
        kit.stand(P)
        shoulder = P.head("upperarm_l")
        a = kit.rad(mix(22, 132, s))  # the bar starts in front of the thighs, not between them
        if drag:  # the bar slides up the body and the elbows go back
            at = Vector((0, mix(-0.205, -0.235, s), mix(0.985, 1.32, s)))
            pole = (0.12, 1, -0.25)
        else:
            elbow = shoulder + P.length["upperarm_l"] * direction(4, mix(14, 9, s))
            reach = P.length["lowerarm_l"] + 0.078
            at = Vector((0, elbow.y - reach * kit.math.sin(a), elbow.z - reach * kit.math.cos(a)))
            at += 0.036 * Vector((0, -kit.math.cos(a), kit.math.sin(a)))
            pole = (0.1, 0.35, -1)
        return {bar: kit.on_bar(P, at, half, pole, thumbs_in=False, blade=(0, 0))}

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], allow=[("upperarm", "torso")],
                    held=kit.bar_held(bar, half))


def cable(ctx, rope=False):
    """Facing a low pulley: a straight bar, palms up, or a rope, palms in."""
    from cables import FACING, Line, Rope, two_hands
    P = kit.Poser(ctx.rig)
    line = Line((0, -0.92), 0.16)
    gear = Rope(line) if rope else equipment.straight_bar(half=0.30)

    def pose(P, s):
        kit.stand(P)
        shoulder = P.head("upperarm_l")
        a = kit.rad(mix(41 if rope else 29, 128, s))  # the rope's tails hang below the fists: clear of the thighs
        elbow = shoulder + P.length["upperarm_l"] * direction(11, mix(16 if rope else 9, 9, s))
        fore = Vector((0, -kit.math.sin(a), -kit.math.cos(a)))
        square = Vector((0, -kit.math.cos(a), kit.math.sin(a)))  # up out of the fist
        at = elbow + (P.length["lowerarm_l"] + 0.078) * fore
        if rope:
            return gear.lay(P, Vector((0.165, at.y, at.z)) + 0.02 * square, square, (0.35, 0.35, -1), blade=(0, 0))
        return two_hands(P, line, gear, Vector((0, at.y, at.z)) + 0.036 * square, 0.215, (0.1, 0.35, -1), blade=(0, 0), thumbs_in=False)

    held = gear.held() if rope else kit.bar_held(gear, 0.215)
    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], P=P, held=held, static=line.static(), camera=FACING,
                    allow=[("upperarm", "torso")])


def band(ctx):
    """Standing on the band, a handle in each hand, palms up."""
    from bands import Band, piece
    P = kit.Poser(ctx.rig)
    foot = (0.215, 0.0, 0.012)
    rubber, under = Band(foot, longer=0.035), piece("Under", (-foot[0], *foot[1:]), foot)

    def pose(P, s):
        kit.stand(P)
        out = {}
        for side in "lr":
            m = P.carry(side, direction(13, mix(4, 9, s), side), direction(15, mix(24, 134, s), side), palms_up(side, s, None))
            root = rubber.lines[side].frame(m.translation, m.to_3x3().col[0])
            out |= {rubber.grips[side]: root, **rubber.lines[side].lay(root, rubber.hook)}
        return out

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], P=P, held=rubber.held(), static=[under], soft={"Under": 0.014},
                    allow=[("upperarm", "torso")])


def incline(ctx):
    """Lying back on a bench, the arms hang straight down behind the body."""
    from motions.bench import CAMERA, PADS, OnBench
    bench = OnBench(ctx, 52)
    gear = bells()

    def pose(P, s):
        bench.pose()
        return arms(P, s, {}, gear, palms_up, high=134, low=2)

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], P=bench.P, held=kit.each_held(gear), static=[bench.gear], camera=CAMERA, soft=PADS,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def one_by_one(ctx):
    """One arm at a time; the palm turns up on the way."""
    import keys
    gear = bells()
    right = keys.track({0.0: 0.0, 0.22: 1.0, 0.28: 1.0, 0.49: 0.0, 1.0: 0.0})

    def pose(P, t):
        kit.stand(P)
        out = {}
        for side in "lr":
            s = right(t if side == "r" else (t + 0.5) % 1)
            fore = direction(UPPER + CARRY * s, mix(LOW, HIGH, s), side)
            turn = kit.ease(s * 1.7)
            thumb = (1 - turn) * palms_in(side, s, fore) + turn * palms_up(side, s, fore)
            out[gear[side]] = P.carry(side, direction(UPPER, mix(1, 7, s), side), fore, thumb)
        return out

    return kit.make(ctx, pose, kit.cycle(3.9), ["biceps"], ["forearms"], allow=[("upperarm", "torso")], held=kit.each_held(gear))


def zottman(ctx):
    """Up with the palms up, turned over at the top, down with the palms down."""
    import keys
    gear = bells()
    run = keys.tracks({"s": {0.0: 0.0, 0.33: 1.0, 0.45: 1.0, 0.82: 0.0, 1.0: 0.0}, "turn": {0.0: 0.0, 0.22: 0.0, 0.47: 180.0, 0.74: 180.0, 1.0: 0.0}})

    def pose(P, t):
        kit.stand(P)
        f, out = run(t), {}
        s, a = f["s"], kit.rad(f["turn"])
        for side in "lr":
            fore = direction(UPPER + CARRY, mix(LOW + 6, HIGH - 8, s), side)
            thumb = kit.math.cos(a) * palms_up(side, s, fore) + kit.math.sin(a) * palms_in(side, s, fore)
            out[gear[side]] = P.carry(side, direction(UPPER, mix(1, 7, s), side), fore, thumb)
        return out

    return kit.make(ctx, pose, kit.cycle(3.9), ["biceps", "forearms"], [], allow=[("upperarm", "torso")], held=kit.each_held(gear))


def ez(ctx):
    """The cranked bar: the hands turn a little in."""
    from equipment import BAR_RADIUS, ball, cylinder, group, tube
    turn = 17.0
    c, n = kit.math.cos(kit.rad(turn)), kit.math.sin(kit.rad(turn))
    inner, grip = 0.095, 0.165  # the straight middle, and each slanted part that a hand holds
    corner = [(0.0, 0.0), (inner, 0.0), (inner + grip * c, grip * n), (inner + (grip + 0.10) * c, (grip - 0.10) * n), (0.43, (grip - 0.10) * n)]  # along the bar, across it
    shafts, meshes = {}, []
    for side in "lr":
        x = SX[side]
        p = [Vector((x * a, 0, b)) for a, b in corner]
        for i, (a, b) in enumerate(zip(p, p[1:])):
            piece = tube("Shaft", a, b, BAR_RADIUS, "iron")
            meshes += [piece, ball("Bend", BAR_RADIUS + 0.0002, b, "iron")]
            if i == 1:
                shafts[side] = piece
        meshes += [tube("Collar", (x * 0.43, 0, p[-1].z), (x * 0.455, 0, p[-1].z), 0.034, "iron"), tube("PlateA", (x * 0.46, 0, p[-1].z), (x * 0.50, 0, p[-1].z), 0.125, "rubber", 96),
                   tube("Sleeve", (x * 0.43, 0, p[-1].z), (x * 0.57, 0, p[-1].z), 0.022, "iron"), tube("Hub", (x * 0.45, 0, p[-1].z), (x * 0.512, 0, p[-1].z), 0.045, "iron")]
    bar = group("Bar", meshes)
    grips = {s: group(f"Grip_{s}", []) for s in "lr"}
    spot = {s: (Vector((SX[s] * (inner + grip / 2 * c), 0, grip / 2 * n)), Vector((SX[s] * c, 0, n))) for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        a = kit.rad(mix(31, 134, s))
        shoulder = P.head("upperarm_l")
        elbow = shoulder + P.length["upperarm_l"] * direction(4, mix(12, 9, s))
        reach = P.length["lowerarm_l"] + 0.078 - grip / 2 * n
        at = Vector((0, elbow.y - reach * kit.math.sin(a), elbow.z - reach * kit.math.cos(a))) + 0.036 * Vector((0, -kit.math.cos(a), kit.math.sin(a)))
        out = Vector((0, -kit.math.sin(a), -kit.math.cos(a)))  # the way the forearms point: the hands' corners bend that way
        m = kit.Matrix.Translation(at) @ kit.Matrix((LEFT, out.cross(LEFT), out)).transposed().to_4x4()
        placed = {bar: m}
        for side in "lr":
            here, thumb = m @ spot[side][0], m.to_3x3() @ spot[side][1]
            P.hold(side, here, thumb, Vector((SX[side] * 0.5, 0.35, -1)))
            placed[grips[side]] = kit.bar_matrix(here, thumb)
        return placed

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], allow=[("upperarm", "torso")], held=[kit.Held(s, shafts[s], grips[s]) for s in "lr"])


def preacher(ctx, gear):
    """The backs of the upper arms on a slanted pad: "barbell", "dumbbell" (one arm) or "machine"."""
    from cables import SEAT, Seated
    from machines import Arms, turned
    top, ahead, low, high = 0.46, 47.0, 58.0, 152.0 if gear != "machine" else 142.0
    sit = Seated(ctx, top=top, feet=-0.36, width=0.27, toes=22)
    P, tube = sit.P, equipment.tube
    upper = {s: direction(-3 if gear != "dumbbell" else 0, ahead, s) for s in "lr"}

    def body():
        sit.pose(13, spine=5, gaze=14)

    def curl(s, side):
        fore = direction(-2, mix(low, high, s), side)
        return P.carry(side, upper[side], fore, palms_up(side, s, fore), blade=(4, 12))

    body()
    held0 = {s: curl(0, s) for s in "lr"}
    a = P.head("upperarm_l")
    d = Vector((0, -kit.math.sin(kit.rad(ahead)), -kit.math.cos(kit.rad(ahead))))
    n = Vector((0, -d.z, d.y))  # from the arm into the pad
    flat = max((p - a).dot(n) for p in sit.skin.points("upperarm_l") if 0.16 < (p - a).dot(d) < 0.27) - 0.006
    chest = sit.chest(a.z - 0.17) - 0.004
    start = (a.y + flat * n.y - chest) / -d.y
    p, q = a + start * d + flat * n, a + 0.40 * d + flat * n
    r = q + 0.07 * n
    outline = [(p.y, p.z), (q.y, q.z), (r.y, r.z), (p.y, r.z + (p.y - r.y) * 0.25)]
    half = 0.29
    verts = [(x, *c) for x in (-half, half) for c in outline]
    pad = equipment.mesh("ArmPad", verts, [(0, 1, 2, 3), (4, 5, 6, 7), *[(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]], "pad", 0.012)
    post = (p.y + r.y) / 2 - 0.03
    parts = [pad, equipment.block("Seat", (0.36, 0.32, 0.08), (0, 0.03, top - 0.04)), tube("Leg", (0, 0.05, top - 0.08), (0, 0.05, 0.03), 0.03),
             tube("Post", (0, post, 0.03), (0, post, r.z + 0.03), 0.032), tube("Beam", (0, post, 0.026), (0, 0.24, 0.026), 0.028),
             *[tube("Foot", (-x, y, 0.026), (x, y, 0.026), 0.026) for x, y in ((0.17, post), (0.27, 0.24))]]
    if gear == "machine":
        elbow = P.head("lowerarm_l")
        at = held0["l"].translation
        arm = Arms((elbow.y, elbow.z), at, held0["l"].to_3x3().col[0], aside=0.115, end=1, gap=0.27)
        x, m = arm.out + 0.045, p.lerp(q, 0.5) + 0.035 * n  # the axle is carried by the sides of the pad
        parts += [part for s in (-1, 1) for part in (tube("Bracket", (s * x, elbow.y, elbow.z), (s * x, m.y, m.z), 0.018), equipment.ball("Corner", 0.0182, (s * x, m.y, m.z), "steel"),
                                                     tube("Bracket", (s * x, m.y, m.z), (s * (half - 0.02), m.y, m.z), 0.018))]
        holds = arm.held()
    elif gear == "barbell":
        bar = equipment.barbell(plate=0.15, half=0.40)
        holds = kit.bar_held(bar, abs(held0["l"].translation.x))
    else:
        hands.use(P, "loose", sides="l")
        bell = equipment.dumbbell()
        holds = [kit.Held("r", equipment.parts(bell)[0], bell)]
    frame = equipment.group("Bench", parts)

    def pose(P, s):
        body()
        if gear == "dumbbell":  # the other arm rests on the pad
            fore = direction(-6, ahead + 3, "l")
            P.blade("l", 4, 12)
            shoulder = P.head("upperarm_l")
            P.limb("arm", "l", shoulder + P.length["upperarm_l"] * upper["l"] + P.length["lowerarm_l"] * fore, Vector((0.2, 0, -1)))
            P.hand("l", fore, n)
            return {bell: curl(s, "r")}
        m = {side: curl(s, side) for side in "lr"}
        if gear == "barbell":
            return {bar: kit.bar_matrix((m["l"].translation + m["r"].translation) / 2)}
        return {arm.lever: turned(arm.pivot, mix(0, high - low, s)), **{arm.roots[k]: v for k, v in m.items()}}

    side = "@r" if gear == "dumbbell" else ""
    return kit.make(ctx, pose, kit.reps(), ["biceps" + side], ["forearms" + side], P=P, held=holds, static=[frame], camera=Vector((-3.0, -2.8, 0.95)), planted=(),
                    soft={**SEAT, "ArmPad": 0.016, "Arm": 0.006}, allow=[("upperarm", "torso"), ("leg", "torso")])


def wrists(ctx, over):
    """Seated, the forearms along the thighs and the hands past the knees: only the wrists move. `over`: the palms down."""
    from cables import SEAT, Seated
    top = 0.44
    sit = Seated(ctx, top=top, feet=-0.50, width=0.16, toes=6)
    P = sit.P
    bench = equipment.bench(0, top, hinge=0.30, seat=0.36, back=0.70)
    gear = bells()
    thumb = lambda side: (-1 if over else 1) * SX[side] * LEFT
    sit.pose(30)
    knee = P.head("calf_l").copy()
    wrist_y = knee.y - 0.05
    on = max(p.z for p in sit.skin.points("thigh_l", "calf_l") if knee.y - 0.02 < p.y < knee.y + 0.20)
    level = [on + 0.036]
    lean = [30.0]

    def body():
        """Lean forward until the elbows reach their place on the thighs."""
        lo, hi = 10.0, 62.0
        for _ in range(14):
            lean[0] = (lo + hi) / 2
            sit.pose(lean[0] * 0.8, spine=lean[0] * 0.3)
            P.blade("l", 2, 8)
            e = Vector((knee.x, wrist_y + P.length["lowerarm_l"], level[0] + 0.012))
            lo, hi = (lean[0], hi) if (P.head("upperarm_l") - e).length > P.length["upperarm_l"] and P.head("upperarm_l").y > e.y - 0.03 else (lo, lean[0])

    body()

    def pose(P, s):
        sit.pose(lean[0] * 0.8, spine=lean[0] * 0.3, gaze=38)
        out = {}
        for side in "lr":
            x = SX[side]
            P.blade(side, 2, 8)
            a = P.head(f"upperarm_{side}")
            e = Vector((x * knee.x, wrist_y + P.length["lowerarm_l"], level[0] + 0.012))
            fore = Vector((0, -1, -0.045)).normalized()
            out[gear[side]] = P.carry(side, e - a, fore, thumb(side), tilt=(mix(34, -30, s) if over else mix(-46, 34, s)) * (1 if not over else -1), blade=(2, 8))
        return out

    return kit.make(ctx, pose, kit.reps(0.8, 0.3), ["forearms"], [], P=P, held=kit.each_held(gear), static=[bench], planted=(), camera=Vector((-3.2, -2.4, 1.0)),
                    soft={**SEAT, "BackPad": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "leg")])


def bayesian(ctx):
    """The back to a low pulley, the arm behind the body: the handle comes forward and up."""
    from cables import Line
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose", sides="l")
    line = Line((-0.20, 0.72), 0.14)
    grip = equipment.handle("Handle", longer=0.05)

    def pose(P, s):
        kit.stand(P, 0.13, 8, pitch=6, back=-0.01)
        fore = direction(4, mix(-24, 100, s), "r")
        m = P.carry("r", direction(9, -26, "r"), fore, palms_up("r", s, fore), blade=(0, -8))
        at, thumb = m.translation, m.to_3x3().col[0]
        free = direction(8, 12, "l")
        P.limb("arm", "l", P.head("upperarm_l") + 0.266 * direction(12, 0, "l") + 0.256 * free, kit.BACK)
        P.hand("l", free, -LEFT)
        f = line.frame(at, thumb)
        return {grip: f, **line.lay(f, 0.16)}

    return kit.make(ctx, pose, kit.reps(1.05, 0.3), ["biceps@r"], ["forearms@r"], P=P, held=[kit.Held("r", equipment.parts(grip)[0], grip)], static=line.static(),
                    camera=Vector((-3.2, -2.5, 0.6)), allow=[("upperarm", "torso")])


def build(entry, ctx):
    more = {"curl.base.dumbbell-incline": incline, "curl.alternating.dumbbell": one_by_one, "curl.zottman.dumbbell": zottman, "curl.ez.barbell": ez, "curl.bayesian.cable": bayesian,
            "curl.preacher.barbell": lambda c: preacher(c, "barbell"), "curl.preacher.dumbbell": lambda c: preacher(c, "dumbbell"), "curl.preacher.none-machine": lambda c: preacher(c, "machine"),
            "curl.reverse.dumbbell": lambda c: dumbbells(c, lambda side, s, fore: -SX[side] * LEFT), "curl.wrist.dumbbell": lambda c: wrists(c, False),
            "curl.wristreverse.dumbbell": lambda c: wrists(c, True)}.get(entry["key"])
    if more:
        return more(ctx)
    key = entry["key"]
    if key == "curl.grip.none":
        from motions.squeeze import grippers
        return grippers(ctx)
    if key == "curl.base.cable":
        return cable(ctx)
    if key == "curl.hammer.cable":
        return cable(ctx, rope=True)
    if key == "curl.base.dumbbell":
        return dumbbells(ctx, palms_up)
    if key == "curl.hammer.dumbbell":
        return dumbbells(ctx, palms_in, carry=2)
    if key == "curl.base.barbell":
        return barbell(ctx)
    if key == "curl.base.band":
        return band(ctx)
    if key == "curl.dragcurl.barbell":
        return barbell(ctx, drag=True)
    raise NotImplementedError(f"{key}: not made yet")
