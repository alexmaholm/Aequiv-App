"""Pull-ups: hanging from a bar, the chin comes up over it."""
import equipment
import kit
from kit import SX, Vector, ease, mix, mixv

BAR = 2.36
CAMERA = Vector((-2.4, -3.4, 0.15))


class Hanging:
    """Hanging from a bar with straight arms, the legs together and a little behind."""

    def __init__(self, ctx, half=0.29, thumbs_in=True):
        self.P = kit.Poser(ctx.rig)
        self.bar = equipment.rack_bar(BAR, half=0.62, depth=0.40)
        self.half, self.thumbs_in = half, thumbs_in
        self.at = Vector((0, 0, BAR))

    def pose(self, drop, back=0.0, pitch=0.0, blade=None, spine=0.0, pole=(0.6, 0.5, -0.8), gaze=None):
        """Shoulder joints `drop` under the bar and `back` behind it."""
        P = self.P
        P.reset()
        P.hips((0, 0, 1.2), pitch=pitch)
        if spine:
            P.spine(spine)
        for _ in range(4):  # the shoulder blades move the joints: settle
            keep = {n: m.copy() for n, m in P.M.items()}
            self.grip(pole, blade)
            a = P.head("upperarm_l")
            P.M = keep
            P.shift("pelvis", Vector((0, back - a.y, BAR - drop - a.z)))
        if gaze is not None:
            P.gaze(gaze)
        self.grip(pole, blade)

    def grip(self, pole, blade):
        kit.on_bar(self.P, self.at, self.half, pole, thumbs_in=self.thumbs_in, tilt=0, blade=blade)

    def legs(self, bend=14.0, back=6.0, out=3.0):
        """Hang the legs: thighs `back` degrees behind straight down, knees bent `bend`."""
        P = self.P
        for side in "lr":
            x = SX[side]
            a = P.head(f"thigh_{side}")
            t, k = kit.rad(-back), kit.rad(-back - bend)
            d = lambda g: Vector((x * kit.math.sin(kit.rad(out)), -kit.math.sin(g), -kit.math.cos(g))).normalized()
            knee = a + P.length[f"thigh_{side}"] * d(t)
            ankle = knee + P.length[f"calf_{side}"] * d(k)
            off = (knee - a) - (knee - a).project(ankle - a)
            P.leg(side, ankle, off if off.length > 0.005 else Vector((0, -1, 0)))
            P.foot(side, 4, 38 + back + bend)

    def held(self):
        return kit.bar_held(self.bar, self.half)


def clip(ctx, hanging, pose, curve, muscles, helping, camera=CAMERA):
    shaft = equipment.parts(hanging.bar)[0]
    root = equipment.group("Grip", [], at=hanging.at)
    held = [kit.Held("l", shaft, root, hanging.half), kit.Held("r", shaft, root, -hanging.half)]
    return kit.make(ctx, pose, curve, muscles, helping, P=hanging.P, held=held, static=[hanging.bar], camera=camera, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def pull_up(ctx):
    h = Hanging(ctx, half=0.30)

    def pose(P, s):
        h.pose(mix(0.585, 0.115, s), back=mix(0.0, 0.172, ease(s / 0.55)), pitch=mix(0, -13, s), blade=(mix(26, 4, s), mix(0, -8, s)),
               pole=mixv((0.7, -0.2, -0.7), (0.8, 0.15, -1), s), gaze=mix(-4, -16, s))
        h.legs(bend=mix(22, 48, s), back=mix(2, 6, s))
        return {}

    return clip(ctx, h, pose, kit.reps(1.25, 0.2), ["back"], ["biceps", "forearms"])


def shoulder_blades(ctx):
    h = Hanging(ctx, half=0.25)

    def pose(P, s):
        h.pose(mix(0.590, 0.555, s), pitch=mix(0, -5, s), blade=(mix(33, 6, s), mix(0, -8, s)), pole=(0.7, -0.2, -0.7), gaze=mix(0, -6, s))
        h.legs(bend=20, back=2)
        return {}

    return clip(ctx, h, pose, kit.reps(0.8, 0.5), ["back"], ["traps", "forearms"])


def pulldown(ctx):
    """Seated under a high pulley: the wide bar comes down to the upper chest."""
    from cables import FACING, SEAT, Line, Seated, two_hands
    top = 0.46
    sit = Seated(ctx, top=top, feet=-0.40, width=0.19)
    P = sit.P
    line = Line(exit_=(0, -0.25, 2.08))
    bar = equipment.straight_bar(half=0.47)
    sit.pose()
    knee = max(p.z for p in sit.skin.points("thigh") if abs(p.y + 0.30) < 0.05)
    frame = equipment.group("Machine", [
        equipment.block("Seat", (0.34, 0.36, 0.08), (0, 0.02, top - 0.04)), equipment.tube("Leg", (0, 0.02, top - 0.08), (0, 0.02, 0.05), 0.03),
        equipment.tube("Beam", (0, 0.16, 0.035), (0, -1.05, 0.035), 0.03), equipment.tube("Foot", (-0.26, 0.10, 0.026), (0.26, 0.10, 0.026), 0.026),
        equipment.tube("Foot", (-0.26, -1.0, 0.026), (0.26, -1.0, 0.026), 0.026), equipment.tube("Post", (0, -1.0, 0.03), (0, -1.0, 2.17), 0.032),
        equipment.tube("Arm", (0, -1.0, 2.15), (0, -0.25, 2.15), 0.03), equipment.tube("Pulley", (-0.012, -0.25, 2.115), (0.012, -0.25, 2.115), 0.036, "iron"),
        equipment.block("Stack", (0.13, 0.14, 0.5), (0, -1.13, 0.32), "rubber", 0.008),
        equipment.tube("Roller", (-0.27, -0.30, knee + 0.056), (0.27, -0.30, knee + 0.056), 0.055, "pad"),
        equipment.tube("Arm", (0, -1.0, knee + 0.056), (0, -0.30, knee + 0.056), 0.022)])

    def pose(P, s):
        sit.pose(mix(-3, -14, s), gaze=mix(-10, -8, s))
        a = P.head("upperarm_l")
        far = Vector((0, a.y - 0.13, a.z + 0.625))
        at = far.lerp(near, s) if near else far
        return two_hands(P, line, bar, at, 0.37, mixv((0.7, 0.1, -0.7), (0.7, 0.35, -1), s), blade=(mix(26, 2, s), mix(0, -9, s)))

    near = None
    sit.pose(-14)
    near = Vector((0, 0, P.head("upperarm_l").z - 0.055))
    near.y = sit.chest(near.z) - equipment.BAR_RADIUS - 0.012
    return kit.make(ctx, pose, kit.reps(1.2, 0.25), ["back"], ["biceps", "forearms"], P=P, held=kit.bar_held(bar, 0.37), static=[frame],
                    camera=FACING, soft={**SEAT, "Roller": 0.01}, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key in ("vpull.base.none", "vpull.negchins.none"):
        return pull_up(ctx)
    if key == "vpull.scappull.none":
        return shoulder_blades(ctx)
    if key == "vpull.pulldown.cable":
        return pulldown(ctx)
    raise NotImplementedError(f"{key}: not made yet")
