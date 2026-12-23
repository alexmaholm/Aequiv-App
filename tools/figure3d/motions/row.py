"""Bent-over rows: the trunk is still, the elbows drive back past the ribs."""
import equipment
import kit
from kit import LEFT, SX, UP, Vector, mix, mixv

CAMERA = Vector((-3.2, -2.5, 1.35))  # higher and more from the side: the back shows
WORK = ["lats", "upper_back"]
HELP = ["biceps", "delt_rear", "lower_back"]


def stance(P, back, lean, knee, width=0.15, toes=12):
    kit.knee_bend(P, back, lean, knee, width, toes, gaze=0.55 * lean)


def barbell(ctx, lean=56, under=False, half=0.29, top=(-0.215, 1.115), knee=28):
    """`top` is where on the approved stance's front (y, z) the bar meets the belly."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=0.2)
    touch = (0, shape.front(top[1], 0.2) - equipment.BAR_RADIUS - 0.012, top[1])

    def pose(P, s):
        def place(back):
            stance(P, back, lean, knee)
            sh = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            low = Vector((0, sh.y - 0.02, sh.z - kit.math.sqrt(0.620 ** 2 - (half - 0.205) ** 2)))
            high = kit.on_body(P, "spine_01", touch)
            at = low.lerp(high, s)
            at.y = kit.soft_min(at.y, shape.leg_front(P, at.z, 0.03) - equipment.BAR_RADIUS - 0.012)
            shrugged = (mix(-2, 0, s), mix(12, -13, s))
            m = kit.on_bar(P, at, half, mixv((0.8, 0.9, 0.1), (0.42, 0.5, 1), s), thumbs_in=not under, blade=shrugged)
            return {bar: m}, [(50, at)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.0, 0.35), WORK, HELP, P=P, held=kit.bar_held(bar, half), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(50, d[bar].translation)])


def pendlay(ctx):
    """Every lift from the floor: the back level and still, the bar straight up past the knees and then to the chest."""
    P = kit.Poser(ctx.rig)
    P.give = 0.030
    shape = kit.Shape(ctx, P)
    half, kilos, past = 0.35, 90, 0.50
    bar = equipment.barbell(plate=0.225)
    still = []

    def place(back, s):
        stance(P, back, 95, 50, width=0.16, toes=18)  # the thighs beside the belly, not into it
        low = Vector((0, shape.leg_front(P, 0.5, 0.08) - equipment.BAR_RADIUS - 0.012, 0.226))
        top = P.head("spine_03") + Vector((0, -0.055, -0.243))  # against the chest, where the thighs leave room for it
        at = Vector((0, mix(low.y, top.y, kit.ease((s - past) / (1 - past))), mix(low.z, top.z, s)))
        m = kit.on_bar(P, at, half, mixv((0.8, 0.9, 0.1), (0.42, 0.5, 1), s), thumbs_in=True, blade=(mix(-2, 0, s), mix(12, -13, s)))
        return {bar: m}, [(kilos, at)]

    def pose(P, s):
        if not still:  # over its feet halfway up, and there it stays
            kit.balanced(P, lambda back: (still.append(back), place(back, 0.5))[1])
            P.reset()
        return place(still[-1], s)[0]

    return kit.make(ctx, pose, kit.reps(0.95, 0.12, 0.45), WORK, HELP, P=P, held=kit.bar_held(bar, half), camera=CAMERA, jerk=12,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(kilos, d[bar].translation)])


def one_arm(ctx, bell):
    """One knee and one hand on a bench, the back level; the free arm rows the weight to the hip."""
    import hands
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat", sides="l")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    top, x0 = 0.44, 0.13
    bench = equipment.group("Bench", [equipment.block("Seat", (0.29, 1.18, 0.08), (x0, -0.28, top - 0.04)),
                                      equipment.tube("Beam", (x0, -0.78, top - 0.11), (x0, 0.22, top - 0.11), 0.028),
                                      *[equipment.tube("Leg", (x0, y, top - 0.11), (x0, y, 0.03), 0.026) for y in (-0.70, 0.14)],
                                      *[equipment.tube("Foot", (x0 - 0.17, y, 0.026), (x0 + 0.17, y, 0.026), 0.026) for y in (-0.70, 0.14)]])
    gear = equipment.kettlebell() if bell == "kettlebell" else equipment.dumbbell()
    rest = [0.075, 0.05]  # the knee and the ankle over the pad, found below
    slope = kit.rad(24)

    def stand():
        P.reset()
        thigh, arm = P.length["thigh_l"], 0.992 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
        hip = Vector((0.0, 0, top + rest[0] + thigh * kit.math.cos(slope)))
        want = top + wrist + arm - hip.z  # the shoulders sit where a straight supporting arm puts them
        trunk, behind = 0.476, 0.031
        pitch = 90 - kit.math.degrees(kit.math.asin((want - behind) / trunk))
        P.hips(hip, pitch=pitch)
        P.gaze(68)
        knee = Vector((0.115, -thigh * kit.math.sin(slope), top + rest[0]))
        rise = rest[1] - rest[0]
        ankle = knee + Vector((0, kit.math.sqrt(P.length["calf_l"] ** 2 - rise ** 2), rise))
        P.leg("l", ankle, Vector((0, -1, -0.3)))
        P.foot("l", 0, 148)
        P.leg("r", Vector((-0.27, 0.02, kit.ANKLE)), Vector((-0.1, -1, 0.1)))
        P.foot("r", 14)
        a = P.head("upperarm_l")
        kit.palm(P, "l", Vector((a.x + 0.01, a.y - 0.01, top + wrist)), Vector((0.5, 1, 0)), 6, blade=(0, 0))

    for _ in range(3):
        stand()
        rest[0] += top - 0.004 - skin.low("thigh_l", "calf_l")
        rest[1] += top - 0.002 - skin.low("foot_l", "ball_l")

    def pose(P, s):
        stand()
        a = P.head("upperarm_r")
        low = Vector((a.x - 0.01, a.y - 0.03, a.z - 0.595))
        high = Vector((a.x - 0.075, a.y + 0.175, a.z - 0.275))
        at = low.lerp(high, s) + Vector((0, -0.03, 0)) * kit.math.sin(kit.math.pi * s)
        P.hold("r", at, kit.FORWARD, mixv((-0.5, 1, 0), (-0.12, 0.7, 1), s), blade=(0, mix(10, -12, s)))
        return {gear: kit.bar_matrix(at, kit.FORWARD)}

    work, helping = [f"{m}@r" for m in WORK], ["biceps@r", "delt_rear@r"]
    return kit.make(ctx, pose, kit.reps(1.0, 0.35), work, helping, P=P, held=[kit.Held("r", equipment.parts(gear)[0], gear)], static=[bench],
                    camera=Vector((-3.2, -2.3, 1.35)), planted=("foot_r", "hand_l"), on={"hand_l": top}, slack=0.006, soft={"Seat": 0.012},
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def band(ctx):
    """Sitting with straight legs, the band round the soles: the handles come in to the belly."""
    from bands import THICK, Band, piece
    from cables import Seated, front
    sit = Seated(ctx, top=0.0, press=0.0)
    P = sit.P

    def sitting(lean, gaze=4):
        sit.pose(lean, gaze=gaze, legs=False)
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * 0.105, -0.952, 0.075)), Vector((x * 0.1, 0, 1)))
            P.foot(side, 6, -82)

    sitting(0)
    sole = [p for p in sit.skin.points("foot_l", "ball_l") if 0.10 < p.z < 0.16]
    edge = Vector((max(p.x for p in sole) + THICK, min(p.y for p in sole) - THICK, 0.13))
    rubber = Band(edge)
    under = piece("Loop", (-edge.x, edge.y, edge.z), edge)
    sitting(-6)
    near = Vector((0.175, sit.chest(0.405, 0.2) + 0.015, 0.405))

    def pose(P, s):
        sitting(mix(9, -6, s))
        a = P.head("upperarm_l")
        far = Vector((0.165, 0, 0)) + Vector((0, a.y, a.z)) + front(62, 0.622)
        return rubber.lay(P, far.lerp(near, s), mixv((-0.25, -0.35, 1), (-0.1, -0.5, 1), s), (mix(0.6, 0.35, s), 1, mix(-0.6, -0.1, s)),
                          blade=(0, mix(12, -13, s)))

    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["back"], ["biceps", "forearms"], P=P, held=rubber.held(), static=[under],
                    camera=Vector((-3.0, -2.5, 0.95)), planted=(), allow=[("upperarm", "torso"), ("leg", "torso")])


def on_chest(ctx, angle=40.0):
    """Chest down on a bench, both weights rowed up beside the ribs. A level bench stands high and carries the legs too."""
    from floorwork import Prone
    from machines import leg_by
    level = angle == 0
    body = Prone(ctx, angle, height=0.80 if level else 0.46, up_pad=0.50)
    P, still = body.P, body.gear
    if level:
        block, tube = equipment.block, equipment.tube
        still.matrix_world = kit.Matrix.Translation((0, 0, -9))  # the short one is not used
        still = equipment.group("LongBench", [block("Seat", (0.27, 1.62, 0.08), (0, 0.20, 0.76)), tube("Beam", (0, -0.52, 0.69), (0, 0.92, 0.69), 0.03),
                                              *[tube("Leg", (0, y, 0.69), (0, y, 0.03), 0.032) for y in (-0.30, 0.80)], *[tube("Foot", (-0.27, y, 0.026), (0.27, y, 0.026), 0.026) for y in (-0.30, 0.80)]])
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        body.trunk(gaze=62 if level else 40)
        if level:
            for side in "lr":
                leg_by(P, side, Vector((SX[side] * 0.03, 1, -0.02)), Vector((SX[side] * 0.03, 1, -0.02)), 55)
        else:
            body.toes()
        out = {}
        for side in "lr":
            x, a = SX[side], P.head(f"upperarm_{side}")
            low, high = a + Vector((x * 0.015, -0.02, -0.602)), a + Vector((x * 0.085, 0.0, 0)) - 0.17 * body.long + Vector((0, 0, -0.235))
            at = low.lerp(high, s) + Vector((x * 0.02, 0, 0)) * kit.math.sin(kit.math.pi * s)
            along = (kit.FORWARD if level else mixv((0, -1, 0.0), (0, -1, 0.45), s)).normalized()
            P.hold(side, at, along, mixv((x * 0.4, 0.8, -0.2), (x * 0.25, 0.7, 1), s), blade=(0, mix(10, -13, s)))
            out[gear[side]] = kit.bar_matrix(at, along)
        return out

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), WORK, HELP, P=P, held=kit.each_held(gear), static=[still], planted=() if level else ("ball_l", "ball_r"), slack=0.006,
                    camera=Vector((-3.0, -2.6, 0.95)), soft={"BackPad": 0.05, "Seat": 0.05}, allow=[("upperarm", "torso"), ("leg", "torso")])


def tbar(ctx):
    """Standing over a bar whose far end lies in a corner on the floor: the plates' end comes up to the belly."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    root, tube = Vector((0, 1.18, 0.035)), equipment.tube
    spot, under = 1.42, 0.060  # the hands' place along the bar from the corner, and how far the handles hang under it
    shafts = {s: tube("Shaft", (SX[s] * 0.062, -spot - 0.06, -under), (SX[s] * 0.062, -spot + 0.06, -under), equipment.BAR_RADIUS, "iron") for s in "lr"}
    bar = equipment.group("Bar", [tube("Rod", (0, 0, 0), (0, -2.04, 0), 0.0145, "iron"), *shafts.values(), equipment.ball("Corner", 0.032, (0, 0, 0), "iron"),
                                  *[tube("Link", (SX[s] * 0.062, -spot - 0.075, -under), (0, -spot - 0.085, 0), 0.008, "iron") for s in "lr"],
                                  tube("Sleeve", (0, -1.75, 0), (0, -2.06, 0), 0.024, "iron"), tube("Collar", (0, -1.73, 0), (0, -1.76, 0), 0.04, "iron"),
                                  *[tube(f"Plate{i}", (0, -y, 0), (0, -y - 0.045, 0), 0.112, "rubber", 96) for i, y in enumerate((1.77, 1.82, 1.87))]])  # small plates: room for the chest
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    corner = equipment.group("Corner", [equipment.block("Base", (0.22, 0.20, 0.02), (0, root.y, 0.01), "steel", 0.004)])
    touch = (0, shape.front(1.235, 0.10) - 0.0145, 1.235)

    def pose(P, s):
        def place(back):
            stance(P, back, 60, 42, width=0.21, toes=14)
            sh = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            belly = kit.on_body(P, "spine_01", touch)
            def bar_at(rise):  # the bar's own circle, by its lift from the floor
                m = kit.Matrix.Translation(root) @ kit.Matrix.Rotation(-rise, 4, "X")
                return m, m @ Vector((0, -spot, -under))
            lo, hi = 0.0, 0.6  # the arms straight at the bottom
            for _ in range(24):
                mid = (lo + hi) / 2
                far = (bar_at(mid)[1] - sh).length
                lo, hi = (mid, hi) if far > 0.605 else (lo, mid)
            low, lo, hi = lo, lo, 0.8
            for _ in range(24):  # the bar itself, over the handles, meets the belly at the top
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if bar_at(mid)[1].z + under < belly.z - 0.012 else (lo, mid)
            m, _ = bar_at(mix(low, lo, s))
            out = {bar: m}
            for side in "lr":
                at, along = m @ Vector((SX[side] * 0.062, -spot, -under)), m.to_3x3() @ kit.FORWARD
                P.hold(side, at, along, mixv((SX[side] * 0.7, 0.8, 0), (SX[side] * 1.0, 0.6, 0.55), s), blade=(mix(-2, 0, s), mix(12, -12, s)))
                out[grips[side]] = kit.bar_matrix(at, along)
            return out, [(40, m @ Vector((0, -1.84, 0)))]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), WORK, HELP, P=P, held=[kit.Held(s, shafts[s], grips[s]) for s in "lr"], static=[corner], camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(40, d[bar] @ Vector((0, -1.84, 0)))])


def build(entry, ctx):
    more = {"row.underhand.barbell": lambda c: barbell(c, lean=48, under=True, half=0.25, top=(-0.215, 1.07)), "row.tbar.barbell": tbar, "row.chestrow.dumbbell": on_chest,
            "row.pendlay.barbell": pendlay}.get(entry["key"])
    if more:
        return more(ctx)
    key = entry["key"]
    if key in ("row.base.dumbbell", "row.base.kettlebell"):
        return one_arm(ctx, key.rsplit(".", 1)[1])
    if key == "row.base.barbell":
        return barbell(ctx)
    if key == "row.base.band":
        return band(ctx)
    raise NotImplementedError(f"{key}: not made yet")
