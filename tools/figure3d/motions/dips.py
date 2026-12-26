"""Dips between parallel bars."""
import equipment
import kit
from kit import BACK, FORWARD, SX, Vector, mix

HEIGHT, WIDE = 1.16, 0.275


def build(entry, ctx):
    if entry["key"] not in ("dips.dips.none", "dips.dips.none-machine"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    meshes, bars = [], {}
    for side in "lr":
        x = SX[side] * WIDE
        bars[side] = equipment.tube("Shaft", (x, -0.38, HEIGHT), (x, 0.48, HEIGHT), equipment.BAR_RADIUS, "iron")
        meshes += [bars[side], equipment.tube("Upright", (x * 1.0, 0.48, 0.02), (x, 0.48, HEIGHT + 0.015), 0.026),
                   equipment.tube("Upright", (x, -0.38, 0.02), (x, -0.38, HEIGHT + 0.015), 0.026),
                   equipment.tube("Foot", (x, -0.52, 0.026), (x, 0.62, 0.026), 0.026)]
    meshes.append(equipment.tube("Foot", (-WIDE, 0.48, 0.30), (WIDE, 0.48, 0.30), 0.022))
    frame = equipment.group("Frame", meshes)
    grips = {s: equipment.group(f"Grip_{s}", [], at=(SX[s] * WIDE, 0.0, HEIGHT)) for s in "lr"}
    for g in grips.values():
        g.rotation_euler = (0, 0, kit.rad(90))

    ride = None

    def pose(P, s):
        lean = mix(4, 24, s)
        P.hips((0, 0, 1.3), pitch=lean)
        a = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, mix(0.0, -0.075, s) - a.y, HEIGHT + mix(0.585, 0.285, s) - a.z)))
        P.gaze(mix(6, 20, s))
        for side in "lr":
            x = SX[side]
            P.hold(side, Vector((x * WIDE, 0, HEIGHT)), FORWARD, Vector((x * mix(0.2, 0.35, s), 1, 0.1)), blade=(mix(0, 27, s), mix(0, 12, s)))
            if ride:
                continue
            t = P.head(f"thigh_{side}")
            hip, bend = kit.rad(mix(8, 2, s) - lean * 0.3), kit.rad(mix(78, 86, s))
            d = lambda g: Vector((x * 0.05, -kit.math.sin(g), -kit.math.cos(g))).normalized()
            knee = t + P.length[f"thigh_{side}"] * d(hip)
            ankle = knee + P.length[f"calf_{side}"] * d(hip - bend)
            P.leg(side, ankle, (knee - t) - (knee - t).project(ankle - t))
            P.foot(side, 4, 35 + kit.math.degrees(bend - hip))
        if ride:
            ride.level()
            return ride.lay()
        return {}

    if entry["key"].endswith("-machine"):
        from machines import Platform
        pose(P, 0.0)
        ride = Platform(P, kit.Skin(ctx, P), 0.06, 0.66, HEIGHT + 0.10)
    held = [kit.Held(s, bars[s], grips[s]) for s in "lr"]
    return kit.make(ctx, pose, kit.reps(1.15, 0.2), ["chest", "triceps"], ["delt_front"], P=P, held=held, static=[frame, ride.still] if ride else [frame], planted=(), soft={"RidePad": 0.02},
                    camera=Vector((-2.7, -3.2, 0.5)), allow=[("upperarm", "torso"), ("leg", "torso")])
