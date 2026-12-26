"""Standing leg curl: one thigh against a pad, the heel pulls a roller up towards the seat."""
import equipment
import kit
from kit import FORWARD, Vector, mix
from machines import grips, leg_by, lever, sagittal, turned

STEP, LOW, HIGH = 0.10, -7.0, -112.0


def build(entry, ctx):
    if entry["key"] != "standlegcurl.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    P, tube, block = kit.Poser(ctx.rig), equipment.tube, equipment.block
    skin = kit.Skin(ctx, P)

    def stand(s):
        P.reset()
        P.hips((0.012, 0.045, kit.HIP + STEP - 0.012), pitch=15)
        P.gaze(4)
        P.leg("l", Vector((0.125, 0.02, kit.ANKLE + STEP)), FORWARD)
        P.foot("l", 6)
        return leg_by(P, "r", Vector((-1.6, -1, -45)), sagittal(mix(LOW, HIGH, s)), point=mix(4, 12, s))

    knee = stand(0)
    along, square, reach = sagittal(LOW), sagittal(LOW + 90), 0.345
    calf = max((knee - p).dot(square) for p in skin.points("calf_r", "foot_r") if abs((p - knee).dot(along) - reach) < 0.05)
    swing = lever(reach, -(calf + 0.0485), half=0.10, arms=(-0.105,))
    high = 0.80 + STEP
    front = min(p.y for p in skin.points("thigh") if abs(p.z - high) < 0.07)
    post, out = front - 0.24, knee.x - 0.105
    meshes, held, hold = grips(P, (0.20, post + 0.02, 1.16 + STEP), (-1, 0, 0), (0.7, 0.5, -0.8))
    frame = equipment.group("Machine", [
        block("Step", (0.25, 0.46, STEP), (0.145, 0.0, STEP / 2), "steel", 0.008), block("ThighPad", (0.36, 0.08, 0.17), (0, front - 0.034, high)),
        tube("Post", (0, post, 0.03), (0, post, 1.22 + STEP), 0.034), tube("Strut", (0, post, high), (0, front - 0.06, high), 0.024),
        tube("HandleBar", (-0.27, post + 0.02, 1.16 + STEP), (0.27, post + 0.02, 1.16 + STEP), 0.0145, "iron"),
        tube("Foot", (-0.30, post, 0.026), (0.30, post, 0.026), 0.026), tube("Beam", (0, post, 0.026), (0, 0.42, 0.026), 0.026),
        tube("Foot", (-0.26, 0.42, 0.026), (0.26, 0.42, 0.026), 0.026),
        tube("Bracket", (out, knee.y, knee.z), (out, post, knee.z), 0.018), tube("Bracket", (out, post, knee.z), (0, post, knee.z), 0.018),
        equipment.ball("Joint", 0.0185, (out, post, knee.z), "steel"), *meshes])

    def pose(P, s):
        at = stand(s)
        hold()
        return {swing: turned(at, mix(LOW, HIGH, s))}

    return kit.make(ctx, pose, kit.reps(1.05, 0.35), ["hams@r"], ["calves@r"], P=P, held=held, static=[frame], planted=("foot_l", "ball_l"), on=STEP,
                    camera=Vector((-3.3, -2.2, 0.75)), soft={"ThighPad": 0.02, "Roller": 0.01}, allow=[("upperarm", "torso"), ("leg", "torso")])
