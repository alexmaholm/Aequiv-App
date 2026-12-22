"""45-degree leg press: lying back in the sled's seat, the feet push the platform up the rails."""
import math

import equipment
import kit
from floorwork import Supine
from kit import Matrix, SX, Vector, mix, rad
from machines import grips

SLOPE = 45.0


def build(entry, ctx):
    if entry["key"] != "legpress.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    top, back = 0.30, 38
    body = Supine(ctx, top=top, press=0.012, finger="grip", y=0.0, angle=back)
    P, skin = body.P, body.skin
    out = Vector((0, -math.cos(rad(SLOPE)), math.sin(rad(SLOPE))))  # the way the platform goes
    up = Vector((0, math.sin(rad(SLOPE)), math.cos(rad(SLOPE))))  # along its face
    near, far = 0.56, 0.935
    lift = 0.10  # the feet stand this much over the line from the hips

    def legs(s):
        for side in "lr":
            x = SX[side]
            hip = P.head(f"thigh_{side}")
            ankle = hip + mix(near, far, s) * out + lift * up
            ankle.x = x * 0.15
            P.leg(side, ankle, Vector((x * 0.25, -0.2, 1)))
            P.foot(side, 8, -(90 + SLOPE))

    body.trunk()
    legs(0)
    face = max((p - P.hip_middle()).dot(out) for p in skin.points("foot", "ball"))
    middle = P.hip_middle() + (face + 0.0165) * out + (lift + 0.05) * up
    plate = equipment.group("Sled", [equipment.block("Platform", (0.56, 0.03, 0.42), (0, 0, 0), "steel", 0.008),
                                     *[equipment.tube("Slide", (x, -0.03, -0.12), (x, -0.03, 0.12), 0.03) for x in (-0.24, 0.24)],
                                     equipment.block("Hub", (0.10, 0.16, 0.08), (0, -0.09, 0), "steel", 0.008),
                                     equipment.tube("Axle", (-0.44, -0.17, 0), (0.44, -0.17, 0), 0.018, "iron"),
                                     *[equipment.tube("Plate", (x - 0.03, -0.17, 0), (x + 0.03, -0.17, 0), 0.135, "rubber", 96) for x in (-0.36, 0.36)]])
    tip = Matrix.Rotation(rad(-SLOPE), 4, "X")  # the platform's face square to the rails
    long = body.long
    meshes, held, hold = grips(P, (0.32, -0.10, top + 0.06), (0, -1, 0.35), (1, 0.6, -0.2))
    foot, head = middle - 0.10 * out - 0.17 * up, middle + 0.66 * out - 0.17 * up
    frame = equipment.group("Machine", [
        equipment.block("Seat", (0.36, 0.34, 0.09), (0, -0.165, top - 0.045)),
        equipment.block("BackPad", (0.36, 0.86, 0.09), Vector((0, 0.0, top)) + long * 0.44 - body.up * 0.045, turn=back),
        *[equipment.tube("Rail", (x, foot.y, foot.z), (x, head.y, head.z), 0.022) for x in (-0.24, 0.24)],
        *[equipment.tube("Post", (x, head.y, head.z), (x, head.y, 0.03), 0.026) for x in (-0.24, 0.24)],
        *[equipment.tube("Foot", (x, head.y - 0.12, 0.026), (x, 0.60, 0.026), 0.026) for x in (-0.24, 0.24)],
        *[equipment.tube("Post", (x, foot.y, foot.z), (x, foot.y, 0.03), 0.022) for x in (-0.24, 0.24)],
        equipment.tube("Cross", (-0.24, head.y, head.z), (0.24, head.y, head.z), 0.022),
        *[equipment.tube("Cross", (-0.24, y, 0.026), (0.24, y, 0.026), 0.022) for y in (-0.16, 0.42)],
        equipment.tube("Leg", (0, -0.16, top - 0.09), (0, -0.16, 0.03), 0.03),
        equipment.tube("Leg", (0, 0.42, top + 0.20), (0, 0.42, 0.03), 0.03),
        *[equipment.tube("Bracket", (x, -0.166, 0.03), (x, -0.166, top + 0.083), 0.016) for x in (-0.32, 0.32)],
        equipment.tube("Cross", (-0.32, -0.166, 0.03), (0.32, -0.166, 0.03), 0.02), *meshes])

    def pose(P, s):
        body.trunk(neck=10)
        legs(s)
        hold()
        at = middle + mix(0, far - near, s) * out
        return {plate: Matrix.Translation(at) @ tip}

    return kit.make(ctx, pose, kit.reps(1.2, 0.3), ["quads", "glutes"], ["hams"], P=P, held=held, static=[frame], planted=(),
                    camera=Vector((-3.5, -1.0, 0.95)), soft={"Seat": 0.04, "BackPad": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso")])
