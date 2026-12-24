"""Pull-ups: hanging from a bar, the chin comes up over it."""
import equipment
import kit
from kit import LEFT, SX, Vector, ease, mix, mixv

BAR = 2.36
CAMERA = Vector((-2.4, -3.4, 0.15))


class Hanging:
    """Hanging from a bar with straight arms, the legs together and a little behind."""

    def __init__(self, ctx, half=0.29, thumbs_in=True):
        self.P = kit.Poser(ctx.rig)
        self.bar = equipment.rack_bar(BAR, half=0.62, depth=0.40)
        self.half, self.thumbs_in = half, thumbs_in
        self.at = Vector((0, 0, BAR))

    def pose(self, drop, back=0.0, pitch=0.0, blade=None, spine=0.0, pole=(0.6, 0.5, -0.8), gaze=None, turn=0.0):
        """Shoulder joints `drop` under the bar and `back` behind it; the hips turned `turn` degrees to its left under them."""
        P = self.P
        P.reset()
        P.hips((0, 0, 1.2), pitch=pitch, yaw=turn)
        if spine or turn:
            P.spine(spine, twist=-turn)
        for _ in range(4):  # the shoulder blades move the joints: settle
            keep = {n: m.copy() for n, m in P.M.items()}
            self.grip(pole, blade)
            a = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            P.M = keep
            P.shift("pelvis", Vector((-a.x, back - a.y, BAR - drop - a.z)))
        if gaze is not None:
            P.gaze(gaze)
        self.grip(pole, blade)

    def grip(self, pole, blade):
        kit.on_bar(self.P, self.at, self.half, pole, thumbs_in=self.thumbs_in, tilt=0, blade=blade)

    def legs(self, bend=14.0, back=6.0, out=3.0, point=None):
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
            P.foot(side, 4, (38 if point is None else point) + back + bend)

    def held(self):
        shaft, root = equipment.parts(self.bar)[0], equipment.group("Grip", [], at=self.at)
        return [kit.Held("l", shaft, root, self.half), kit.Held("r", shaft, root, -self.half)]


class Neutral(Hanging):
    """Two short parallel grips from the bar towards who hangs there, so that the head comes up behind it: the palms face each other."""
    WIDE, AHEAD = 0.235, 0.105

    def __init__(self, ctx):
        super().__init__(ctx)
        self.shafts = {s: equipment.tube("Shaft", (SX[s] * self.WIDE, 0, BAR), (SX[s] * self.WIDE, 2 * self.AHEAD, BAR), equipment.BAR_RADIUS, "iron") for s in "lr"}
        self.extra = equipment.group("Grips", list(self.shafts.values()))

    def grip(self, pole, blade):
        for side in "lr":
            x = SX[side]
            self.P.hold(side, Vector((x * self.WIDE, self.AHEAD, BAR)), kit.BACK, Vector((x * pole[0], pole[1], pole[2])), blade=blade)

    def held(self):
        roots = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
        for s, root in roots.items():
            root.matrix_world = kit.bar_matrix(Vector((SX[s] * self.WIDE, self.AHEAD, BAR)), kit.BACK)
        return [kit.Held(s, self.shafts[s], roots[s]) for s in "lr"]


def clip(ctx, hanging, pose, curve, muscles, helping, camera=CAMERA, also=(), **how):
    return kit.make(ctx, pose, curve, muscles, helping, P=hanging.P, held=hanging.held(), static=[hanging.bar, *also], camera=camera, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")], **how)


def lowered(up=1.0, down=3.4):
    """Quickly up and slowly down: the way down is the exercise."""
    quick, slow = kit.reps(up, 0.25), kit.reps(down, 0, 0)
    return quick[:1 - round(up * kit.FPS)] + slow[round(down * kit.FPS):]


def pull_up(ctx, band=False, grip=None, helped=False, curve=None):
    """`band`: a loop from the bar under both shins carries some of the weight; `helped`: a platform does.
    `grip`: "neutral" or "under", or the wide one."""
    h = Neutral(ctx) if grip == "neutral" else Hanging(ctx, half=0.20, thumbs_in=False) if grip else Hanging(ctx, half=0.30)
    ahead = h.AHEAD if grip == "neutral" else 0.0
    poles = {"neutral": ((0.4, -0.6, -0.7), (0.3, -0.3, -1)), "under": ((0.2, -0.7, -0.6), (0.25, -0.4, -1)), None: ((0.7, -0.2, -0.7), (0.8, 0.15, -1))}[grip]
    ride = None
    if band:
        from bands import Sling
        skin = kit.Skin(ctx, h.P)

        def hanging(s):
            h.pose(mix(0.585, 0.115, s), back=mix(0.10, 0.172, ease(s / 0.55)), pitch=mix(-4, -13, s), blade=(mix(26, 4, s), mix(0, -8, s)),
                   pole=mixv((0.7, -0.2, -0.7), (0.8, 0.15, -1), s), gaze=mix(-4, -16, s))
            h.legs(bend=mix(104, 100, s), back=mix(-42, -36, s), out=2, point=30)

        hanging(0.5)
        sling = Sling(h.P, skin, "calf", 0.085, (0.165, -0.017, BAR), high=0.04)
        knot = equipment.group("Knots", [equipment.tube("Knot", (x - 0.022, 0, BAR), (x + 0.022, 0, BAR), 0.0185, "band") for x in (-0.165, 0.165)])

        def carried(P, s):
            hanging(s)
            return sling.lay()

        return clip(ctx, h, carried, kit.reps(1.25, 0.2), ["back"], ["biceps", "forearms"], also=[knot], soft={"Wrap": 0.008, "Band": 0.008})

    def pose(P, s):
        h.pose(mix(0.585, 0.115, s), back=ahead + mix(0.0, 0.172, ease(s / 0.55)), pitch=mix(0, -13, s), blade=(mix(26, 4, s), mix(0, -8, s)),
               pole=mixv(*poles, s), gaze=mix(-4, -16, s))
        if ride:
            ride.level()
            return ride.lay()
        h.legs(bend=mix(22, 48, s), back=mix(2, 6, s))
        return {}

    if helped:
        from machines import Platform
        pose(h.P, 0.0)
        ride = Platform(h.P, kit.Skin(ctx, h.P), 0.05, 0.62, BAR)
    return clip(ctx, h, pose, curve or kit.reps(1.25, 0.2), ["back"], ["biceps", "forearms"], also=[ride.still] if ride else [h.extra] if grip == "neutral" else [],
                soft={"RidePad": 0.02} if ride else None)


def shoulder_blades(ctx):
    h = Hanging(ctx, half=0.25)

    def pose(P, s):
        h.pose(mix(0.590, 0.555, s), pitch=mix(0, -5, s), blade=(mix(33, 6, s), mix(0, -8, s)), pole=(0.7, -0.2, -0.7), gaze=mix(0, -6, s))
        h.legs(bend=20, back=2)
        return {}

    return clip(ctx, h, pose, kit.reps(0.8, 0.5), ["back"], ["traps", "forearms"])


def pulldown(ctx, how="wide"):
    """Seated under a high pulley: the wide bar comes down to the upper chest. `how`: "under" hand on a short bar, "close" with
    the palms facing on two parallel grips, or "one" arm with a handle, down beside the shoulder."""
    from cables import FACING, SEAT, Line, Seated, two_hands
    top = 0.46
    sit = Seated(ctx, top=top, feet=-0.40, width=0.19)
    P = sit.P
    line = Line(exit_=(0, -0.25, 2.08))
    half, grips = {"wide": 0.37, "under": 0.19}.get(how), {}
    if how == "one":
        import hands
        from motions.lifts import cup
        hands.blend(P, "loose", "grip", 0.25, sides="l")
        P.fingers.update({n: kit.Matrix(m) for n, m in P.poses["flat"].items() if n.startswith("thumb") and n[-1] == "l"})
        bar = equipment.handle()
    elif how == "close":
        tube, y = equipment.tube, 0.054
        shafts = {s: tube("Shaft", (-0.066, -SX[s] * y, 0), (0.066, -SX[s] * y, 0), equipment.BAR_RADIUS, "iron") for s in "lr"}  # its X back, its Y to the figure's right
        bar = equipment.group("CloseGrip", [*shafts.values(), *[tube("Link", (x, -y, 0), (x, y, 0), 0.009, "iron") for x in (-0.07, 0.07)], *[tube("Strap", (x, 0, 0), (0, 0, 0.11), 0.006, "iron") for x in (-0.07, 0.07)]])
        grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
    else:
        bar = equipment.straight_bar(half=0.47 if how == "wide" else 0.30)
    sit.pose()
    knee = equipment.rests_on(sit.skin.points("thigh"), -0.30, 0.055)
    frame = equipment.group("Machine", [
        equipment.block("Seat", (0.34, 0.36, 0.08), (0, 0.02, top - 0.04)), equipment.tube("Leg", (0, 0.02, top - 0.08), (0, 0.02, 0.05), 0.03),
        equipment.tube("Beam", (0, 0.16, 0.035), (0, -1.05, 0.035), 0.03), equipment.tube("Foot", (-0.26, 0.10, 0.026), (0.26, 0.10, 0.026), 0.026),
        equipment.tube("Foot", (-0.26, -1.0, 0.026), (0.26, -1.0, 0.026), 0.026), equipment.tube("Post", (0, -1.0, 0.03), (0, -1.0, 2.17), 0.032),
        equipment.tube("Arm", (0, -1.0, 2.15), (0, -0.25, 2.15), 0.03), equipment.tube("Pulley", (-0.012, -0.25, 2.115), (0.012, -0.25, 2.115), 0.036, "iron"),
        equipment.block("Stack", (0.13, 0.14, 0.5), (0, -1.13, 0.32), "rubber", 0.008),
        equipment.tube("Roller", (-0.27, -0.30, knee), (0.27, -0.30, knee), 0.055, "pad"),
        equipment.tube("Arm", (0, -1.0, knee), (0, -0.30, knee), 0.022)])

    def pose(P, s):
        sit.pose(mix(-3, -14, s), gaze=mix(-10, -8, s))
        a = P.head("upperarm_l")
        far = Vector((0, a.y - 0.13, a.z + 0.625))
        at = far.lerp(near, s) if near else far
        blade = (mix(26, 2, s), mix(0, -9, s))
        if half:
            wide = how == "wide"
            return two_hands(P, line, bar, at, half, mixv((0.7, 0.1, -0.7), (0.7, 0.35, -1), s) if wide else mixv((0.3, -0.5, -0.7), (0.3, 0.1, -1), s), blade=blade, thumbs_in=wide)
        pull = (line.exit - at).normalized()
        if how == "one":
            a = P.head("upperarm_r")
            at = mixv(a + Vector((0.03, -0.13, 0.620)), a + Vector((-0.055, -0.150, -0.015)), s)
            along = kit.BACK + 0.5 * LEFT
            P.hold("r", at, (along - along.dot(pull) * pull).normalized(), mixv((-0.6, -0.3, -0.7), (-0.6, 0.1, -1), s), blade=blade)
            cup(P, "l", (0.205, -0.30, knee), 0.064, Vector((0, 0.25, 1)), kit.FORWARD, Vector((1, 0.6, -0.3)))  # the free hand rests on the roller
            m = line.frame(at, along)
            return {bar: m, **line.lay(m, 0.11)}
        along = (kit.BACK - kit.BACK.dot(pull) * pull).normalized()
        out = {}
        for side in "lr":
            x = SX[side]
            P.hold(side, at + x * 0.054 * LEFT, along, mixv((x * 0.6, -0.4, -0.8), (x * 0.5, 0.1, -1), s), blade=blade)
            out[grips[side]] = kit.bar_matrix(at + x * 0.054 * LEFT, along)
        m = line.frame(at, along)
        return {bar: m, **line.lay(m, 0.11), **out}

    near = None
    sit.pose(-14)
    near = Vector((0, 0, P.head("upperarm_l").z - 0.055))
    near.y = sit.chest(near.z) - equipment.BAR_RADIUS - 0.012 - (0.085 if how == "close" else 0)
    held = [kit.Held("r", equipment.parts(bar)[0], bar)] if how == "one" else [kit.Held(s, shafts[s], grips[s]) for s in "lr"] if how == "close" else kit.bar_held(bar, half)
    works = "@r" if how == "one" else ""
    return kit.make(ctx, pose, kit.reps(1.2, 0.25), ["back" + works], ["biceps" + works, "forearms" + works], P=P, held=held, static=[frame],
                    camera=FACING, soft={**SEAT, "Roller": 0.01}, allow=[("upperarm", "torso"), ("leg", "torso")])


def band_down(ctx):
    """On the knees under a high bar: the handles come down beside the chest."""
    from bands import Band, frame
    from cables import FACING
    from floorwork import Kneeling
    kneel = Kneeling(ctx)
    P = kneel.P
    rubber = Band((0.16, -0.42, 2.02))

    def pose(P, s):
        kneel.pose(back=mix(4, 7, s), pitch=mix(4, -7, s), gaze=mix(-8, -4, s))
        a = P.head("upperarm_l")
        at = mixv((0.225, a.y - 0.20, a.z + 0.555), (0.335, a.y - 0.115, a.z - 0.02), s)
        at.x += 0.05 * kit.math.sin(kit.math.pi * s)
        return rubber.lay(P, at, mixv((-1, 0, 0), (-0.75, -0.65, 0), s), mixv((0.7, 0.1, -0.7), (0.55, 0.35, -1), s), blade=(mix(26, 0, s), mix(0, -9, s)))

    return kit.make(ctx, pose, kit.reps(1.2, 0.25), ["back"], ["biceps", "forearms"], P=P, held=rubber.held(), static=[frame(0.62, -0.42, 2.05, far=True)],
                    camera=FACING, planted=("foot_l", "foot_r"), slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    more = {"vpull.neutral.none": lambda: pull_up(ctx, grip="neutral"), "vpull.underhand.none": lambda: pull_up(ctx, grip="under"), "vpull.assisted.none": lambda: pull_up(ctx, helped=True),
            "vpull.closepulldown.cable": lambda: pulldown(ctx, "close"), "vpull.underpulldown.cable": lambda: pulldown(ctx, "under"), "vpull.onearmpulldown.cable": lambda: pulldown(ctx, "one")}.get(key)
    if more:
        return more()
    if key == "vpull.base.none":
        return pull_up(ctx)
    if key == "vpull.negchins.none":
        return pull_up(ctx, curve=lowered())
    if key == "vpull.base.band":
        return pull_up(ctx, band=True)
    if key == "vpull.pulldown.band":
        return band_down(ctx)
    if key == "vpull.scappull.none":
        return shoulder_blades(ctx)
    if key == "vpull.pulldown.cable":
        return pulldown(ctx)
    raise NotImplementedError(f"{key}: not made yet")
