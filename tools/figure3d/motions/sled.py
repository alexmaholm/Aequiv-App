"""Sled work: pushed ahead with straight arms in short hard steps, and dragged along walking backwards."""
import equipment
import keys
import kit
from cables import Line
from kit import FORWARD, SX, UP, Vector
from machines import SIDE
from motions.burpee import soles


def sled(y, poles=0.0, half=0.27):
    """Two runners with a loaded pin, the near end at `y`; with `poles` metres of uprights to push at."""
    tube, block = equipment.tube, equipment.block
    far, mid = y - 0.86, y - 0.45
    meshes = [m for x in (half, -half) for m in (block("Runner", (0.07, 0.92, 0.035), (x, mid, 0.018), "steel", 0.008), tube("Side", (x, y + 0.01, 0.10), (x, far, 0.10), 0.024),
              tube("Stay", (x, y + 0.01, 0.10), (x, y + 0.01, 0.03), 0.022), tube("Stay", (x, far, 0.10), (x, far, 0.03), 0.022))]
    meshes += [tube("Cross", (-half, d, 0.10), (half, d, 0.10), 0.024) for d in (y - 0.06, mid, far)]
    meshes += [tube("Pin", (0, mid, 0.08), (0, mid, 0.42), 0.025, "iron"), *[tube(f"Plate{i}", (0, mid, z), (0, mid, z + 0.048), 0.215, "rubber", 96) for i, z in enumerate((0.13, 0.183, 0.236))]]
    if poles:
        meshes += [m for x in (half, -half) for m in (tube("Shaft", (x, y - 0.03, 0.10), (x, y - 0.03, poles), equipment.BAR_RADIUS + 0.003, "iron"), equipment.ball("Cap", 0.0182, (x, y - 0.03, poles), "iron"))]
    return equipment.group("Sled", meshes)


def strides(table):
    """The same steps for both feet, half a round apart."""
    one = keys.tracks(table)
    return lambda side, t: one((t + (0.5 if side == "l" else 0.0)) % 1.0)


def push(ctx):
    P = kit.Poser(ctx.rig)
    sole = soles(ctx, P, 0.105)
    foot = strides({"y": {0.0: 0.115, 0.145: 0.275, 0.29: 0.435, 0.435: 0.595, 0.58: 0.755, 0.66: 0.775, 0.78: 0.44, 0.90: 0.045, 0.95: 0.055}, "up": {0.0: 0.0, 0.58: 0.0, 0.68: 0.065, 0.80: 0.115, 0.92: 0.045},
                    "tip": {0.0: 24, 0.30: 24, 0.58: 50, 0.68: 60, 0.86: 20, 0.95: 22}})
    lift = keys.tracks({"z": {0.04: 0.845, 0.29: 0.862, 0.54: 0.845, 0.79: 0.862}, "x": {0.04: 0.0, 0.29: -0.016, 0.54: 0.0, 0.79: 0.016}, "yaw": {0.04: -3.5, 0.54: 3.5}}, smooth=("z", "x", "yaw"))
    grip = Vector((0.27, -0.915, 1.02))
    gear = sled(grip.y + 0.03, poles=1.20)
    grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}

    def pose(P, t):
        v = lift(t)
        P.reset()
        keys.body(P, (v["x"], 0.0, v["z"]), pitch=52, yaw=v["yaw"], flex=2, twist=-v["yaw"], gaze=38)
        for side in "lr":
            f = foot(side, t)
            keys.step(P, side, 0.105, f["y"], max(0.0, f["up"]) + sole(f["tip"]), f["tip"], 5, knee=(0.10, -1, -0.1))
        out = {}
        for side in "lr":
            at = Vector((SX[side] * grip.x, grip.y, grip.z))
            P.hold(side, at, UP, Vector((SX[side], 0.1, -0.6)), blade=(4, 10))
            out[grips[side]] = kit.bar_matrix(at, UP)
        return out

    shafts = [ob for ob in equipment.parts(gear) if ob.name.startswith("Shaft")]
    return kit.make(ctx, pose, kit.cycle(1.0), ["quads", "glutes"], ["calves", "hams", "core"], P=P, held=[kit.Held(s, shafts[i], grips[s]) for i, s in enumerate("lr")], static=[gear], planted=(), camera=SIDE,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")], jerk=keys.FLING, flies=True)


def pull(ctx):
    P = kit.Poser(ctx.rig)
    foot = strides({"y": {0.0: 0.10, 0.145: -0.03, 0.29: -0.16, 0.435: -0.29, 0.58: -0.42, 0.66: -0.40, 0.78: -0.14, 0.90: 0.135, 0.95: 0.135}, "up": {0.0: 0.0, 0.58: 0.0, 0.67: 0.045, 0.80: 0.065, 0.92: 0.030},
                    "tip": {0.0: 26, 0.16: 5, 0.28: 0, 0.42: 0, 0.58: -14, 0.68: -8, 0.84: 26, 0.95: 32}})
    lift = keys.tracks({"z": {0.04: 0.846, 0.29: 0.858, 0.54: 0.846, 0.79: 0.858}, "x": {0.10: 0.018, 0.60: -0.018}, "yaw": {0.04: 3, 0.54: -3}}, smooth=("z", "x", "yaw"))
    gear = sled(-1.22)
    lines = {s: Line(exit_=(SX[s] * 0.16, -1.265, 0.128), cable=equipment.cable(f"Strap_{s}", 0.008, "band")) for s in "lr"}
    handles = {s: equipment.handle(f"Handle_{s}") for s in "lr"}

    def pose(P, t):
        v = lift(t)
        P.reset()
        keys.body(P, (v["x"], 0.175, v["z"]), pitch=1, yaw=v["yaw"], flex=6, twist=-v["yaw"], gaze=12)
        for side in "lr":
            f = foot(side, t)
            keys.step(P, side, 0.115, f["y"], max(0.0, f["up"]), f["tip"], 7, knee=(0.14, -1, 0.1))
        out = {}
        for side in "lr":
            a = P.head(f"upperarm_{side}")
            at = a + 0.588 * Vector((-SX[side] * 0.03, -0.80, -0.62)).normalized()
            thumb = Vector((-SX[side], 0, 0))
            m = lines[side].frame(at, thumb)
            P.hold(side, at, thumb, Vector((SX[side] * 0.8, 0.3, -0.5)), blade=(0, 8))
            out.update({handles[side]: m, **lines[side].lay(m, 0.11)})
        return out

    return kit.make(ctx, pose, kit.cycle(1.15), ["quads"], ["glutes", "back", "calves"], P=P, held=kit.each_held(handles), static=[gear], planted=(), camera=SIDE,
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")], jerk=keys.FLING, flies=True)


def build(entry, ctx):
    if entry["key"] == "sled.base.none":
        return push(ctx)
    if entry["key"] == "sled.sledpull.none":
        return pull(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
