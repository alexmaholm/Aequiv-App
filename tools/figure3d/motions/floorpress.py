"""Presses and flyes lying on the floor: the upper arms stop on the floor."""
import equipment
import kit
from floorwork import Supine
from kit import LEFT, SX, Vector, mix, mixv
from motions.bench import CAMERA


class OnFloor:
    def __init__(self, ctx):
        self.body = Supine(ctx, finger="grip")
        self.P = self.body.P
        self.pose()
        self.shoulder = self.P.head("upperarm_l")

    def pose(self):
        self.body.trunk()
        self.body.feet_flat(-0.46, 0.16, 10)

    def elbow_height(self, blade, out):
        """How high the elbow joint lies when the upper arm, `out` degrees from the side, just rests on the floor."""
        P, z = self.P, 0.06
        for _ in range(4):
            self.pose()
            for side in "lr":
                x = SX[side]
                P.blade(side, *blade)
                a = P.head(f"upperarm_{side}")
                drop = max(-0.2, min(0.2, (z - a.z) / P.length["upperarm_l"]))
                flat = kit.math.sqrt(1 - drop * drop)
                u = Vector((x * kit.math.sin(kit.rad(out)) * flat, -kit.math.cos(kit.rad(out)) * flat, drop))
                P.carry(side, u, Vector((0, 0, 1)), -x * LEFT, blade=(0, 0))
            z += -self.body.skin.low("upperarm", "lowerarm") + 0.0005
        return z


def press(ctx, both):
    floor = OnFloor(ctx)
    P = floor.P
    gear = equipment.barbell(plate=0.19, half=0.58) if both else {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    blade = (0, -6)
    out = 52
    z = floor.elbow_height(blade, out)
    sh = floor.shoulder

    def pose(P, s):
        floor.pose()
        placed = {}
        spread = kit.math.sin(kit.rad(out)) * 0.262
        low = Vector((0.205 + spread, sh.y - 0.262 * kit.math.cos(kit.rad(out)), z + 0.257 + 0.078))
        high = Vector(((0.36 if both else 0.22), sh.y - 0.02, sh.z + (0.575 if both else 0.606)))
        if both:
            low.x = 0.36
        at = high.lerp(low, s)
        for side in "lr":
            x = SX[side]
            a = P.head(f"upperarm_{side}")
            elbow = Vector((x * (abs(a.x) + spread), sh.y - 0.262 * kit.math.cos(kit.rad(out)), z))
            pole = kit.mixv((x * 0.8, -0.5, -0.6), elbow - a, s)
            P.hold(side, Vector((x * at.x, at.y, at.z)), -x * LEFT, pole, tilt=6, blade=(0, mix(4, blade[1], s)))
            if not both:
                placed[gear[side]] = kit.bar_matrix(Vector((x * at.x, at.y, at.z)), -x * LEFT)
        if both:
            placed[gear] = kit.bar_matrix(Vector((0, at.y, at.z)))
        return placed

    held = kit.bar_held(gear, 0.36) if both else kit.each_held(gear)
    return kit.make(ctx, pose, kit.reps(1.1, 0.25), ["chest", "triceps"], ["delt_front"], P=P, held=held, camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def fly(ctx):
    floor = OnFloor(ctx)
    floor.body.hip.z += 0.006  # arms together push the shoulder blades out: they, too, stay on the floor
    P = floor.P
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}

    def pose(P, s):
        floor.pose()
        placed = {}
        for side in "lr":
            x = SX[side]
            a, b = kit.rad(mix(4, 88, s)), kit.rad(mix(-9, 70, s))
            up = lambda t: Vector((x * kit.math.sin(t), -0.12, kit.math.cos(t)))
            placed[gear[side]] = P.carry(side, up(a), up(b), Vector((0, 1, 0)), blade=(0, mix(1, -6, s)))
        return placed

    return kit.make(ctx, pose, kit.reps(1.3, 0.2), ["chest"], ["delt_front"], P=P, held=kit.each_held(gear), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "floorpress.base.barbell":
        return press(ctx, True)
    if key == "floorpress.base.dumbbell":
        return press(ctx, False)
    raise NotImplementedError(f"{key}: not made yet")
