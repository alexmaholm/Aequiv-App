"""Leg raises on the back."""
import math

import kit
from floorwork import CAMERA, Supine
from kit import SX, Vector, ease, mix


def raise_legs(ctx):
    lying = Supine(ctx)

    def pose(P, s):
        lying.trunk()
        for side in "lr":
            lying.leg_to(side, 4, mix(9, 86, s), out=5.5, toes=mix(35, 25, s))
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.3, 0.2, 0.2), ["abs"], ["obliques", "quads"], P=lying.P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def flutter(ctx):
    lying = Supine(ctx)

    def pose(P, t):
        lying.trunk(curl=14, neck=8)
        w = math.sin(2 * math.pi * t)
        for side in "lr":
            lying.leg_to(side, 5, 21 + SX[side] * 11 * w, out=5.5, toes=38)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.cycle(0.9), ["abs"], ["quads", "obliques"], P=lying.P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso")])


def reverse_crunch(ctx):
    lying = Supine(ctx)
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l")

    def pose(P, s):
        # the hips curl off the floor: the pelvis turns up and the spine rounds, the shoulders stay
        turn = mix(0, 44, s)
        lying.trunk(pitch=-turn)
        P.spine(turn * 1.05, neck=-turn * 0.05)
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z)))
        for side in "lr":
            lying.leg_to(side, 88, mix(92, 128, s), out=6, toes=20)
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.reps(1.0, 0.25), ["abs"], ["obliques"], P=P, camera=CAMERA, planted=("hand_l", "hand_r"), slack=0.006,
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def v_up(ctx):
    lying = Supine(ctx)
    P = lying.P

    def pose(P, s):
        roll = ease(min(1, s / 0.7))
        rise = ease(max(0, (s - 0.06) / 0.94))
        lying.trunk(curl=mix(8, 40, roll) - 6 * rise, neck=mix(4, 0, s), pitch=mix(0, 40, rise))
        for side in "lr":
            lying.leg_to(side, 4, mix(9, 66, s), out=4, toes=30)
            x = SX[side]
            a = kit.rad(mix(74, -48, s))  # over the head at first, then forward towards the feet
            d = Vector((x * 0.08, math.sin(a), math.cos(a))).normalized()
            P.stretch(side, d, Vector((x, -0.4 + s, 0)))
            fore = (P.head(f"hand_{side}") - P.head(f"lowerarm_{side}")).normalized()
            P.hand(side, fore, Vector((-x, 0, 0)))
        return {}

    return kit.make(ctx, pose, kit.reps(1.1, 0.15, 0.25), ["abs"], ["quads", "obliques"], P=P, camera=CAMERA, planted=(),
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def scissors(ctx):
    """Straight legs just off the floor, crossing over each other in turn."""
    lying = Supine(ctx)

    def pose(P, t):
        lying.trunk(curl=14, neck=8, lift=0.005)  # the thighs that cross fold the shorts a little further down
        for side in "lr":
            lying.leg_to(side, 4, 23 + SX[side] * 11.5 * math.sin(2 * math.pi * t), out=4.0 + 11.5 * math.cos(4 * math.pi * t), toes=38, knee_to=Vector((SX[side] * 0.4, 0, 1)))
        lying.arms_beside()
        return {}

    return kit.make(ctx, pose, kit.cycle(1.9), ["abs"], ["quads", "adductors", "obliques"], P=lying.P, camera=CAMERA, planted=("hand_l", "hand_r"),
                    slack=0.006, allow=[("upperarm", "torso"), ("leg", "torso"), ("thigh", "thigh")])


def dragon_flag(ctx):
    """On a bench, the hands on a bar behind the head: the whole body, stiff, is lowered from the shoulders."""
    import equipment
    top = 0.44
    lying = Supine(ctx, top=top, press=0.012, finger="grip")
    P = lying.P
    lying.trunk()
    ground = P.head("upperarm_l").copy()
    crown = max(p.y for p in lying.skin.points("head"))
    at = Vector((0, crown + 0.10, top + 0.075))
    tube = equipment.tube
    bar = tube("Shaft", (-0.25, at.y, at.z), (0.25, at.y, at.z), equipment.BAR_RADIUS, "iron")
    bench = equipment.group("Bench", [
        equipment.block("Seat", (0.30, crown + 0.06 + 0.62, 0.08), (0, (crown + 0.06 - 0.62) / 2, top - 0.04)), bar,
        *[tube("Post", (x, at.y, at.z), (x, at.y, top - 0.10), 0.014, "iron") for x in (-0.245, 0.245)], tube("Beam", (-0.245, at.y, top - 0.10), (0.245, at.y, top - 0.10), 0.018),
        tube("Beam", (0, -0.52, top - 0.11), (0, at.y, top - 0.11), 0.03), *[tube("Leg", (0, y, top - 0.11), (0, y, 0.03), 0.03) for y in (-0.45, at.y - 0.10)],
        *[tube("Foot", (-0.26, y, 0.026), (0.26, y, 0.026), 0.026) for y in (-0.45, at.y - 0.10)]])
    grip = equipment.group("Grip", [], at=at)

    def pose(P, s):
        turn = mix(62, 9, s)
        lying.trunk(pitch=-turn)
        P.spine(0.42 * turn, neck=0.50 * turn)  # the upper back and the head stay on the bench
        now = P.head("upperarm_l")
        P.shift("pelvis", Vector((0, ground.y - now.y, ground.z - now.z + 0.004 * turn / 62)))
        for side in "lr":
            lying.leg_to(side, 3, turn * 0.97, out=2.5, toes=34)
        for side in "lr":
            x = SX[side]
            P.hold(side, at + Vector((x * 0.165, 0, 0)), Vector((-x, 0, 0)), Vector((x * 0.35, 0.1, 1)), blade=(16, 0))
        return {}

    held = [kit.Held("l", bar, grip, 0.165), kit.Held("r", bar, grip, -0.165)]
    return kit.make(ctx, pose, kit.reps(1.7, 0.15, 0.15), ["abs"], ["obliques", "lats", "quads"], P=P, held=held, static=[bench], camera=CAMERA, planted=(),
                    soft={"Seat": 0.045}, allow=[("upperarm", "torso"), ("leg", "torso"), ("upperarm", "head"), ("arm", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key == "legraise.scissors.none":
        return scissors(ctx)
    if key == "legraise.dragonflag.none":
        return dragon_flag(ctx)
    if key == "legraise.vup.none":
        return v_up(ctx)
    if key == "legraise.base.none":
        return raise_legs(ctx)
    if key == "legraise.flutter.none":
        return flutter(ctx)
    if key == "legraise.revcrunch.none":
        return reverse_crunch(ctx)
    raise NotImplementedError(f"{key}: not made yet")
