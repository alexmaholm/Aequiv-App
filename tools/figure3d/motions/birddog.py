"""Bird dog: on all fours, the opposite arm and leg stretch out level with the back; then the other pair."""
import math

import kit
from kit import FORWARD, SX, Vector, ease, mix
from motions.quadkick import CAMERA, Fours


def build(entry, ctx):
    if entry["key"] not in ("birddog.base.none", "birddog.hold.none"):
        raise NotImplementedError(f"{entry['key']}: not made yet")
    # each side's share of its half: out by `there`, held until `back`
    held = entry["key"] == "birddog.hold.none"
    seconds, there, back = (8.0, 0.21, 0.76) if held else (5.0, 0.32, 0.62)
    fours = Fours(ctx)

    def pose(P, t):
        arm = "r" if t < 0.5 else "l"
        leg = "l" if arm == "r" else "r"
        t = (t % 0.5) * 2
        u = ease(t / there) if t < there else 1 - ease((t - back) / there) if t > back else 1.0
        if held and there < t < back:  # a breath
            u -= 0.008 * math.sin(math.pi * (t - there) / (back - there)) ** 2
        fours.pose(lean=-SX[leg] * 0.015 * u)
        # the leg: the knee leaves the floor and the whole leg straightens behind
        if u > 0:
            home = P.head(f"foot_{leg}") - P.head(f"thigh_{leg}")
            far = 0.994 * (P.length["thigh_l"] + P.length["calf_l"]) * Vector((SX[leg] * 0.01, 1, 0.02)).normalized()
            P.leg(leg, P.unfold("leg", leg, home, far, u), Vector((0, -1, mix(-0.3, -1, u))))
            P.foot(leg, 0, mix(148, 100, u))
            # the arm: forward past the head, the thumb up at the end
            x = SX[arm]
            home, down = P.head(f"hand_{arm}") - P.head(f"upperarm_{arm}"), P.bladed
            carried = {n: P.M["spine_03"] @ P.base["spine_03"].inverted() @ P.base[n] for n in P.below[f"clavicle_{arm}"]}
            P.M.update(carried)
            P.stretch(arm, Vector((x * 0.10, -1, 0.10)), Vector((x * 0.7, 0.2, -0.8)))
            far, out = P.head(f"hand_{arm}") - P.head(f"upperarm_{arm}"), P.bladed
            P.M.update(carried)
            P.blade(arm, *(mix(a, b, u) for a, b in zip(down, out)))
            P.limb("arm", arm, P.unfold("arm", arm, home, far, u, bend=30), Vector((x * mix(0.5, 0.7, u), mix(1, 0.2, u), mix(0, -0.8, u))))
            fore = (P.head(f"hand_{arm}") - P.head(f"lowerarm_{arm}")).normalized()
            P.hand(arm, kit.mixv(kit.Quaternion(kit.DOWN, kit.rad(x * 6)) @ FORWARD, fore, u), kit.mixv(kit.DOWN, (-x, 0, -0.35), u))
        return {}

    return kit.make(ctx, pose, kit.cycle(seconds), ["core", "lower_back", "glutes"], ["shoulders", "hams"], P=fours.P, camera=CAMERA,
                    planted=(), allow=[("upperarm", "torso"), ("leg", "torso")])
