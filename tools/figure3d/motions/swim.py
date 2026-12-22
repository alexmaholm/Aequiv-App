"""Front crawl: one arm pulls back under the surface while the other swings forward over it."""
import math

import bpy
import numpy as np

import hands
import keys
import kit
from gait import CAMERA, TOUCH
from kit import SX, Vector, rad
from machines import leg_by, sagittal
from motions.getup import look, place

ROUND, KICKS, ROLL = 2.0, 3, 30.0  # seconds for both arms, kicks per leg in that time, degrees the shoulders roll
HIP, SURFACE = (0, 0.12, 0.60), 0.655
# Over the round of one arm: the wrist ahead of, outside and over its shoulder, the elbow's side, and where the fingers and
# the palm point, all as (out, ahead, up). 0 is the hand going in, 0.4 the pull, 0.78 the high elbow over the water.
STROKE = {
    "wrist": {0: (0.03, 0.47, -0.05), 0.12: (0.0, 0.50, -0.12), 0.27: (0.04, 0.33, -0.36), 0.40: (-0.06, 0.0, -0.44), 0.55: (0.02, -0.42, -0.16), 0.64: (0.07, -0.44, 0.02), 0.78: (0.28, -0.05, 0.05), 0.90: (0.13, 0.30, 0.04)},
    "elbow": {0: (0.7, 0, 0.7), 0.12: (0.8, 0, 0.6), 0.27: (0.9, 0.3, 0.5), 0.40: (1, 0.2, 0.1), 0.55: (0.8, 0, 0.8), 0.64: (0.5, 0, 1), 0.78: (0.35, -0.1, 1), 0.90: (0.6, -0.1, 0.9)},
    "along": {0: (0, 0.97, -0.25), 0.12: (0, 1, -0.12), 0.27: (0, 0.45, -0.9), 0.40: (-0.25, 0, -1), 0.55: (0, -0.6, -0.8), 0.64: (0, -0.85, -0.5), 0.78: (0, 0.35, -0.95), 0.90: (0, 0.9, -0.42)},
    "palm": {0: (0, -0.25, -0.97), 0.12: (0, -0.12, -1), 0.27: (0, -0.9, -0.45), 0.40: (0, -1, 0), 0.55: (-0.2, -0.8, 0.6), 0.64: (-0.75, -0.3, 0.5), 0.78: (-0.4, -0.9, -0.3), 0.90: (0, -0.42, -0.9)},
}


def water(half=(0.92, 1.62), middle=0.16):
    """A patch of the surface with small waves that move past; it fades to nothing at the edge, so it has no shape of its own."""
    nx, ny = 70, 120
    x, y = np.meshgrid(np.linspace(-half[0], half[0], nx), np.linspace(-half[1], half[1], ny))
    waves = [(0.0, 2 * math.pi / 0.62, 0.010, 0.0), (2.2, 2 * math.pi / 0.41, 0.006, 1.3), (-4.6, 2 * math.pi / 0.85, 0.008, 2.1)]
    high = lambda turn: sum(a * np.cos(kx * x + ky * y + p + turn) for kx, ky, a, p in waves)
    flat = lambda z: np.stack((x, y + middle, SURFACE + z), -1).reshape(-1, 3)
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new("Water")
    me.from_pydata(flat(0 * x).tolist(), [], faces)
    r = np.sqrt((x / half[0]) ** 2 + (y / half[1]) ** 2).reshape(-1)
    me.attributes.new("fade", "FLOAT", "POINT").data.foreach_set("value", np.clip((1 - r) / 0.42, 0, 1) ** 1.3)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Water", me)
    bpy.context.collection.objects.link(ob)
    ob.shape_key_add(name="flat")
    for name, turn in (("cos", 0.0), ("sin", -math.pi / 2)):  # a wave that travels is a sum of two that stand
        k = ob.shape_key_add(name=name)
        k.slider_min, k.slider_max = -1.0, 1.0
        k.data.foreach_set("co", flat(high(turn)).astype(np.float32).ravel())
    m = bpy.data.materials.new("Water")
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader, fade, thin = nodes["Principled BSDF"], nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeMath")
    shader.inputs["Base Color"].default_value = (0.23, 0.47, 0.66, 1)
    shader.inputs["Roughness"].default_value = 0.12
    fade.attribute_name, thin.operation = "fade", "MULTIPLY"
    thin.inputs[1].default_value = 0.46
    link(fade.outputs["Fac"], thin.inputs[0])
    link(thin.outputs[0], shader.inputs["Alpha"])
    me.materials.append(m)
    return ob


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
    sheet = water()  # not among the clip's equipment: the body goes through it, and the picture is framed round the body
    for f in range(1, len(curve) + 1):
        for name, wave in (("cos", math.cos), ("sin", math.sin)):
            k = sheet.data.shape_keys.key_blocks[name]
            k.value = wave(2 * math.pi * (f - 1) / len(curve))
            k.keyframe_insert("value", frame=f)
    return clip
