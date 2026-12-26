"""Cable flyes between two towers: wide arms with soft elbows sweep together in front of the body."""
import equipment
import kit
from cables import Line
from kit import SX, Vector, mix

HANDLE, LONGER = 0.11, 0.045  # from the grip to the hook; straps that reach past the wrist, for a band that runs along the arm


def sweep(ctx, pulley, wide, close, lean, muscles, helping, tower=-0.15, up=(0, -0.75, 0.65), tilt=0, square=True, band=False, top=0.35):
    """`wide` and `close` are the left hand's places, from the shoulder joint; `up` is roughly where its thumb points.
    Not `square` to the arm: as near `up` as the cable lets it, for a cable that runs on in line with the arm."""
    P = kit.Poser(ctx.rig)
    if band:
        import bands
        still = [bands.frame(1.05, tower, pulley + 0.08)]
        lines = {s: Line(exit_=(SX[s] * 1.05, tower, pulley), cable=equipment.cable(f"Band_{s}", bands.THICK, "band")) for s in "lr"}
    else:
        lines = {s: Line((SX[s] * 1.12, tower), pulley, name=f"Tower_{s}") for s in "lr"}
        still = [t for s in "lr" for t in lines[s].static()]
    longer = LONGER if band else 0.0
    grips = {s: equipment.handle(f"Handle_{s}", longer=longer) for s in "lr"}

    def pose(P, s):
        kit.lower(P, 1.03, 0.07, lean, 0.15, 12, gaze=lean * 0.6)
        out = {}
        for side in "lr":
            x = SX[side]
            a = P.head(f"upperarm_{side}")
            # an arc about the shoulder, not a straight line
            u, v = Vector(wide), Vector(close)
            w = u.normalized().slerp(v.normalized(), s) * mix(u.length, v.length, s)
            at = a + Vector((x * w.x, w.y, w.z))
            c = (lines[side].exit - at).normalized()
            want = Vector((x * up[0], up[1], up[2]))
            pole = Vector((x * 0.6, 0.7, -0.8))
            # square to the cable, and to the arm: the wrist runs between the straps
            turn = lambda arm: (lambda t: t if t.dot(want) > 0 else -t)((c.cross(arm) if square else want - want.dot(c) * c).normalized())
            thumb = turn(at - a)
            if band:  # it runs on close to the forearm: square to that, once the elbow has its place
                before = {n: m.copy() for n, m in P.M.items()}
                P.hold(side, at, thumb, pole, tilt=tilt)
                thumb = turn(P.head(f"hand_{side}") - P.head(f"lowerarm_{side}"))
                P.M.update(before)
            P.hold(side, at, thumb, pole, tilt=tilt)
            m = lines[side].frame(at, thumb)
            out[grips[side]] = m
            out.update(lines[side].lay(m, HANDLE + longer))
        return out

    held = [kit.Held(s, equipment.parts(grips[s])[0], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.15, top), muscles, helping, P=P, held=held, static=still,
                    allow=[("upperarm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "crossover.base.cable":
        return sweep(ctx, 1.98, (0.598, 0.02, 0.073), (-0.134, -0.457, -0.37), 14, ["chest"], ["delt_front"], top=1.0)
    if key == "crossover.base.band":
        return sweep(ctx, 1.52, (0.585, 0.03, -0.03), (-0.125, -0.555, -0.09), 10, ["chest"], ["delt_front"], tower=0.36, band=True)
    if key == "crossover.crossoverlow.cable":
        return sweep(ctx, 0.16, (0.427, -0.052, -0.396), (-0.13, -0.59, 0.02), 6, ["chest"], ["delt_front"], tower=0.14, up=(0.8, 0, 0.6), tilt=12, square=False)  # a step in front of the towers
    raise NotImplementedError(f"{key}: not made yet")
