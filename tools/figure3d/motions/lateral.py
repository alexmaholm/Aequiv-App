"""Lateral raises: straight, softly bent arms rise to shoulder height, a little in front of the body."""
import equipment
import kit
from kit import FORWARD, SX, Vector, mix, swing

PLANE = 14  # degrees in front of straight out: the shoulder blade's own plane


def raise_(ctx, low=13, high=88, plane=PLANE, muscles=("shoulders",), secondary=("traps",), seat=False):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    if seat:
        from cables import SEAT, Seated
        sit = Seated(ctx, top=0.46, feet=-0.43)
        bench = equipment.bench(height=0.46, seat=0.44, back=0.30, hinge=0.12)
        P, how = sit.P, dict(static=[bench], soft=SEAT)
    else:
        P, how = kit.Poser(ctx.rig), {}

    def pose(P, s):
        sit.pose(0) if seat else kit.stand(P)
        out = {}
        a = mix(low, high, s)
        for side in "lr":
            up = kit.follow_blade(a)
            out[gear[side]] = P.carry(side, swing(a, plane, side), swing(a - 2, plane + 13, side), FORWARD, blade=(up, 0))
        return out

    return kit.make(ctx, pose, kit.reps(), muscles, secondary, P=P, held=kit.each_held(gear),
                    allow=[("upperarm", "torso")], **how)


def one_cable(ctx, side="r", behind=False):
    """One arm lifts the handle out to the side; the cable comes from a low pulley on the other side, across the front or `behind` the back."""
    import hands
    from cables import Line
    from motions.lunge import arms_down
    P = kit.Poser(ctx.rig)
    x = SX[side]
    hands.use(P, "loose", sides="l" if side == "r" else "r")
    line = Line((-x * 0.95, 0.52 if behind else -0.24), 0.16)
    grip = equipment.handle()

    def pose(P, s):
        kit.stand(P)
        arms_down(P, sides="l" if side == "r" else "r")
        u, v = Vector((x * 0.10, 0.44, -1) if behind else (x * 0.02, -0.56, -1)).normalized(), swing(88, 3 if behind else 16, side)
        d = u.slerp(v, s)
        fore = (d + mix(0.22 if behind else 0.10, 0.10, s) * FORWARD + Vector((0, 0, -0.02))).normalized()
        to = lambda at: (line.exit - at).normalized()
        a = P.head(f"upperarm_{side}")
        c = to(a + 0.58 * d)
        thumb = (FORWARD - FORWARD.dot(c) * c).normalized()
        m = P.carry(side, d, fore, thumb, blade=(kit.follow_blade(mix(12, 88, s)), mix(3, 0, s)), square=False)
        g = line.frame(m.translation, thumb)
        return {grip: g, **line.lay(g, 0.11)}

    return kit.make(ctx, pose, kit.reps(), [f"shoulders@{side}"], [f"traps@{side}"], P=P, held=[kit.Held(side, equipment.parts(grip)[0], grip)],
                    static=line.static(), allow=[("upperarm", "torso")])


def y_cables(ctx):
    """The handles crossed from two low pulleys, up into a Y."""
    from cables import Line
    P = kit.Poser(ctx.rig)
    lines = {s: Line((-SX[s] * 1.12, -0.42 - 0.04 * SX[s]), 0.16, name=f"Tower_{s}") for s in "lr"}  # one a little ahead: the cables pass each other
    grips = {s: equipment.handle(f"Handle_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out, a = {}, mix(10, 138, s)
        for side in "lr":
            x, line = SX[side], lines[side]
            d = swing(a, mix(62, 38, s), side)
            here = P.head(f"upperarm_{side}") + 0.60 * d
            pull = (line.exit - here).normalized()
            thumb = (FORWARD + Vector((0, 0, 0.8 * s)))
            thumb = (thumb - thumb.dot(pull) * pull).normalized()
            m = P.carry(side, d, swing(a + 6, mix(62, 38, s) + 8, side), thumb, blade=(kit.follow_blade(a), 0), square=False)
            out[grips[side]] = g = line.frame(m.translation, thumb)
            out |= line.lay(g, 0.11)
        return out

    return kit.make(ctx, pose, kit.reps(), ["shoulders"], ["traps", "upper_back"], P=P, held=[kit.Held(s, equipment.parts(grips[s])[0], grips[s]) for s in "lr"],
                    static=[t for s in "lr" for t in lines[s].static()], allow=[("upperarm", "torso")])


def machine(ctx):
    """Seated, the elbows bent square: pads on the outside of the upper arms, on levers that turn with the shoulders."""
    from machines import SOFT, Chair, Ride
    chair = Chair(ctx, top=0.46, lean=4, tall=0.56)
    P, tube = chair.P, equipment.tube
    grips, rides, still = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}, {}, []

    def arms(a, lift):
        out = {}
        for side in "lr":
            upper = Vector((SX[side] * kit.math.sin(kit.rad(a)), 0, -kit.math.cos(kit.rad(a))))
            out[grips[side]] = P.carry(side, upper, FORWARD, -upper, blade=(lift, 0))
        return out

    chair.pose()
    here = arms(0, 0)
    for side in "lr":
        x, a = SX[side], P.head(f"upperarm_{side}")
        skin = max(p.x * x for p in chair.skin.points(f"upperarm_{side}", f"lowerarm_{side}") if 0.12 < a.z - p.z < 0.26 and p.y > a.y - 0.05)
        out, fist = x * (skin + 0.028), here[grips[side]].translation
        axle, low = Vector((a.x, chair.post, a.z)), a.z - 0.19
        rides[side] = Ride(P, f"upperarm_{side}", [equipment.block("Pad", (0.055, 0.13, 0.17), (out, a.y - 0.01, low)), tube("Rod", (out + x * 0.035, a.y + 0.05, low), (out + x * 0.035, fist.y, low), 0.011),
                                                   tube("Rod", (out + x * 0.035, fist.y, low), (fist.x, fist.y, fist.z + 0.07), 0.011), tube("Shaft", (fist.x, fist.y, fist.z - 0.055), (fist.x, fist.y, fist.z + 0.07), equipment.BAR_RADIUS, "iron")],
                           [(axle, (out + x * 0.035, a.y + 0.05, low), 0.018)], name=f"Lever_{side}")
        still += [tube("Axle", axle - Vector((0, 0.03, 0)), axle + Vector((0, 0.03, 0)), 0.042, "iron"), tube("Beam", axle, (0, chair.post, axle.z), 0.026)]
    still = equipment.group("Machine", [*chair.meshes, *still, tube("Post", (0, chair.post, 0.8), (0, chair.post, axle.z + 0.02), 0.032)])

    def pose(P, s):
        chair.pose()
        a = mix(13, 86, s)
        out = arms(a, kit.follow_blade(a))
        for side in "lr":
            out |= rides[side].lay()
        return out

    held = [kit.Held(s, equipment.parts(rides[s].root)[3], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(), ["shoulders"], ["traps"], P=P, held=held, static=[still], soft={**SOFT, "Pad": 0.012}, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    if entry["key"] == "lateral.btblateral.cable":
        return one_cable(ctx, behind=True)
    if entry["key"] == "lateral.cableylift.cable":
        return y_cables(ctx)
    if entry["key"] == "lateral.base.none-machine":
        return machine(ctx)
    if entry["key"] == "lateral.base.cable":
        return one_cable(ctx)
    if entry["key"] == "lateral.seatedlateral.dumbbell":
        return raise_(ctx, seat=True)
    if entry["key"] == "lateral.base.dumbbell":
        return raise_(ctx)
    if entry["key"] == "lateral.ylift.dumbbell":
        return raise_(ctx, high=138, plane=38)
    raise NotImplementedError(f"{entry['key']}: not made yet")
