"""The Nordic curl: the ankles held down, the body goes forward from the knees as straight as a board."""
import equipment
import hands
import kit
from floorwork import CAMERA, Kneeling
from kit import SX, Vector, mix


def build(entry, ctx):
    if entry["key"] != "nordic.base.none":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    body = Kneeling(ctx, width=0.125)
    P, tube = body.P, equipment.tube
    hands.use(P, "loose")
    body.pose()
    y = P.head("foot_l").y - 0.055
    high = max(p.z for p in body.skin.points("calf", "foot") if abs(p.y - y) < 0.05) + 0.043
    still = equipment.group("Anchor", [tube("Roller", (-0.24, y, high), (0.24, y, high), 0.045, "pad"), tube("Axle", (-0.30, y, high), (0.30, y, high), 0.013, "iron"),
                                       *[tube("Post", (x, y, high), (x, y, 0.03), 0.020) for x in (-0.29, 0.29)], *[tube("Foot", (x, y - 0.20, 0.024), (x, y + 0.32, 0.024), 0.024) for x in (-0.29, 0.29)],
                                       tube("Beam", (-0.29, y + 0.30, 0.024), (0.29, y + 0.30, 0.024), 0.022)])

    def pose(P, s):
        lean = mix(3, 57, s)
        body.pose(back=-lean, pitch=lean)
        P.gaze(lean * 0.9)
        r = P.M["spine_03"].to_3x3() @ P.base["spine_03"].to_3x3().inverted()
        for side in "lr":  # the hands ready in front of the chest, the palms ahead
            x = SX[side]
            P.arm(side, P.head(f"upperarm_{side}") + r @ Vector((x * 0.075, mix(-0.225, -0.285, s), mix(-0.155, -0.085, s))), r @ Vector((x * 0.6, 0.3, -1)), blade=(0, 5))
            P.hand(side, r @ Vector((-x * 0.08, -0.35, 1)), r @ Vector((-x * 0.12, -1, -0.35)))
        return {}

    return kit.make(ctx, pose, kit.reps(1.9, 0.15, 0.2), ["hams"], ["glutes", "lower_back", "core"], P=P, static=[still], camera=CAMERA, planted=(), soft={"Roller": 0.006},
                    allow=[("upperarm", "torso"), ("leg", "torso"), ("arm", "torso")])
