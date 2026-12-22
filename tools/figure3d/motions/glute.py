"""One leg pressed back against a pull: on all fours with a band, or standing at a cable or in a machine."""
import math

import bands
import equipment
import kit
import machines
from cables import FACING
from kit import SX, Vector, mix, rad


def fours(ctx, side="r"):
    """On all fours, a band from under the hand round the foot: the leg goes from under the body to long and level."""
    from motions.quadkick import CAMERA, Fours
    base = Fours(ctx)
    P, x = base.P, SX[side]

    def leg(s):
        base.pose(lean=-0.015 * x)
        a = P.head(f"thigh_{side}")
        lift, shin = rad(mix(5, 93, s)), rad(mix(107, 99, s))
        knee = a + P.length[f"thigh_{side}"] * Vector((x * 0.02, math.sin(lift), -math.cos(lift)))
        ankle = knee + P.length[f"calf_{side}"] * Vector((0, math.sin(shin), -math.cos(shin)))
        off = (knee - a) - (knee - a).project(ankle - a)
        P.leg(side, ankle, off if off.length > 0.004 else Vector((0, 0, -1)))
        P.foot(side, 0, mix(118, 92, s))

    leg(1.0)
    foot = P.M[f"foot_{side}"].to_3x3().col[1].normalized()
    centre = P.head(f"foot_{side}").lerp(P.head(f"ball_{side}"), 0.65)  # past the instep, where the foot is as thick across the band
    ring = bands.Wrap(P, base.skin, f"foot_{side}", centre, foot, [f"foot_{side}", f"ball_{side}"], high=0.04)
    out = max(range(len(ring.line)), key=lambda i: ring.line[i].x * x)
    tube = kit.equipment.cable("Band", bands.THICK, "band")
    under = Vector((x * 0.225, base.hand_y + 0.01, 0.010))

    def pose(P, s):
        leg(s)
        here, *_ = ring.lay()
        at = here[ring.root] @ ring.line[out]
        return {**here, tube: kit.stretch(under, at)}

    other = "l" if side == "r" else "r"
    return kit.make(ctx, pose, kit.reps(1.1, 0.35), [f"glutes@{side}"], [f"hams@{side}", "lower_back"], P=P, camera=CAMERA,
                    planted=("hand_l", "hand_r", f"foot_{other}"), slack=0.006, soft={"Wrap": 0.008, "Band": 0.016},
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def machine(ctx):
    """Bent over a chest pad: the right foot on a plate at the end of a lever, pressed back and up about the hip."""
    P = kit.Poser(ctx.rig)
    skin, tube, block = kit.Skin(ctx, P), equipment.tube, equipment.block
    low, high, bent, lean = 44.0, -24.0, 74.0, 40.0

    def stand(s):
        P.reset()
        P.hips((0, 0.10, 0.998), pitch=lean)
        P.gaze(24)
        P.leg("l", Vector((0.105, 0.06, kit.ANKLE)), Vector((0.1, -1, 0)))
        P.foot("l", 7)
        a = mix(low, high, s)
        machines.leg_by(P, "r", machines.sagittal(a) + Vector((-0.02, 0, 0)), machines.sagittal(a - bent), point=0)
        return P.head("thigh_r")

    hip = stand(0).copy()
    ankle, d = P.head("foot_r").copy(), machines.sagittal(low - bent)
    toe = Vector((0, -d.z, d.y)) * -1  # along the sole, towards the toes
    sole = max((p - ankle).dot(d) for p in skin.points("foot_r", "ball_r"))
    out = hip.x - 0.215
    plate = ankle + (sole + 0.012) * d + 0.055 * toe
    lever = equipment.group("Lever", [block("Plate", (0.15, 0.30, 0.024), plate, "steel", 0.006, turn=-(low - bent)),
        tube("Arm", plate + 0.02 * d, Vector((out, plate.y, plate.z)) + 0.02 * d, 0.016), equipment.ball("Bend", 0.0172, Vector((out, plate.y, plate.z)) + 0.02 * d, "steel"),
        tube("Arm", Vector((out, plate.y, plate.z)) + 0.02 * d, (out, hip.y, hip.z), 0.017), tube("Hub", (out - 0.022, hip.y, hip.z), (out + 0.022, hip.y, hip.z), 0.036, "iron")], at=hip)
    left, up, fwd = P.body_axes()
    c = P.head("spine_03")
    far = max((p - c).dot(fwd) for p in skin.points("spine", "clavicle") if abs((p - c).dot(up) - 0.06) < 0.08 and abs(p.x) < 0.12)
    pad = c + 0.06 * up + (far + 0.026) * fwd
    front = pad.y - 0.27
    a = P.head("upperarm_l")
    meshes, held, hold = machines.grips(P, (0.235, a.y - 0.335, a.z - 0.225), (-1, 0, 0), (0.55, 0.55, -0.7))
    bar = Vector((0, a.y - 0.335, a.z - 0.225))
    frame = equipment.group("Machine", [block("ChestPad", (0.27, 0.30, 0.075), pad, turn=lean - 90), tube("Neck", pad + 0.03 * fwd, (0, front, pad.z - 0.14), 0.026), tube("Post", (0, front, 0.03), (0, front, pad.z - 0.08), 0.034),
        tube("HandleBar", (-0.29, bar.y, bar.z), (0.29, bar.y, bar.z), 0.0145, "iron"), tube("Stay", (0, bar.y, bar.z), (0, front, bar.z - 0.02), 0.020), tube("Foot", (-0.30, front, 0.026), (0.30, front, 0.026), 0.026),
        tube("Beam", (0, front, 0.026), (0, 0.42, 0.026), 0.026), tube("Foot", (-0.30, 0.42, 0.026), (0.30, 0.42, 0.026), 0.026),
        tube("Bracket", (out - 0.028, hip.y, hip.z), (out - 0.028, front, hip.z - 0.06), 0.020), equipment.ball("Corner", 0.0202, (out - 0.028, front, hip.z - 0.06), "steel"), tube("Bracket", (out - 0.028, front, hip.z - 0.06), (0, front, hip.z - 0.06), 0.020), *meshes])

    def pose(P, s):
        at = stand(s)
        hold(blade=(2, 4))
        return {lever: machines.turned(at, mix(low, high, s) - low)}

    return kit.make(ctx, pose, kit.reps(1.15, 0.35), ["glutes@r"], ["hams@r"], P=P, held=held, static=[frame], planted=("foot_l", "ball_l"), camera=machines.SIDE,
                    soft={"ChestPad": 0.03, "Plate": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])


def cable(ctx):
    """A strap round the right ankle: the straight leg goes back against a cable from a low pulley in front."""
    from cables import Cuff, Line
    P = kit.Poser(ctx.rig)
    line = Line((-0.02, -0.98), pulley=0.12, height=1.50)
    skin = kit.Skin(ctx, P)
    lean, foot, step = 24.0, 0.095, 0.12  # the standing foot is up on a step, so that the straight leg swings free

    def stand(s):
        P.reset()
        P.hips((0.018, 0.035, 0.998 + step), pitch=mix(lean, lean + 5, s))
        P.gaze(18)
        P.leg("l", Vector((foot, 0.0, kit.ANKLE + step)), Vector((0.1, -1, 0)))
        P.foot("l", 7)
        a = mix(16, -31, s)
        machines.leg_by(P, "r", machines.sagittal(a) + Vector((-0.03, 0, 0)), machines.sagittal(a - 9) + Vector((-0.03, 0, 0)), point=mix(-4, 8, s))

    stand(0)
    a = P.head("upperarm_l")
    cuff = Cuff(P, skin, "r", kit.FORWARD)
    grip = (0.170, a.y - 0.50, a.z - 0.115)
    meshes, held, hold = machines.grips(P, grip, (0, 0, 1), (0.6, 0.4, -0.8))
    stand_ = equipment.group("Grips", [equipment.block("Step", (0.24, 0.40, step), (0.110, -0.055, step / 2), "rubber", 0.012), *meshes, *[equipment.tube("Stub", (x * grip[0], grip[1], grip[2] + z), (x * 0.075, -0.98, grip[2] + z), 0.010, "steel") for x in (1, -1) for z in (0.066, -0.066)]])

    def pose(P, s):
        stand(s)
        hold(blade=(2, 6))
        return cuff.lay(line)

    return kit.make(ctx, pose, kit.reps(1.15, 0.35), ["glutes@r"], ["hams@r"], P=P, held=held, static=[*line.static(), stand_], planted=("foot_l", "ball_l"), on={"foot_l": step, "ball_l": step}, camera=FACING,
                    soft={"Cuff": 0.012, "Ring": 0.01, "Step": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])


def multihip(ctx):
    """Upright on the machine's platform: a roller behind the right thigh, pressed down and back from a raised knee."""
    P = kit.Poser(ctx.rig)
    skin, tube = kit.Skin(ctx, P), equipment.tube
    high, low, reach, step = 66.0, -14.0, 0.325, 0.11  # the standing foot is on the platform, so that the other clears the floor

    def stand(s):
        P.reset()
        P.hips((0.020, 0.0, kit.HIP - 0.010 + step), pitch=mix(2, 7, s))
        P.gaze(4)
        P.leg("l", Vector((0.085, 0.0, kit.ANKLE + step)), Vector((0.1, -1, 0)))
        P.foot("l", 8)
        a = mix(high, low, s)
        machines.leg_by(P, "r", machines.sagittal(a) + Vector((-0.02, 0, 0)), machines.sagittal(mix(high - 74, low - 26, s)), point=mix(10, 4, s))
        return P.head("thigh_r")

    hip = stand(0).copy()
    along, square = machines.sagittal(high), machines.sagittal(high - 90)
    back = max((p - hip).dot(square) for p in skin.points("thigh_r") if abs((p - hip).dot(along) - reach) < 0.05)
    arm = machines.lever(reach, -(back + 0.045), half=0.105, arms=(-0.175,))
    x = hip.x - 0.175
    a = P.head("upperarm_l")
    bar = Vector((0, a.y - 0.40, a.z - 0.30))
    meshes, held, hold = machines.grips(P, (0.20, bar.y, bar.z), (-1, 0, 0), (0.6, 0.5, -0.8))
    front, side = bar.y - 0.16, x - 0.045  # the post stands in front, and a slim bracket carries the lever: nothing hides the leg
    frame = equipment.group("Machine", [equipment.block("Step", (0.26, 0.40, step), (0.105, -0.055, step / 2), "rubber", 0.012),
        tube("Axle", (x + 0.02, hip.y, hip.z), (side, hip.y, hip.z), 0.026, "iron"), tube("Bracket", (side, hip.y, hip.z), (side, front, hip.z - 0.04), 0.020), equipment.ball("Corner", 0.0202, (side, front, hip.z - 0.04), "steel"),
        tube("Bracket", (side, front, hip.z - 0.04), (0, front, hip.z - 0.04), 0.020), tube("Post", (0, front, 0.03), (0, front, bar.z), 0.034), equipment.ball("Corner", 0.0342, (0, front, bar.z), "steel"),
        tube("Stay", (0, front, bar.z), bar, 0.020), tube("HandleBar", (-0.29, bar.y, bar.z), (0.29, bar.y, bar.z), 0.0145, "iron"), tube("Foot", (-0.30, front, 0.026), (0.30, front, 0.026), 0.026),
        tube("Beam", (0.105, front, 0.026), (0.105, 0.40, 0.026), 0.024), tube("Foot", (-0.16, 0.40, 0.026), (0.34, 0.40, 0.026), 0.026), *meshes])

    def pose(P, s):
        at = stand(s)
        hold(blade=(0, 4))
        return {arm: machines.turned(at, mix(high, low, s))}

    return kit.make(ctx, pose, kit.reps(1.15, 0.3), ["glutes@r"], ["hams@r"], P=P, held=held, static=[frame], planted=("foot_l", "ball_l"), on={"foot_l": step, "ball_l": step}, camera=machines.SIDE,
                    soft={"Roller": 0.014, "Step": 0.004}, allow=[("upperarm", "torso"), ("leg", "torso"), ("leg", "leg")])


def build(entry, ctx):
    more = {"glute.base.none-machine": machine, "glute.kickback.cable": cable, "glute.multihip.none-machine": multihip}.get(entry["key"])
    if more:
        return more(ctx)
    if entry["key"] == "glute.base.band":
        return fours(ctx)
    raise NotImplementedError(f"{entry['key']}: not made yet")
