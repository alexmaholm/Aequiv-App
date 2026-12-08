"""What a movement module hands the renderer. Each pattern in clips.json has a module
motions/<pattern>.py with USES (the shared parts it relies on, for --all-using) and
build(entry, ctx) -> Clip, which poses and keyframes the figure and adds the equipment."""
import importlib
from dataclasses import dataclass, field


@dataclass
class Ctx:
    body: object
    rig: object
    effort: object  # the material's effort Value node: keyframe 0..1 for how hard the muscles work


@dataclass
class Clip:
    frames: int
    camera: tuple  # (direction from the figure to the camera, lens in mm); the distance is fitted
    contacts: list
    anchors: list
    muscles: list  # muscle ids from muscles.py
    uses: list = field(default_factory=list)
    allow_touch: list = field(default_factory=list)
    show: list = field(default_factory=list)  # equipment objects the camera must keep in frame


def load(pattern):
    return importlib.import_module(f"motions.{pattern}")
