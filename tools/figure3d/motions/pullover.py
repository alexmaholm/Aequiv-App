"""Dumbbell pullover: the shoulder blades across a bench, the weight goes in an arc from over the chest to behind the head."""
import math

import numpy as np

import equipment
import kit
from floorwork import CAMERA
from kit import LEFT, SX, Vector, mix, rad
from motions.hipthrust import EDGE, TOP


def build(entry, ctx):
    if entry["key"] != "pullover.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    skin, tube = kit.Skin(ctx, P), equipment.tube
    bench = equipment.group("Bench", [equipment.block("Seat", (1.0, 0.32, 0.09), (0, EDGE + 0.16, TOP - 0.045)), *[tube("Leg", (x, EDGE + 0.16, TOP - 0.09), (x, EDGE + 0.16, 0.03), 0.028) for x in (-0.36, 0.36)],
                                      *[tube("Foot", (x, EDGE - 0.02, 0.026), (x, EDGE + 0.34, 0.026), 0.026) for x in (-0.36, 0.36)]])
    bell, half = equipment.dumbbell(longer=0.045), 0.045
    along, deep = 0.36, [0.12, 0.12, 0.12]  # how high the hips lie for the blades to rest, at s = 0, 0.5 and 1

    def trunk(s):
        tilt = mix(6, 3, s)
        P.reset()
        d = Vector((0, math.cos(rad(tilt)), math.sin(rad(tilt))))
        up = Vector((0, -d.z, d.y))
        P.hips(Vector((0, EDGE + 0.05, TOP)) + float(np.interp(s, (0, 0.5, 1), deep)) * up - along * d, pitch=-90 + tilt)
        P.spine(mix(-5, 2, s), neck=mix(26, 30, s))
        for side in "lr":
            x = SX[side]
            P.leg(side, Vector((x * 0.17, EDGE - along - 0.47, kit.ANKLE)), Vector((x * 0.20, -0.4, 1)))
            P.foot(side, 12)

    for i in 5 * (0, 1, 2):
        trunk(i / 2)
        deep[i] += TOP - 0.012 - min(p.z for p in skin.points("spine", "clavicle") if EDGE - 0.01 < p.y < EDGE + 0.25)

    def pose(P, s):
        trunk(s)
        blade = (mix(28, 4, s), mix(0, 12, s))
        for side in "lr":
            P.blade(side, *blade)
        a = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
        for side in "lr":
            P.blade(side, -blade[0], -blade[1])
        turn = rad(mix(-8, 84, 1 - s))  # from over the chest to behind the head, a little over level
        at = a + 0.545 * Vector((0, math.sin(turn), math.cos(turn)))
        for side in "lr":
            x = SX[side]
            P.hold(side, at + x * half * LEFT, -x * LEFT, Vector((x * 0.9, 0, 0)) + Vector((0, math.cos(turn), -math.sin(turn))), blade=blade)
        return {bell: kit.bar_matrix(at)}

    return kit.make(ctx, pose, kit.reps(1.4, 0.2), ["lats"], ["chest", "triceps"], P=P, held=[kit.Held(s, equipment.parts(bell)[0], bell, SX[s] * half) for s in "lr"], static=[bench], camera=CAMERA, soft={"Seat": 0.03},
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("upperarm", "head"), ("hand", "hand"), ("hand", "arm"), ("arm", "arm")])
