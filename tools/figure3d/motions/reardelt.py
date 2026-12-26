"""Reverse flyes: bent over with a flat back, the softly bent arms open out to the sides."""
import equipment
import kit
from kit import FORWARD, LEFT, SX, Vector, mix

CAMERA = Vector((-2.6, -3.2, 1.3))


def bent(ctx, lean=66):
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        def place(back):
            kit.knee_bend(P, back, lean, 26, 0.14, 10, gaze=0.55 * lean)
            out = {}
            a = mix(4, 84, s)
            for side in "lr":
                x = SX[side]
                upper = Vector((x * kit.math.sin(kit.rad(a)), -0.10, -kit.math.cos(kit.rad(a))))
                b = a - 14
                fore = Vector((x * kit.math.sin(kit.rad(b)), -0.16, -kit.math.cos(kit.rad(b))))
                out[gear[side]] = P.carry(side, upper, fore, FORWARD, blade=(0, mix(14, -12, s)))
            return out, [(8, m.translation) for m in out.values()]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.1), ["delt_rear", "upper_back"], ["traps"], held=kit.each_held(gear), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def pull_apart(ctx):
    """The band between two fists at shoulder height: long arms open until it meets the chest."""
    from bands import THICK
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    grips = {s: equipment.group(f"End_{s}", [equipment.cylinder("Shaft", equipment.BAR_RADIUS, 0.12, 0, "band")]) for s in "lr"}
    band = equipment.cable("Band", THICK, "band")
    chest = shape.front(1.42, 0.12) - THICK - 0.004

    def pose(P, s):
        kit.stand(P)
        a = P.head("upperarm_l")
        turn = kit.rad(mix(3, 79, s))  # the arm, from straight ahead to straight out
        at = Vector((a.x, a.y, 1.42)) + mix(0.590, 0.585, s) * Vector((kit.math.sin(turn), -kit.math.cos(turn), 0))
        thumb = -Vector((kit.math.cos(turn), kit.math.sin(turn), 0))  # square to the arm: from inward to ahead
        at.y += min(0, chest - (at + 0.055 * thumb).y)
        out = {}
        for side in "lr":
            x = SX[side]
            here = Vector((x * at.x, at.y, at.z))
            along = Vector((x * thumb.x, thumb.y, 0))
            P.hold(side, here, along, Vector((x, 0.55, mix(-0.9, -0.35, s))), blade=(0, mix(9, -12, s)))
            out[grips[side]] = kit.bar_matrix(here, along)
        inner = at + 0.055 * thumb
        out[band] = kit.stretch(inner, Vector((-inner.x, inner.y, inner.z)))
        return out

    return kit.make(ctx, pose, kit.reps(1.0, 0.4), ["delt_rear", "upper_back"], ["traps", "delt_side"], P=P, held=kit.each_held(grips), camera=Vector((-2.5, -3.3, 0.7)),
                    allow=[("upperarm", "torso")])


def on_bench(ctx, angle=38):
    """Chest down on a slanting bench, the weights out to the sides."""
    from floorwork import Prone
    body = Prone(ctx, angle, height=0.46)
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        body.trunk(gaze=42)
        body.toes()
        out, a = {}, mix(3, 84, s)
        for side in "lr":
            x = SX[side]
            go = lambda deg, ahead: Vector((x * kit.math.sin(kit.rad(deg)), -ahead, -kit.math.cos(kit.rad(deg))))
            out[gear[side]] = P.carry(side, go(a, 0.06), go(a - 14, 0.12), FORWARD, blade=(0, mix(14, -12, s)))
        return out

    return kit.make(ctx, pose, kit.reps(1.1), ["delt_rear", "upper_back"], ["traps"], P=body.P, held=kit.each_held(gear), static=[body.gear], planted=("ball_l", "ball_r"), slack=0.006,
                    camera=Vector((-3.0, -2.6, 0.95)), soft={"BackPad": 0.05, "Seat": 0.05}, allow=[("upperarm", "torso"), ("leg", "torso")])


def crossed(ctx, cuff=False):
    """The cables crossed in front, from pulleys over head height so that each passes above the other arm, the arms drawn out
    and back; `cuff`: fastened round the wrists instead of held."""
    from cables import Line
    P = kit.Poser(ctx.rig)
    lines = {s: Line((-SX[s] * 1.25, -0.50), 2.02 + 0.025 * SX[s], name=f"Tower_{s}") for s in "lr"}  # one a little higher: the cables pass each other
    if cuff:
        import bands
        import hands
        hands.use(P, "loose")
        skin = kit.Skin(ctx, P)
        cuffs = {s: bands.Wrap(P, skin, f"lowerarm_{s}", bands.down(P, f"lowerarm_{s}", P.length[f"lowerarm_{s}"] - 0.030), P.M[f"lowerarm_{s}"].to_3x3().col[1], [f"lowerarm_{s}", f"hand_{s}"], high=0.045, name="Cuff") for s in "lr"}
        rings = {s: equipment.group(f"Ring_{s}", [equipment.ball("Ring", 0.012, (0, 0, 0), "iron")]) for s in "lr"}
    else:
        grips = {s: equipment.handle(f"Handle_{s}") for s in "lr"}

    def pose(P, s):
        kit.stand(P)
        out, turn = {}, kit.rad(mix(-9, 80, s))
        for side in "lr":
            x, line = SX[side], lines[side]
            a = P.head(f"upperarm_{side}")
            d = Vector((x * kit.math.sin(turn), -kit.math.cos(turn), mix(0.03, -0.02, s))).normalized()
            pole, blade = Vector((x * 0.3, 0.4, -0.9)), (0, mix(12, -13, s))
            if cuff:
                P.arm(side, a + 0.515 * d, pole, blade=blade)
                P.hand(side, d, Vector((-x * kit.math.cos(turn), -kit.math.sin(turn), 0)))
                here, *_ = cuffs[side].lay()
                mid = P.head(f"hand_{side}") - 0.030 * (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
                fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
                pull = line.exit - mid
                ring = mid + 0.054 * (pull - pull.dot(fore) * fore).normalized()
                out |= {**here, rings[side]: kit.Matrix.Translation(ring), line.cable: kit.stretch(line.exit, ring)}
                continue
            at = a + 0.592 * d
            pull = (line.exit - at).normalized()
            thumb = (kit.UP - kit.UP.dot(pull) * pull).normalized()
            P.hold(side, at, thumb, pole, blade=blade)
            out[grips[side]] = g = line.frame(at, thumb)
            out |= line.lay(g, 0.11)
        return out

    held = [] if cuff else [kit.Held(s, equipment.parts(grips[s])[0], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["delt_rear", "upper_back"], ["traps", "delt_side"], P=P, held=held, static=[t for s in "lr" for t in lines[s].static()],
                    camera=Vector((-2.0, -3.6, 0.6)), soft={"Cuff": 0.008}, allow=[("upperarm", "torso")])


def build(entry, ctx):
    if entry["key"] == "reardelt.benchrevfly.dumbbell":
        return on_bench(ctx)
    if entry["key"] == "reardelt.cuffly.cable":
        return crossed(ctx, cuff=True)
    if entry["key"] == "revfly.base.cable":
        return crossed(ctx)
    if entry["key"] == "reardelt.bentrevfly.dumbbell":
        return bent(ctx)
    if entry["key"] == "reardelt.bandpullapart.band":
        return pull_apart(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
