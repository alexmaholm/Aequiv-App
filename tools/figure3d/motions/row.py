"""Bent-over rows: the trunk is still, the elbows drive back past the ribs."""
import equipment
import kit
from kit import LEFT, SX, UP, Vector, mix, mixv

CAMERA = Vector((-3.2, -2.5, 1.35))  # higher and more from the side: the back shows
WORK = ["lats", "upper_back"]
HELP = ["biceps", "delt_rear", "lower_back"]


def stance(P, back, lean, knee, width=0.15, toes=12):
    kit.knee_bend(P, back, lean, knee, width, toes, gaze=0.55 * lean)


def barbell(ctx, lean=56, under=False, half=0.29, top=(-0.215, 1.115)):
    """`top` is where on the approved stance's front (y, z) the bar meets the belly."""
    P = kit.Poser(ctx.rig)
    shape = kit.Shape(ctx, P)
    bar = equipment.barbell(plate=0.2)
    touch = (0, shape.front(top[1], 0.2) - equipment.BAR_RADIUS - 0.012, top[1])

    def pose(P, s):
        def place(back):
            stance(P, back, lean, 28)
            sh = (P.head("upperarm_l") + P.head("upperarm_r")) / 2
            low = Vector((0, sh.y - 0.02, sh.z - kit.math.sqrt(0.620 ** 2 - (half - 0.205) ** 2)))
            high = kit.on_body(P, "spine_01", touch)
            at = low.lerp(high, s)
            at.y = kit.soft_min(at.y, shape.leg_front(P, at.z, 0.03) - equipment.BAR_RADIUS - 0.012)
            shrugged = (mix(-2, 0, s), mix(12, -13, s))
            m = kit.on_bar(P, at, half, mixv((0.8, 0.9, 0.1), (0.42, 0.5, 1), s), thumbs_in=not under, blade=shrugged)
            return {bar: m}, [(50, at)]
        return kit.balanced(P, place)

    return kit.make(ctx, pose, kit.reps(1.0, 0.35), WORK, HELP, P=P, held=kit.bar_held(bar, half), camera=CAMERA,
                    allow=[("upperarm", "torso"), ("leg", "torso")], load=lambda d: [(50, d[bar].translation)])


def one_arm(ctx, bell):
    """One knee and one hand on a bench, the back level; the free arm rows the weight to the hip."""
    import hands
    P = kit.Poser(ctx.rig)
    hands.use(P, "flat", sides="l")
    skin = kit.Skin(ctx, P)
    kit.palm(P, "l", Vector((0.3, -0.35, 1.2)), Vector((1, 0.5, 0)))
    wrist = skin.under("hand_l", *kit.HAND) - 0.001
    top, x0 = 0.44, 0.13
    bench = equipment.group("Bench", [equipment.block("Seat", (0.29, 1.18, 0.08), (x0, -0.28, top - 0.04)),
                                      equipment.tube("Beam", (x0, -0.78, top - 0.11), (x0, 0.22, top - 0.11), 0.028),
                                      *[equipment.tube("Leg", (x0, y, top - 0.11), (x0, y, 0.03), 0.026) for y in (-0.70, 0.14)],
                                      *[equipment.tube("Foot", (x0 - 0.17, y, 0.026), (x0 + 0.17, y, 0.026), 0.026) for y in (-0.70, 0.14)]])
    gear = equipment.kettlebell() if bell == "kettlebell" else equipment.dumbbell()
    rest = [0.075, 0.05]  # the knee and the ankle over the pad, found below
    slope = kit.rad(24)

    def stand():
        P.reset()
        thigh, arm = P.length["thigh_l"], 0.992 * (P.length["upperarm_l"] + P.length["lowerarm_l"])
        hip = Vector((0.0, 0, top + rest[0] + thigh * kit.math.cos(slope)))
        want = top + wrist + arm - hip.z  # the shoulders sit where a straight supporting arm puts them
        trunk, behind = 0.476, 0.031
        pitch = 90 - kit.math.degrees(kit.math.asin((want - behind) / trunk))
        P.hips(hip, pitch=pitch)
        P.gaze(68)
        knee = Vector((0.115, -thigh * kit.math.sin(slope), top + rest[0]))
        rise = rest[1] - rest[0]
        ankle = knee + Vector((0, kit.math.sqrt(P.length["calf_l"] ** 2 - rise ** 2), rise))
        P.leg("l", ankle, Vector((0, -1, -0.3)))
        P.foot("l", 0, 148)
        P.leg("r", Vector((-0.27, 0.02, kit.ANKLE)), Vector((-0.1, -1, 0.1)))
        P.foot("r", 14)
        a = P.head("upperarm_l")
        kit.palm(P, "l", Vector((a.x + 0.01, a.y - 0.01, top + wrist)), Vector((0.5, 1, 0)), 6, blade=(0, 0))

    for _ in range(3):
        stand()
        rest[0] += top - 0.004 - skin.low("thigh_l", "calf_l")
        rest[1] += top - 0.002 - skin.low("foot_l", "ball_l")

    def pose(P, s):
        stand()
        a = P.head("upperarm_r")
        low = Vector((a.x - 0.01, a.y - 0.03, a.z - 0.595))
        high = Vector((a.x - 0.075, a.y + 0.175, a.z - 0.275))
        at = low.lerp(high, s) + Vector((0, -0.03, 0)) * kit.math.sin(kit.math.pi * s)
        P.hold("r", at, kit.FORWARD, mixv((-0.5, 1, 0), (-0.12, 0.7, 1), s), blade=(0, mix(10, -12, s)))
        return {gear: kit.bar_matrix(at, kit.FORWARD)}

    work, helping = [f"{m}@r" for m in WORK], ["biceps@r", "delt_rear@r"]
    return kit.make(ctx, pose, kit.reps(1.0, 0.35), work, helping, P=P, held=[kit.Held("r", equipment.parts(gear)[0], gear)], static=[bench],
                    camera=Vector((-3.2, -2.3, 1.35)), planted=("foot_r", "hand_l"), on={"hand_l": top}, slack=0.006, soft={"Seat": 0.012},
                    allow=[("upperarm", "torso"), ("leg", "torso")])


def build(entry, ctx):
    key = entry["key"]
    if key in ("row.base.dumbbell", "row.base.kettlebell"):
        return one_arm(ctx, key.rsplit(".", 1)[1])
    if key == "row.base.barbell":
        return barbell(ctx)
    raise NotImplementedError(f"{key}: not made yet")
