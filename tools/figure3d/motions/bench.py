"""Presses on a bench: from straight arms down to the chest and up again."""
import equipment
import kit
from floorwork import Supine
from kit import LEFT, SX, Vector, mix, mixv

CAMERA = Vector((-2.5, -3.0, 1.75))
HEIGHT = 0.44
PADS = {"Seat": 0.045, "BackPad": 0.045}  # the pads give this much under the body


class OnBench:
    """Lying on a bench whose back rises `angle` degrees, the feet flat on the floor either side."""

    def __init__(self, ctx, angle=0.0):
        self.angle = angle
        self.gear = equipment.bench(angle, HEIGHT, hinge=0.10 if not angle else 0.0)
        self.body = Supine(ctx, top=HEIGHT, press=0.012, finger="grip", y=0.0, angle=angle)
        self.P, self.long, self.up = self.body.P, self.body.long, self.body.up
        self.pose()
        # the chest's height over the bench along the line where a bar comes down
        self.shoulder = self.P.head("upperarm_l")
        pts = self.body.skin.points("spine", "clavicle")
        self.chest = {k: max(((p - self.shoulder).dot(self.up) for p in pts if abs((p - self.shoulder).dot(self.long) + k) < 0.03
                              and abs(p.x) < 0.2)) for k in (0.06, 0.10, 0.14, 0.17, 0.20)}

    def pose(self):
        self.body.trunk()
        hip = self.P.hip_middle()
        self.body.feet_flat(hip.y - 0.45, 0.25, 16, pole=None)

    def at(self, x, down, out):
        """A point from the shoulders: `down` towards the feet along the bench, `out` square off it."""
        return Vector((x, self.shoulder.y, self.shoulder.z)) - down * self.long + out * self.up


def bar_press(ctx, angle=0.0, half=0.36, touch=0.17, plate=0.19, muscles=("chest",), helping=("triceps", "delt_front")):
    bench = OnBench(ctx, angle)
    P = bench.P
    bar = equipment.barbell(plate=plate, half=0.58)
    low = bench.at(0, touch, bench.chest[touch] + equipment.BAR_RADIUS + 0.003)
    high = bench.at(0, 0.02, 0.577 if half > 0.25 else 0.582) if not angle else Vector((0, bench.shoulder.y - 0.02, bench.shoulder.z + 0.575))

    def pose(P, s):
        bench.pose()
        at = high.lerp(low, s)
        elbow = mixv((0.8, 0, 0), (0.75 if half > 0.25 else 0.35, 0, 0), s) - 0.35 * bench.long - 0.9 * bench.up
        return {bar: kit.on_bar(P, at, half, elbow, tilt=8, blade=(0, mix(4, -8, s)))}

    return kit.make(ctx, pose, kit.reps(1.2, 0.15), muscles, helping, P=P, held=kit.bar_held(bar, half), static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])


def bell_press(ctx, angle=0.0):
    bench = OnBench(ctx, angle)
    P = bench.P
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        bench.pose()
        out = {}
        for side in "lr":
            x = SX[side]
            high = Vector((x * 0.20, bench.shoulder.y - 0.02, bench.shoulder.z + 0.606))
            low = bench.at(x * 0.415, 0.10, 0.075)
            at = high.lerp(low, s) + Vector((x * 0.035, 0, 0)) * kit.math.sin(kit.math.pi * s)
            P.hold(side, at, -x * LEFT, Vector((x * 0.7, 0, 0)) - 0.3 * bench.long - 0.9 * bench.up, tilt=8, blade=(0, mix(4, -8, s)))
            out[gear[side]] = kit.bar_matrix(at, -x * LEFT)
        return out

    return kit.make(ctx, pose, kit.reps(1.2, 0.15), ["chest"], ["triceps", "delt_front"], P=P, held=kit.each_held(gear), static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])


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
    if key == "bench.base.barbell":
        return bar_press(ctx)
    if key == "bench.base.barbell-incline":
        return bar_press(ctx, angle=30, touch=0.10)
    if key == "bench.base.dumbbell":
        return bell_press(ctx)
    if key == "bench.base.dumbbell-incline":
        return bell_press(ctx, angle=30)
    raise NotImplementedError(f"{key}: not made yet")
