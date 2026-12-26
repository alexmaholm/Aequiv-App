"""Standing presses with the pull from behind: the handles go straight ahead from beside the chest."""
import bands
import equipment
import kit
from cables import Line
from kit import SX, Vector, mix, mixv

LONGER = 0.045  # straps that reach past the wrist, for a cable that runs along the forearm
HANDLE = 0.11 + LONGER  # from the grip to the hook


def press(ctx, band):
    P = kit.Poser(ctx.rig)
    if band:
        still = [bands.frame(1.05, 0.50, 1.62)]
        lines = {s: Line(exit_=(SX[s] * 1.05, 0.50, 1.52), cable=equipment.cable(f"Band_{s}", bands.THICK, "band")) for s in "lr"}
    else:
        lines = {s: Line((SX[s] * 1.22, 0.48), 1.55, name=f"Tower_{s}") for s in "lr"}
        still = [t for s in "lr" for t in lines[s].static()]
    grips = {s: equipment.handle(f"Handle_{s}", longer=LONGER) for s in "lr"}

    def pose(P, s):
        kit.lower(P, 1.03, mix(0.05, 0.07, s), 12, 0.16, 12, gaze=8)
        out = {}
        for side in "lr":
            x = SX[side]
            a = P.head(f"upperarm_{side}")
            at = a + mixv((x * 0.135, -0.115, -0.155), (x * -0.055, -0.595, -0.045), s)
            c = (lines[side].exit - at).normalized()
            # square to the cable, and to the forearm: the wrist runs between the straps
            back = [Vector((x * i, j, k)) for i, j, k in ((-0.18, 0.98, 0.12), (0.76, 0.77, -0.61), (0.26, 0.96, -0.10))]  # it swings in halfway
            thumb = x * c.cross(mixv(mixv(back[0], back[1], s), mixv(back[1], back[2], s), s)).normalized()
            P.hold(side, at, thumb, mixv((x * 0.7, 0.8, -0.75), (x * 0.8, 0.3, -0.6), s), tilt=10, blade=(0, mix(-8, 10, s)))
            m = lines[side].frame(at, thumb)
            out |= {grips[side]: m, **lines[side].lay(m, HANDLE)}
        return out

    held = [kit.Held(s, equipment.parts(grips[s])[0], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.1, 0.3), ["chest"], ["triceps", "delt_front"], P=P, held=held, static=still, allow=[("upperarm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key in ("cablepress.base.band", "cablepress.base.cable"):
        return press(ctx, key.endswith("band"))
    raise NotImplementedError(f"{key}: not made yet")
