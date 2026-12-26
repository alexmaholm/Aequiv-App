"""The rowing machine: the legs push, the trunk swings back, the arms finish; and the same way back in reverse."""
import equipment
import kit
from equipment import block, group, tube
from kit import SX, Vector, ease, mix

CAMERA = Vector((-3.3, -2.0, 0.9))
HALF = 0.21


def build(entry, ctx):
    P = kit.Poser(ctx.rig)
    skin = kit.Skin(ctx, P)
    top = 0.36  # the seat
    catch, finish = -0.18, 0.13  # where the hips are; the feet stay
    ankle = Vector((0.115, -0.80, 0.30))
    wheel = Vector((0, -1.36, 0.42))
    seat = group("Slide", [block("Seat", (0.29, 0.25, 0.05), (0, 0, top - 0.025), "pad", 0.02), block("Truck", (0.10, 0.16, 0.05), (0, 0, top - 0.075), "steel", 0.008)])
    bar = equipment.straight_bar(half=0.27, name="RowBar")
    chain = equipment.cable("Chain", 0.004)
    hip = [top + 0.10]

    def legs(y):
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * ankle.x, ankle.y, ankle.z)), Vector((x * 0.16, -0.25, 1)))
            P.foot(side, 5, -47)

    def sit(y, pitch, flex=0.0):
        P.reset()
        P.hips((0, y, hip[0]), pitch=pitch)
        P.spine(flex)
        P.gaze(4)
        legs(y)

    for _ in range(4):
        sit(finish, -14)
        hip[0] += top - 0.012 - min(p.z for p in skin.points("pelvis", "thigh") if p.y > finish - 0.10)
    sit(finish, -14)
    sole = min(p.y + 0.93 * (p.z - 0.25) for p in skin.points("foot", "ball"))  # the plates under the feet, square to the shins' push
    plates = [block("FootPlate", (0.115, 0.03, 0.33), (x * 0.12, sole - 0.026, 0.25), "steel", 0.008, turn=43) for x in (-1, 1)]
    frame = group("Rower", [*plates, tube("Axle", (-0.12, sole - 0.026, 0.25), (0.12, sole - 0.026, 0.25), 0.012), tube("Rail", (0, -1.0, top - 0.115), (0, 0.62, top - 0.125), 0.03), tube("Leg", (0, 0.55, top - 0.13), (0, 0.55, 0.03), 0.024),
                            tube("Foot", (-0.24, 0.55, 0.026), (0.24, 0.55, 0.026), 0.026), tube("Foot", (-0.27, -1.32, 0.026), (0.27, -1.32, 0.026), 0.026),
                            tube("Stem", (0, -0.98, top - 0.115), (0, -1.32, 0.05), 0.03), tube("Fan", (-0.075, *wheel.yz), (0.075, *wheel.yz), 0.27, "rubber", 64),
                            tube("Hub", (-0.09, *wheel.yz), (0.09, *wheel.yz), 0.06, "steel"), tube("Stem", (0, -1.32, 0.05), (0.10, -1.32, 0.42), 0.02),
                            tube("Stem", (0, -1.32, 0.05), (-0.10, -1.32, 0.42), 0.02),
                            tube("Mast", (0, -1.32, 0.66), (0, -1.20, 1.0), 0.016), block("Console", (0.17, 0.03, 0.13), (0, -1.19, 1.04), "steel", 0.01, turn=-20)])
    pull = Vector((0, wheel.y + 0.18, 0.61))  # just inside the rim of the fan

    sit(finish, -16, 4)
    belly = min(p.y for p in skin.points("spine", "clavicle", "pelvis") if abs(p.z - 0.80) < 0.03 and abs(p.x) < 0.2) - equipment.BAR_RADIUS - 0.006

    def pose(P, s):
        drive, swing, arms = ease(s / 0.62), ease((s - 0.30) / 0.52), ease((s - 0.52) / 0.48)
        y = mix(catch, finish, drive)
        sit(y, mix(8, -16, swing), mix(16, 4, swing))
        sh = P.head("upperarm_l")
        reach = 0.985 * (P.length["upperarm_l"] + P.length["lowerarm_l"]) + 0.06
        z = mix(0.76, 0.80, ease(s))
        far = Vector((0, sh.y - (reach ** 2 - (sh.z - z) ** 2) ** 0.5, z))
        near = Vector((0, belly, 0.80))
        at = far.lerp(near, arms)
        kit.on_bar(P, at, HALF, (mix(0.8, 0.5, arms), mix(0.3, 1, arms), -0.6), blade=(0, mix(12, -12, swing)))
        m = kit.Matrix.Translation(at) @ kit.Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()  # its eye ahead
        return {bar: m, seat: kit.Matrix.Translation((0, y + 0.02, 0)), chain: kit.stretch(pull, at + Vector((0, -0.05, 0)))}

    return kit.make(ctx, pose, kit.reps(1.15, 0.10, 0.07), ["quads", "back", "glutes"], ["biceps", "hams", "lower_back"], P=P, held=kit.bar_held(bar, HALF), static=[frame],
                    camera=CAMERA, planted=("foot_l", "foot_r"), on=None, soft={"Seat": 0.045, "FootPlate": 0.012}, allow=[("upperarm", "torso"), ("leg", "torso")], jerk=9)
