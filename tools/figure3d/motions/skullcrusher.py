"""Lying triceps extensions: the upper arms stay still, the weight goes down towards the forehead."""
import equipment
import kit
from kit import LEFT, SX, Vector, mix
from motions.bench import CAMERA, OnBench, PADS


def jm_press(ctx):
    """Between a close bench press and a skull crusher: the bar comes down over the throat, the elbows towards the feet."""
    bench = OnBench(ctx)
    bar, half = equipment.barbell(plate=0.13, half=0.42), 0.19

    def pose(P, s):
        bench.pose()
        at = bench.at(0, mix(0.03, 0.015, s) - 0.03 * kit.math.sin(kit.math.pi * s), mix(0.585, 0.245, s))
        return {bar: kit.on_bar(P, at, half, Vector((0.32, -1, 0.35)), blade=(0, mix(8, -4, s)))}

    return kit.make(ctx, pose, kit.reps(1.15, 0.15), ["triceps"], ["chest", "forearms"], P=bench.P, held=kit.bar_held(bar, half), static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "skullcrusher.jmpress.barbell":
        return jm_press(ctx)
    if key not in ("skullcrusher.base.barbell", "skullcrusher.base.dumbbell"):
        raise NotImplementedError(f"{key}: not made yet")
    bench = OnBench(ctx)
    P = bench.P
    both = key.endswith("barbell")
    gear = {s: equipment.dumbbell(f"Dumbbell_{s}") for s in "lr"} if not both else None
    if both:
        bar, shafts, grips, spot = equipment.ez_bar()

    def pose(P, s):
        bench.pose()
        out = {}
        lean = kit.rad(mix(6, 16, s))  # the upper arms lean a little towards the head: the triceps stays stretched
        bend = lean + kit.rad(mix(9 if both else 2, 90 if both else 94, s))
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
            # the bar lies where the straight wrists carry it, its middle bent away from the elbows: the thumbs a little further out
            fore = Vector((0, kit.math.sin(bend), kit.math.cos(bend)))
            a = P.head("upperarm_l")
            at = Vector((0, a.y, a.z)) + 0.262 * Vector((0, kit.math.sin(lean), kit.math.cos(lean))) + (0.253 + 0.078 + spot["l"][0].z + mix(0.016, 0, s)) * fore
            mid = (lean + bend) / 2  # the elbows point square to the arm, towards the feet, all the way
            m = kit.Matrix.Translation(at) @ kit.Matrix((LEFT, LEFT.cross(fore), -fore)).transposed().to_4x4()
            out[bar] = m
            for side in "lr":
                here, thumb = m @ spot[side][0], -(m.to_3x3() @ spot[side][1])
                P.hold(side, here, thumb, Vector((SX[side] * 0.2, -kit.math.cos(mid), kit.math.sin(mid))), blade=(0, 6))
                out[grips[side]] = kit.bar_matrix(here, thumb)
        return out

    held = [kit.Held(s, shafts[s], grips[s]) for s in "lr"] if both else kit.each_held(gear)
    return kit.make(ctx, pose, kit.reps(1.15, 0.15), ["triceps"], ["forearms"] if both else [], P=P, held=held, static=[bench.gear],
                    camera=CAMERA, soft=PADS, allow=[("upperarm", "torso"), ("leg", "torso")])
