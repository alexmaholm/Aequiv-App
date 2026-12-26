"""The ab wheel: from the knees, the wheel rolls out until the body is long and just over the floor."""
import math

import equipment
import kit
from floorwork import CAMERA, Kneeling
from kit import LEFT, SX, Vector, mix

RADIUS = 0.085


def build(entry, ctx):
    if entry["key"] != "rollout.base.wheel":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    body = Kneeling(ctx, width=0.13)
    P, tube = body.P, equipment.tube
    wheel = equipment.group("Wheel", [tube("Shaft", (-0.165, 0, 0), (0.165, 0, 0), equipment.BAR_RADIUS, "iron"), tube("Tyre", (-0.022, 0, 0), (0.022, 0, 0), RADIUS, "rubber", 96),
                                      *[tube("Hub", (s * 0.026, 0, 0), (s * 0.022, 0, 0), 0.050, "steel", 48) for s in (1, -1)], *[tube("Mark", (-0.0235, 0.066 * math.sin(a), 0.066 * math.cos(a)), (0.0235, 0.066 * math.sin(a), 0.066 * math.cos(a)), 0.007, "steel") for a in (0, 2.094, 4.189)]])
    half, reach = 0.112, []

    def pose(P, s):
        body.pose(back=mix(12, -54, s), pitch=mix(82, 97, s), spine=0)
        P.spine(mix(16, 5, s), neck=mix(-10, -16, s))
        a = P.head("upperarm_l")
        arm = 0.985 * (P.length["upperarm_l"] + P.length["lowerarm_l"]) + 0.075
        side = a.x - half
        y = a.y - math.sqrt(max(0.0, arm ** 2 - side ** 2 - (a.z - RADIUS) ** 2)) * mix(0.55, 1.0, min(1, 3 * s))
        at = Vector((0, y, RADIUS + 0.001))
        kit.on_bar(P, at, half, (0.7, 0.3, mix(-0.2, -0.8, s)), blade=(mix(2, 16, s), 6))
        reach.append(y) if not reach else None
        return {wheel: kit.Matrix.Translation(at) @ kit.Matrix.Rotation((y - reach[0]) / RADIUS, 4, "X")}

    return kit.make(ctx, pose, kit.reps(1.7, 0.15, 0.2), ["abs"], ["lats", "obliques", "delt_front"], P=P, held=kit.bar_held(wheel, half), camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("upperarm", "head")])
