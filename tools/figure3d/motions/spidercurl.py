"""Spider curl: chest down on a slanted bench, the arms hang straight down and only the forearms move."""
import kit
from floorwork import Prone
from kit import Vector
from motions.curl import arms, bells, palms_up


def build(entry, ctx):
    if entry["key"] != "spidercurl.base.dumbbell":
        raise NotImplementedError(f"{entry['key']}: not made yet")
    body = Prone(ctx, 46, height=0.46)
    gear = bells()

    def pose(P, s):
        body.trunk(gaze=36)
        body.toes()
        return arms(P, s, {}, gear, palms_up, high=126, low=8)

    return kit.make(ctx, pose, kit.reps(), ["biceps"], ["forearms"], P=body.P, held=kit.each_held(gear), static=[body.gear], planted=("ball_l", "ball_r"), slack=0.006,
                    camera=Vector((-3.0, -2.6, 0.95)), soft={"BackPad": 0.05, "Seat": 0.05}, allow=[("upperarm", "torso"), ("leg", "torso")])
