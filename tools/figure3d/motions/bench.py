"""Presses on a bench: from straight arms down to the chest and up again."""
import math

import equipment
import kit
from floorwork import Supine
from kit import LEFT, SX, Vector, mix, mixv
from machines import Smith

CAMERA = Vector((-2.5, -3.0, 1.75))
HEIGHT = 0.44
PADS = {"Seat": 0.045, "BackPad": 0.045}  # the pads give this much under the body


class OnBench:
    """Lying on a bench whose back rises `angle` degrees, the feet flat on the floor either side."""

    def __init__(self, ctx, angle=0.0):
        self.angle = angle
        top = HEIGHT + (0.07 if angle < 0 else 0)
        self.gear = equipment.bench(angle, HEIGHT, hinge=0.10 if not angle else 0.0) if angle >= 0 else None
        self.body = Supine(ctx, top=top, press=0.012, finger="grip", y=0.0, angle=angle)
        self.P, self.long, self.up = self.body.P, self.body.long, self.body.up
        self.pose()
        # the chest's height over the bench along the line where a bar comes down
        self.shoulder = self.P.head("upperarm_l")
        pts = self.body.skin.points("spine", "clavicle")
        self.chest = {k: max(((p - self.shoulder).dot(self.up) for p in pts if abs((p - self.shoulder).dot(self.long) + k) < 0.03
                              and abs(p.x) < 0.2)) for k in (0.06, 0.10, 0.14, 0.17, 0.20)}

    def decline(self):
        """One long slanting pad with the head end low; rollers hold the shins at the other end."""
        from machines import leg_by, sagittal
        P, tube = self.P, equipment.tube
        for side in "lr":
            leg_by(P, side, -self.long + Vector((SX[side] * 0.09, 0, 0.012)), sagittal(-14), 14)
        if self.gear:
            return
        hinge = Vector((0, 0, HEIGHT + 0.07))
        end, head = -0.505, 0.78
        middle = hinge + (end + head) / 2 * self.long - 0.04 * self.up
        shin = (P.head("foot_l") - P.head("calf_l")).normalized()
        front = Vector((0, shin.z, -shin.y)).normalized()  # square to the shin, ahead of it
        on = P.head("calf_l") + 0.30 * shin
        far = max((p - on).dot(front) for p in self.body.skin.points("calf_l") if abs((p - on).dot(shin)) < 0.05)
        near = min((p - on).dot(front) for p in self.body.skin.points("calf_l") if abs((p - on).dot(shin) + 0.13) < 0.05)
        a, b = on + (far + 0.043) * front, on - 0.13 * shin + (near - 0.043) * front
        a.x = b.x = 0
        y0, y1 = end * self.long.y - 0.02, head * self.long.y - 0.16
        fall = math.tan(math.radians(self.angle))  # below zero: the head end is low
        z0, z1 = hinge.z + y0 * fall - 0.10, hinge.z + y1 * fall - 0.10
        self.gear = equipment.group("Bench", [
            equipment.block("BackPad", (0.28, head - end, 0.08), middle, turn=self.angle), tube("Beam", (0, y0, z0), (0, y1, z1), 0.028),
            tube("Leg", (0, y0, z0), (0, y0, 0.03), 0.030), tube("Leg", (0, y1, z1), (0, y1, 0.03), 0.028), tube("Foot", (-0.27, y0, 0.026), (0.27, y0, 0.026), 0.026),
            tube("Foot", (-0.24, y1, 0.026), (0.24, y1, 0.026), 0.026), tube("Beam", (0, y0, 0.026), (0, y1, 0.026), 0.024),
            *[t for p in (a, b) for t in (tube("Roller", (-0.21, p.y, p.z), (0.21, p.y, p.z), 0.044, "pad"), tube("Axle", (-0.225, p.y, p.z), (0.225, p.y, p.z), 0.013, "iron"))],
            tube("Arm", (0, y0, z0 - 0.02), (0, a.y, a.z), 0.018), tube("Arm", (0, y0, (z0 + b.z) / 2), (0, b.y, b.z), 0.016)])

    def pose(self):
        self.body.trunk()
        if self.angle < 0:
            return self.decline()
        hip = self.P.hip_middle()
        self.body.feet_flat(hip.y - 0.45, 0.25, 16, pole=None)

    def at(self, x, down, out):
        """A point from the shoulders: `down` towards the feet along the bench, `out` square off it."""
        return Vector((x, self.shoulder.y, self.shoulder.z)) - down * self.long + out * self.up


def bar_press(ctx, angle=0.0, half=0.36, touch=0.17, plate=0.19, muscles=("chest",), helping=("triceps", "delt_front"), smith=False):
    """`smith`: the bar runs straight up and down in rails."""
    bench = OnBench(ctx, angle)
    P = bench.P
    bar = None if smith else equipment.barbell(plate=plate, half=0.58)
    low = bench.at(0, touch, bench.chest[touch] + equipment.BAR_RADIUS + 0.003)
    high = bench.at(0, 0.02, 0.577 if half > 0.25 else 0.582) if not angle else Vector((0, bench.shoulder.y - 0.02, bench.shoulder.z + 0.575))

    still = [bench.gear]
    if angle < 0:
        high = Vector((0, bench.shoulder.y - 0.05, bench.shoulder.z + 0.572))
    if smith:
        rails = Smith(low.y, height=1.62)
        bar, high = rails.bar, Vector((0, low.y, bench.shoulder.z + kit.math.sqrt(0.572 ** 2 - (low.y - bench.shoulder.y) ** 2)))
        still.append(rails.frame)

    def pose(P, s):
        bench.pose()
        at = high.lerp(low, s)
        elbow = mixv((0.8, 0, 0), (0.75 if half > 0.25 else 0.35, 0, 0), s) - 0.35 * bench.long - 0.9 * bench.up
        return {bar: kit.on_bar(P, at, half, elbow, tilt=8, blade=(0, mix(4, -8, s)))}

    return kit.make(ctx, pose, kit.reps(1.2, 0.15), muscles, helping, P=P, held=kit.bar_held(bar, half), static=still,
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])


def bell_press(ctx, angle=0.0, neutral=False, one=False):
    """`neutral`: the palms face each other all the way. `one`: only the right arm, the other hand rests on the belly."""
    bench = OnBench(ctx, angle)
    P = bench.P
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in ("r" if one else "lr")}
    if one:
        import hands
        hands.use(P, "loose", sides="l")

    def pose(P, s):
        bench.pose()
        out = {}
        if one:
            P.arm("l", kit.on_body(P, "spine_01", (0.135, -0.175, 1.155)), Vector((1, 0.4, -0.4)))
            P.hand("l", -bench.long + Vector((-0.55, 0, 0)), -bench.up)
        for side in gear:
            x = SX[side]
            high = Vector((x * 0.20, bench.shoulder.y - 0.02, bench.shoulder.z + 0.606))
            low = bench.at(x * (0.300 if neutral else 0.415), 0.13 if neutral else 0.10, 0.075)
            at = high.lerp(low, s) + Vector((x * 0.035, 0, 0)) * kit.math.sin(kit.math.pi * s)
            thumb = bench.long if neutral else -x * LEFT
            pole = Vector((x * 0.25, 0, 0)) - 0.8 * bench.long - 0.9 * bench.up if neutral else Vector((x * 0.7, 0, 0)) - 0.3 * bench.long - 0.9 * bench.up
            P.hold(side, at, thumb, pole, tilt=0 if neutral else 8, blade=(0, mix(4, -8, s)))
            out[gear[side]] = kit.bar_matrix(at, thumb)
        return out

    return kit.make(ctx, pose, kit.reps(1.2, 0.15), ["chest@r" if one else "chest"], ["triceps@r", "delt_front@r"] if one else ["triceps", "delt_front"], P=P, held=kit.each_held(gear), static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso"), ("hand", "torso")])


def fly(ctx, angle=0.0):
    """The arms open wide with a fixed bend in the elbows and close over the chest."""
    bench = OnBench(ctx, angle)
    P = bench.P
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    up = Vector((0, 0, 1)) if angle else bench.up

    def pose(P, s):
        bench.pose()
        out = {}
        for side in "lr":
            x = SX[side]
            a = kit.rad(mix(4, 82, s))
            b = kit.rad(mix(-9, 62, s))
            lean = -0.10 * bench.long
            upper = Vector((x * kit.math.sin(a), 0, 0)) + kit.math.cos(a) * up + lean
            fore = Vector((x * kit.math.sin(b), 0, 0)) + kit.math.cos(b) * up + lean
            out[gear[side]] = P.carry(side, upper, fore, bench.long, blade=(0, mix(5, -10, s)))
        return out

    return kit.make(ctx, pose, kit.reps(1.3, 0.15), ["chest"], ["delt_front"], P=P, held=kit.each_held(gear), static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    more = {"bench.base.barbell-decline": lambda: bar_press(ctx, angle=-14, touch=0.17), "bench.base.dumbbell-decline": lambda: bell_press(ctx, angle=-14),
            "bench.closegrip.barbell": lambda: bar_press(ctx, half=0.20, touch=0.20, muscles=("triceps",), helping=("chest", "delt_front")),
            "bench.neutral.dumbbell": lambda: bell_press(ctx, neutral=True), "bench.onearm.dumbbell": lambda: bell_press(ctx, one=True),
            "bench.smith.barbell": lambda: bar_press(ctx, touch=0.14, smith=True), "bench.smith.barbell-incline": lambda: bar_press(ctx, angle=30, touch=0.10, smith=True)}.get(key)
    if more:
        return more()
    if key == "bench.base.barbell":
        return bar_press(ctx)
    if key == "bench.base.barbell-incline":
        return bar_press(ctx, angle=30, touch=0.10)
    if key == "bench.base.dumbbell":
        return bell_press(ctx)
    if key == "bench.base.dumbbell-incline":
        return bell_press(ctx, angle=30)
    raise NotImplementedError(f"{key}: not made yet")
