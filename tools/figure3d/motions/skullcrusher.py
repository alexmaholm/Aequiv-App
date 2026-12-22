"""Lying triceps extensions: the upper arms stay still, the weight goes down towards the forehead."""
import equipment
import kit
from kit import LEFT, SX, Vector, mix
from motions.bench import CAMERA, OnBench, PADS


def build(entry, ctx):
    key = entry["key"]
    if key not in ("skullcrusher.base.barbell", "skullcrusher.base.dumbbell"):
        raise NotImplementedError(f"{key}: not made yet")
    bench = OnBench(ctx)
    P = bench.P
    both = key.endswith("barbell")
    gear = equipment.barbell(plate=0.12, half=0.36) if both else {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"}
    half = 0.15

    def pose(P, s):
        bench.pose()
        out = {}
        lean = kit.rad(mix(6, 16, s))  # the upper arms lean a little towards the head: the triceps stays stretched
        bend = lean + kit.rad(mix(2, 90 if both else 94, s))
        for side in "lr":
            x = SX[side]
            P.blade(side, 0, 6)
            a = P.head(f"upperarm_{side}")
            elbow = a + P.length[f"upperarm_{side}"] * Vector((-x * 0.10, kit.math.sin(lean), kit.math.cos(lean))).normalized()
            wrist = elbow + P.length[f"lowerarm_{side}"] * Vector((x * mix(-0.10, 0.02 if both else 0.16, s), kit.math.sin(bend), kit.math.cos(bend))).normalized()
            if not both:
                m = P.carry(side, elbow - a, wrist - elbow, Vector((0, kit.math.cos(bend), -kit.math.sin(bend))), blade=(0, 0), pole=-kit.FORWARD)
                out[gear[side]] = m
        if both:
            # the middle of the bar lies where the straight wrists carry it
            fore = Vector((0, kit.math.sin(bend), kit.math.cos(bend)))
            a = P.head("upperarm_l")
            at = Vector((0, a.y, a.z)) + 0.262 * Vector((0, kit.math.sin(lean), kit.math.cos(lean))) + (0.253 + 0.078) * fore
            pole = Vector((0.25, kit.math.sin(lean) - kit.math.sin(bend), kit.math.cos(lean) - kit.math.cos(bend) + 0.02))
            if s < 0.05:
                pole = Vector((0.25, -1, 0.1))
            m = kit.on_bar(P, at, half, pole, blade=(0, 6))
            out[gear] = m
        return out

    held = kit.bar_held(gear, half) if both else kit.each_held(gear)
    return kit.make(ctx, pose, kit.reps(1.15, 0.15), ["triceps"], ["forearms"] if both else [], P=P, held=held, static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])
