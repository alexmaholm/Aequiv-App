"""Lateral raises: straight, softly bent arms rise to shoulder height, a little in front of the body."""
import equipment
import kit
from kit import FORWARD, mix, swing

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


def one_cable(ctx, side="r"):
    """One arm lifts the handle out to the side; the cable comes from a low pulley on the other side, across the front."""
    import hands
    from cables import Line
    from kit import SX, Vector
    from motions.lunge import arms_down
    P = kit.Poser(ctx.rig)
    x = SX[side]
    hands.use(P, "loose", sides="l" if side == "r" else "r")
    line = Line((-x * 0.95, -0.24), 0.16)
    grip = equipment.handle()

    def pose(P, s):
        kit.stand(P)
        arms_down(P, sides="l" if side == "r" else "r")
        u, v = Vector((x * 0.02, -0.46, -1)).normalized(), swing(88, 16, side)
        d = u.slerp(v, s)
        fore = (d + 0.10 * FORWARD + Vector((0, 0, -0.02))).normalized()
        to = lambda at: (line.exit - at).normalized()
        a = P.head(f"upperarm_{side}")
        c = to(a + 0.58 * d)
        thumb = (FORWARD - FORWARD.dot(c) * c).normalized()
        m = P.carry(side, d, fore, thumb, blade=(kit.follow_blade(mix(12, 88, s)), mix(3, 0, s)), square=False)
        g = line.frame(m.translation, thumb)
        return {grip: g, **line.lay(g, 0.11)}

    return kit.make(ctx, pose, kit.reps(), [f"shoulders@{side}"], [f"traps@{side}"], P=P, held=[kit.Held(side, equipment.parts(grip)[0], grip)],
                    static=line.static(), allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "lateral.base.cable":
        return one_cable(ctx)
    if entry["key"] == "lateral.seatedlateral.dumbbell":
        return raise_(ctx, seat=True)
    if entry["key"] == "lateral.base.dumbbell":
        return raise_(ctx)
    if entry["key"] == "lateral.ylift.dumbbell":
        return raise_(ctx, high=138, plane=38)
    raise NotImplementedError(f"{entry['key']}: not made yet")
