"""Calf raises: straight legs, the heels rise and the body goes straight up over the balls of the feet."""
import hands
import kit
from kit import FORWARD, SX, Vector, direction, mix

CAMERA = Vector((-3.5, -2.3, 0.4))
WIDTH = 0.135


def on_step(ctx, one):
    """The balls of the feet on a step, the heels from under its edge to high up: `one` leg with a hand on a post, or both
    under the shoulder pads of a machine."""
    import equipment
    from machines import Ride
    P = kit.Poser(ctx.rig)
    tube, block = equipment.tube, equipment.block
    high, toes = 0.13 if one else 0.10, 6
    kit.stand(P, 0.105 if one else WIDTH, toes)
    ball = {s: P.head(f"ball_{s}") + Vector((0, 0, high)) for s in "lr"}
    edge = ball["r"].y + 0.045  # the step ends just behind the balls of the feet

    def body(s):
        pitch = mix(-15, 36, s)
        lift = 0.008 * max(0.0, pitch) / 40 + 0.0025 * max(0.0, -pitch) / 15  # rolling on to the toes, or over the edge, lifts the joint a little
        at = {side: p + lift * kit.UP for side, p in ball.items()}

        def place(back):
            P.hips((0, back, kit.HIP))
            ankle = P.ankle_on_toes("r", at["r"], pitch, toes)
            over = -0.075 if one else 0.0  # the hips over the leg that works
            up = kit.leg_height(P, back - ankle.y, abs(ankle.x) - 0.105 + (over if one else 0))
            lean = kit.math.degrees(kit.math.atan2(ankle.y - back, up))
            P.hips((over, back, ankle.z + up - 0.004), pitch=max(0.0, lean) * s, roll=0)
            P.on_toes("r", at["r"], pitch, toes)
            if one:  # the free foot hangs behind the other
                a = P.head("thigh_l")
                P.leg("l", a + Vector((0.0, 0.10, -0.52)) + Vector((-0.02, 0.24, -0.06)), FORWARD)
                P.foot("l", 4, 62)
            else:
                P.on_toes("l", at["l"], pitch, toes)
            return {}, ()
        return kit.balanced(P, place, ball["r"].y + 0.012)

    if one:
        hands.use(P, "loose", sides="r")
        post = Vector((0.40, ball["r"].y - 0.20, 1.36))  # within reach when the body is up as well
        shaft = tube("Shaft", (post.x, post.y, high), (post.x, post.y, 1.62), 0.019, "steel")
        frame = [shaft, block("Step", (0.86, 0.36, high), (0.06, edge - 0.18, high / 2), "steel", 0.008)]
        held = [kit.Held("l", shaft, equipment.group("Grip", [], at=post))]
        held[0].root.matrix_world = kit.bar_matrix(post, kit.UP)
    else:
        body(0.5)
        skin = kit.Skin(ctx, P)
        a = P.head("upperarm_l")
        top = max(p.z for p in skin.points("spine", "clavicle", "upperarm") if abs(p.x - 0.145) < 0.035 and abs(p.y - a.y) < 0.06)
        axle, pads, shaft = (a.y + 0.66, a.z - 0.02), {}, {}
        for side in "lr":
            m = lambda x, y, z: (SX[side] * x, a.y + y, top + z)
            shaft[side] = tube("Handle", m(0.245, -0.345, -0.074), m(0.245, -0.209, -0.013), equipment.BAR_RADIUS, "iron")
            pads[side] = Ride(P, "spine_03", [block("Pad", (0.10, 0.21, 0.055), m(0.145, 0.0, 0.024)), tube("Bracket", m(0.145, 0.06, 0.055), m(0.145, 0.20, 0.055), 0.018),
                                              tube("Bracket", m(0.145, -0.08, 0.055), m(0.245, -0.202, -0.006), 0.013), equipment.ball("Joint", 0.0165, m(0.245, -0.205, -0.010), "iron"), shaft[side]], [((SX[side] * 0.145, *axle), m(0.145, 0.19, 0.055), 0.022)], name=f"Pad_{side}")
        grip = Vector((0.245, a.y - 0.282, top - 0.046))  # the handles point ahead, square to the forearms
        thumb = Vector((0, 0.136, 0.061)).normalized()
        frame = [block("Step", (0.52, 0.30, high), (0, edge - 0.15, high / 2), "steel", 0.008), tube("Post", (0, axle[0] + 0.06, 0.03), (0, axle[0] + 0.06, axle[1] + 0.10), 0.036),
                 tube("Axle", (-0.17, *axle), (0.17, *axle), 0.026, "iron"), tube("Foot", (-0.32, axle[0] + 0.06, 0.026), (0.32, axle[0] + 0.06, 0.026), 0.026),
                 tube("Beam", (0, axle[0] + 0.06, 0.026), (0, edge - 0.1, 0.026), 0.026), block("Stack", (0.26, 0.15, 0.62), (0, axle[0] + 0.17, 0.34), "rubber", 0.008)]
        grips = {s: equipment.group(f"Grip_{s}", []) for s in "lr"}
        held = [kit.Held(s, shaft[s], grips[s]) for s in "lr"]
    frame = equipment.group("Machine", frame)

    def pose(P, s):
        out = body(s)
        if one:
            P.hold("l", post, kit.UP, Vector((0.7, 0.5, -0.8)))
            fore = direction(9, 10, "r")
            P.limb("arm", "r", P.head("upperarm_r") + 0.266 * direction(13, 0, "r") + 0.256 * fore, kit.BACK)
            P.hand("r", fore, kit.LEFT)
            return out
        for side in "lr":
            here = pads[side].lay()
            m, mirror = here[pads[side].root], Vector((SX[side] * grip.x, grip.y, grip.z))
            P.hold(side, m @ mirror, m.to_3x3() @ thumb, Vector((SX[side] * 0.35, -0.3, -1)))
            out |= {**here, grips[side]: kit.bar_matrix(m @ mirror, m.to_3x3() @ thumb)}
        return out

    side, stands = "@r" if one else "", ("ball_r",) if one else ("ball_l", "ball_r")
    return kit.make(ctx, pose, kit.reps(1.0, 0.45), ["calves" + side], ["shins" + side], P=P, held=held, static=[frame], camera=Vector((-3.4, -2.5, 0.5)),
                    planted=stands, on=dict.fromkeys(stands, high), slack=0.012, soft={"Pad": 0.02, "Handle": 0.004}, allow=[("upperarm", "torso"), ("leg", "leg")])


def build(entry, ctx):
    if entry["key"] == "calf.legpresscalf.none-machine":
        from motions.legpress import build as press
        return press(entry, ctx)
    if entry["key"] in ("calf.oneleg.none", "calf.base.none-machine"):
        return on_step(ctx, one=entry["key"] == "calf.oneleg.none")
    if entry["key"] != "calf.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P = kit.Poser(ctx.rig)
    hands.use(P, "loose")
    ball = {s: None for s in "lr"}
    kit.stand(P, WIDTH, 6)
    for side in "lr":
        ball[side] = P.head(f"ball_{side}")
    ground = ball["l"].z

    def pose(P, s):
        pitch = mix(0, 40, s)
        for side in "lr":
            ball[side].z = ground + 0.008 * s  # rolling on to the toes lifts the joint a little

        def place(back):
            P.hips((0, back, kit.HIP))
            ankle = P.ankle_on_toes("l", ball["l"], pitch, 6)  # where the heels' lift takes it; the hips ride on it
            up = kit.leg_height(P, back - ankle.y, ankle.x - 0.105)
            lean = kit.math.degrees(kit.math.atan2(ankle.y - back, up))  # the body stays one straight line
            P.hips((0, back, ankle.z + up - mix(0.005, 0, s)), pitch=max(0.0, lean) * s)
            for side in "lr":
                P.on_toes(side, ball[side], pitch, 6)
                fore = direction(7, 6, side)
                P.limb("arm", side, P.head(f"upperarm_{side}") + 0.266 * direction(11, 0, side)
                       + 0.256 * fore, kit.BACK)
                P.hand(side, fore, -SX[side] * kit.LEFT)
            return {}, ()
        aim = mix(mix(kit.MIDFOOT, ball["l"].y, 0.5), ball["l"].y, kit.ease(s * 1.5))
        return kit.balanced(P, place, aim)

    return kit.make(ctx, pose, kit.reps(0.9, 0.45), ["calves"], ["shins"], P=P, camera=CAMERA,
                    planted=("ball_l", "ball_r"), slack=0.012, allow=[("upperarm", "torso")])
