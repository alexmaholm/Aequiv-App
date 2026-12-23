"""Front raises: the arms rise straight forward to shoulder height."""
import equipment
import kit
from kit import LEFT, SX, UP, Vector, direction, mix


def dumbbells(ctx):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        a = mix(22, 90, s)
        return {gear[side]: P.carry(side, direction(mix(9, 3, s), a, side), direction(mix(9, 1, s), a + 9, side),
                                    -SX[side] * LEFT, blade=(kit.follow_blade(a), mix(0, 6, s))) for side in "lr"}

    return kit.make(ctx, pose, kit.reps(), ["delt_front", "delt_side"], ["chest"], held=kit.each_held(gear),
                    allow=[("upperarm", "torso")])


def barbell(ctx):
    bar = equipment.barbell(plate=0.13, half=0.42)
    half = 0.215

    def pose(P, s):
        kit.stand(P)
        a = kit.rad(mix(19, 88, s))
        shoulder = P.head("upperarm_l")
        r = mix(0.590, 0.620, s) - 0.012 * kit.math.sin(kit.math.pi * s)  # the elbows never lock on the way
        at = Vector((0, shoulder.y - r * kit.math.sin(a) - 0.02, shoulder.z - r * kit.math.cos(a) + mix(0, 0.03, s)))
        return {bar: kit.on_bar(P, at, half, (0.5, 0.6, -0.6))}

    return kit.make(ctx, pose, kit.reps(), ["delt_front", "delt_side"], ["chest"], held=kit.bar_held(bar, half),
                    allow=[("upperarm", "torso")])


def cable(ctx, side="r"):
    """One arm lifts the handle ahead; the cable comes from a low pulley behind, past the outside of the leg."""
    import hands
    from cables import Line
    from motions.lunge import arms_down
    P = kit.Poser(ctx.rig)
    x, other = SX[side], "l" if side == "r" else "r"
    hands.use(P, "loose", sides=other)
    line = Line((x * 0.36, 0.95), 0.16)
    grip = equipment.handle()

    def pose(P, s):
        kit.stand(P)
        arms_down(P, sides=other)
        a = mix(14, 89, s)
        m = P.carry(side, direction(mix(14, 4, s), a, side), direction(mix(13, 2, s), a + 8, side), -x * LEFT, blade=(kit.follow_blade(a), mix(0, 6, s)), square=False)
        g = line.frame(m.translation)
        return {grip: g, **line.lay(g, 0.11)}

    return kit.make(ctx, pose, kit.reps(), [f"delt_front@{side}", f"delt_side@{side}"], [f"chest@{side}"], P=P, held=[kit.Held(side, equipment.parts(grip)[0], grip)],
                    static=line.static(), allow=[("upperarm", "torso")])


def plate(ctx):
    """Both hands on the handles of a weight plate, lifted to the height of the eyes with long arms."""
    disc = equipment.grip_plate()
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        a = mix(32, 97, s)
        shoulder = P.head("upperarm_l")
        at = Vector((0, shoulder.y, shoulder.z)) + mix(0.588, 0.602, s) * direction(0, a)
        along = direction(0, a + mix(104, 90, s))  # hanging, the plate tips a little towards upright
        out = {}
        for side in "lr":
            x = SX[side]
            out[grips[side]] = P.hold(side, at + x * 0.20 * LEFT, along, Vector((x * 0.6, 0.6, -0.5)), blade=(kit.follow_blade(a), mix(0, 6, s)))
        out[disc] = kit.Matrix.Translation(at) @ kit.Matrix((LEFT, along, LEFT.cross(along))).transposed().to_4x4()
        return out

    held = [kit.Held(s, equipment.parts(disc)[0 if s == "l" else 1], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(), ["delt_front", "delt_side"], ["chest"], held=held, allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "front.base.cable":
        return cable(ctx)
    if entry["key"] == "front.base.plate":
        return plate(ctx)
    if entry["key"] == "front.base.dumbbell":
        return dumbbells(ctx)
    if entry["key"] == "front.base.barbell":
        return barbell(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
