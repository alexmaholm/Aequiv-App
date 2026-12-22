"""Front crawl: one arm pulls back under the surface while the other swings forward over it."""
import math

import numpy as np

import hands
import keys
import kit
from gait import CAMERA, TOUCH
from kit import SX, Vector, rad
from machines import leg_by, sagittal
from motions.getup import look, place

ROUND, KICKS, ROLL = 2.0, 3, 30.0  # seconds for both arms, kicks per leg in that time, degrees the shoulders roll
HIP, SURFACE = (0, 0.12, 0.72), 0.775
# Over the round of one arm: the wrist ahead of, outside and over its shoulder, the elbow's side, and where the fingers and
# the palm point, all as (out, ahead, up). 0 is the hand going in, 0.4 the pull, 0.78 the high elbow over the water.
STROKE = {
    "wrist": {0: (0.03, 0.47, -0.05), 0.12: (0.0, 0.50, -0.12), 0.27: (0.04, 0.33, -0.36), 0.40: (-0.06, 0.0, -0.44), 0.55: (0.02, -0.42, -0.16), 0.64: (0.07, -0.44, 0.02), 0.78: (0.28, -0.05, 0.05), 0.90: (0.13, 0.30, 0.04)},
    "elbow": {0: (0.7, 0, 0.7), 0.12: (0.8, 0, 0.6), 0.27: (0.9, 0.3, 0.5), 0.40: (1, 0.2, 0.1), 0.55: (0.8, 0, 0.8), 0.64: (0.5, 0, 1), 0.78: (0.35, -0.1, 1), 0.90: (0.6, -0.1, 0.9)},
    "along": {0: (0, 0.97, -0.25), 0.12: (0, 1, -0.12), 0.27: (0, 0.45, -0.9), 0.40: (-0.25, 0, -1), 0.55: (0, -0.6, -0.8), 0.64: (0, -0.85, -0.5), 0.78: (0, 0.35, -0.95), 0.90: (0, 0.9, -0.42)},
    "palm": {0: (0, -0.25, -0.97), 0.12: (0, -0.12, -1), 0.27: (0, -0.9, -0.45), 0.40: (0, -1, 0), 0.55: (-0.2, -0.8, 0.6), 0.64: (-0.75, -0.3, 0.5), 0.78: (-0.4, -0.9, -0.3), 0.90: (0, -0.42, -0.9)},
}


WAVES = np.array([(0.0, 2 * math.pi / 0.62, 0.010, 0.0), (2.2, 2 * math.pi / 0.41, 0.006, 1.3), (-4.6, 2 * math.pi / 0.85, 0.008, 2.1)])
PATCH, MIDDLE = (0.92, 1.62), 0.16  # the surface fades to nothing this far out, so it has no shape of its own
BLUE, THICK = np.array((0.10, 0.36, 0.58)), 0.58


def water(turn, eye, rays, light, whole, cover, place):
    """Lay the surface over the finished picture, in front of what is under it and behind what is above. Worked out for
    each pixel, since a see-through surface comes out speckled from the renderer. `turn` is how far the waves have gone;
    the light is as the picture holds it, already weighed by how much of the pixel it fills."""
    kx, ky, high, start = WAVES.T
    far = (SURFACE - eye[2]) / np.minimum(rays[..., 2], -1e-3)
    for _ in range(3):  # where the look meets the waves
        x, y = (eye[i] + far * rays[..., i] for i in (0, 1))
        phase = x[..., None] * kx + y[..., None] * ky + start - turn
        far = (SURFACE + (high * np.cos(phase)).sum(-1) - eye[2]) / np.minimum(rays[..., 2], -1e-3)
    slope = high * np.sin(phase)
    up = np.stack([(slope * kx).sum(-1), (slope * ky).sum(-1), np.ones_like(x)], -1)
    facing = np.clip(-(up * rays).sum(-1) / np.linalg.norm(up, axis=-1), 0, 1)
    shine = 0.75 * (1 - facing) ** 5  # the lower it is seen, the more of the bright room it mirrors
    edge = np.clip((1 - np.hypot(x / PATCH[0], (y - MIDDLE) / PATCH[1])) / 0.42, 0, 1)
    thick = THICK * edge * edge * (3 - 2 * edge) * (rays[..., 2] < -1e-3)
    glow = (thick * (1 - shine))[..., None] * BLUE + (thick * shine)[..., None] * 0.92
    under = np.clip((((place - eye) * rays).sum(-1) - far) / 0.012 + 0.5, 0, 1) * (cover > 0.01)  # 1 where the body is behind the surface
    return light * (1 - thick * under)[..., None] + glow * (under * cover + 1 - cover)[..., None], whole + thick * (1 - whole)


def crawl(ctx):
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat")
    arm = keys.tracks(STROKE)
    curve = keys.pulse(ROUND, keys.track({0: 0.85, 0.25: 1.0, 0.5: 0.85, 0.75: 1.0}))

    def pose(P, t):
        own = {"r": (t + 0.80) % 1.0, "l": (t + 0.30) % 1.0}  # the picture the clip starts with: the right elbow high over the water
        tilt = rad(ROLL * math.cos(2 * math.pi * (own["r"] - 0.78)))
        side = lambda share: (math.cos(share * tilt), 0, -math.sin(share * tilt))
        place(P, HIP, ((0, -1, 0.02), side(0.55)), ((0, -1, 0.05), side(1.0)))
        look(P, (0, -0.55, -0.85))
        for s, half in (("l", 0.0), ("r", math.pi)):
            beat = 2 * math.pi * KICKS * t + half
            down = 3 + 9 * math.sin(beat)
            leg_by(P, s, sagittal(-90 + down) + Vector((SX[s] * 0.02, 0, 0)), sagittal(-90 + down - 14 - 12 * math.cos(beat)), point=48)
            v = arm(own[s])
            way = lambda d: Vector((SX[s] * d[0], -d[1], d[2]))
            P.arm(s, P.head(f"upperarm_{s}") + way(v["wrist"]), way(v["elbow"]))
            along, palm = way(v["along"]).normalized(), way(v["palm"])
            P.hand(s, along, (palm - palm.dot(along) * along).normalized())
        return {}

    clip = kit.make(ctx, pose, curve, ["back", "shoulders"], ["chest", "triceps", "core", "glutes"], P=P, planted=(), camera=CAMERA, jerk=keys.FLING, flies=True, allow=[*TOUCH, ("arm", "torso"), ("leg", "leg")])
    clip.over = lambda frame, *picture: water(2 * math.pi * (frame - 1) / len(curve), *picture)
    return clip
