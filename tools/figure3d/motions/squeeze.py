"""Hand grippers: both fists squeeze the two handles of a spring together, hold, and let them open again."""
import bpy

import equipment
import hands
import kit
from kit import SX, Matrix, Vector, mix, rad

THICK, COIL, OPEN = 0.009, 0.070, 25.0  # a handle's radius, the spring's place over the middle of the fist, degrees open


def ring(name, x, z):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.0155, minor_radius=0.0032, major_segments=40, minor_segments=12, location=(x, 0, z))
    return equipment._finish(bpy.context.object, name, "steel", 0)


def gripper(side):
    """Two roots with the thumb end along X: the half in the palm with the spring, and the half under the fingers, which
    turns about the spring."""
    half = lambda y: [equipment.tube("Handle", (-0.066, y, 0), (0.044, y, 0), THICK, "rubber"), equipment.tube("Wire", (0.040, y, 0), (COIL, 1.7 * y, 0), 0.0032)]
    return (equipment.group(f"Gripper_{side}", [*half(-THICK), *[ring("Spring", COIL, z) for z in (-0.0065, 0, 0.0065)]]),
            equipment.group(f"Lever_{side}", half(THICK)))


def grippers(ctx):
    P, gear = kit.Poser(ctx.rig), {s: gripper(s) for s in "lr"}
    spring = Matrix.Translation((COIL, 0, 0))

    def pose(P, s):
        out = {}
        kit.stand(P)
        hands.blend(P, "flat", "grip", mix(0.70, 0.96, s))
        for side in "lr":
            x = SX[side]
            thumb = Vector((x * 0.10, 0.30, 1)).normalized()
            at = P.hold(side, Vector((x * 0.250, -0.335, 1.190)), thumb, Vector((x * 0.80, 0.5, -1)), blade=(0, 4)).translation
            inward = Vector((-x, 0, 0))
            y = (inward - inward.dot(thumb) * thumb).normalized()
            m = Matrix((thumb, y, thumb.cross(y))).transposed().to_4x4()
            m.translation = at
            still, lever = gear[side]
            out[still] = m
            out[lever] = m @ spring @ Matrix.Rotation(rad(-OPEN * (1 - s)), 4, "Z") @ spring.inverted()
        return out

    return kit.make(ctx, pose, kit.reps(0.55, 0.9, 0.35), ["forearms"], ["biceps"], P=P, soft={"Wire": 0.006, "Spring": 0.004})
