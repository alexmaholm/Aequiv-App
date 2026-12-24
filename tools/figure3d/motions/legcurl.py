"""Lying leg curl: face down on the bench, the heels pull a padded roller up towards the seat."""
import equipment
import kit
from kit import SX, Vector, mix
from machines import SIDE, grips, leg_by, lever, sagittal, turned

TOP = 0.62


def floor_band(ctx):
    """Face down on the floor, a band from each ankle to a post behind the feet."""
    import bands
    import hands
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    state = {"hip": 0.17, "leg": 0.0, "arm": 0.05}

    def lie(s):
        P.reset()
        P.hips((0, 0, state["hip"]), pitch=90)
        P.spine(3, neck=-16)
        for side in "lr":
            x = SX[side]
            leg_by(P, side, Vector((x * 0.02, 1, -state["leg"])), sagittal(mix(-91, -188, s)), point=mix(58, 14, s))
            a = P.head(f"upperarm_{side}")
            kit.palm(P, side, Vector((x * 0.235, a.y - 0.215, wrist)), Vector((x, 0.3, 0.1)), -8, blade=(10, 6))

    for _ in range(4):
        lie(0)
        state["hip"] -= skin.low("spine", "pelvis", "thigh") - 0.0025
        lie(0)
        state["leg"] += (skin.low("foot", "ball", "calf") - 0.001) / (P.length["thigh_l"] + 0.35)

    rings, tubes, out, ends = {}, {}, {}, {}
    for side in "lr":
        x = SX[side]
        m = P.M[f"calf_{side}"]
        rings[side] = bands.Wrap(P, skin, f"calf_{side}", bands.down(P, f"calf_{side}", P.length["calf_l"] - 0.045), m.to_3x3().col[1],
                                 [f"calf_{side}", f"foot_{side}"], high=0.035)
        out[side] = max(range(len(rings[side].line)), key=lambda i: rings[side].line[i].x * x)
        tubes[side] = equipment.cable(f"Band_{side}", bands.THICK, "band")
        ends[side] = Vector((x * 0.24, 1.75, 0.10))

    def pose(P, s):
        lie(s)
        placed = {}
        for side in "lr":
            here, *_ = rings[side].lay()
            placed |= {**here, tubes[side]: kit.stretch(here[rings[side].root] @ rings[side].line[out[side]], ends[side])}
        return placed

    return kit.make(ctx, pose, kit.reps(1.1, 0.35), ["hams"], ["calves"], P=P, static=[bands.frame(0.24, 1.75, 0.62)], planted=("hand_l", "hand_r"),
                    slack=0.006, camera=Vector((-3.0, -2.4, 1.5)), soft={"Wrap": 0.008, "Band": 0.006}, allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso"), ("hand", "torso")])


def build(entry, ctx):
    if entry["key"] == "legcurl.base.band":
        return floor_band(ctx)
    one = entry["key"] == "legcurl.oneleg.none"  # the other leg rests
    if not one and entry["key"] != "legcurl.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    fit = [TOP + 0.12, 90.0]
    works = {"l": 0 if one else 1, "r": 1}
    low, high = -97.0, -196.0  # the shins: all but straight behind, then up past upright

    def trunk():
        P.reset()
        P.hips((0, 0, fit[0]), pitch=fit[1])
        P.gaze(66)

    def legs(s):
        for side in "lr":
            knee = leg_by(P, side, Vector((SX[side] * 0.03, 1, -0.01)), sagittal(mix(low, high, s * works[side])), point=mix(20, 0, s * works[side]))
        return Vector((0, knee.y, knee.z))

    for _ in range(4):  # lie on the pad with the thighs, the hips and the chest
        trunk()
        legs(0)
        for side in "lr":
            P.limb("arm", side, P.head(f"upperarm_{side}") + Vector((SX[side] * 0.3, 0, 0.35)), Vector((SX[side], 0, 0)))
        pts = skin.points("spine", "clavicle", "pelvis", "thigh")
        chest = min(p.z for p in pts if p.y < -0.25)
        front = min(p.z for p in pts if -0.05 < p.y < 0.40)
        fit[0] += TOP - 0.012 - front
        fit[1] -= kit.math.degrees(kit.math.atan2(front - chest, 0.45)) * 0.8
    trunk()
    knee = legs(0)
    along, square = sagittal(low), sagittal(low - 90)
    reach = 0.375
    calf = max((p - knee).dot(square) for p in skin.points("calf", "foot") if abs((p - knee).dot(along) - reach) < 0.05)
    swing = lever(reach, -(calf + 0.0485))  # behind the shin
    start, end = P.head("upperarm_l").y - 0.10, knee.y - 0.085
    handle = Vector((0.21, start - 0.045, TOP - 0.20))
    meshes, held, hold = grips(P, handle, (-1, 0, 0), (0.5, 1, 0.1))  # the elbows back along the bench: out to the sides they break the wrists
    frame = equipment.group("Machine", [
        equipment.block("Seat", (0.34, end - start, 0.09), (0, (end + start) / 2, TOP - 0.045)),
        equipment.tube("Beam", (0, start + 0.05, TOP - 0.12), (0, end - 0.02, TOP - 0.12), 0.03),
        *[equipment.tube("Leg", (0, y, TOP - 0.12), (0, y, 0.03), 0.03) for y in (start + 0.12, end - 0.10)],
        *[equipment.tube("Foot", (-0.27, y, 0.026), (0.27, y, 0.026), 0.026) for y in (start + 0.12, end - 0.10)],
        equipment.tube("Beam", (0, start + 0.12, 0.026), (0, end - 0.10, 0.026), 0.024),
        *[equipment.tube("Bracket", (x, knee.y, knee.z), (x, end - 0.10, TOP - 0.12), 0.017) for x in (-0.25, 0.25)],
        equipment.tube("Cross", (-0.25, end - 0.10, TOP - 0.12), (0.25, end - 0.10, TOP - 0.12), 0.02),
        equipment.tube("HandleBar", (-0.21, handle.y, handle.z), (0.21, handle.y, handle.z), 0.0145, "iron"),
        equipment.tube("Bracket", (0, handle.y, handle.z), (0, start + 0.12, TOP - 0.12), 0.02), *meshes])

    def pose(P, s):
        trunk()
        at = legs(s)
        hold(blade=(0, 6))
        return {swing: turned(at, mix(low, high, s))}

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["hams@r" if one else "hams"], ["calves@r" if one else "calves"], P=P, held=held, static=[frame], planted=(),
                    camera=Vector((-3.1, -2.2, 1.5)), soft={"Seat": 0.045, "Roller": 0.008}, allow=[("upperarm", "torso"), ("leg", "torso")])
