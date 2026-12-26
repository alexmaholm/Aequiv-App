"""What a movement module hands the renderer. Each pattern in clips.json has a module
motions/<pattern>.py with USES (the shared parts it relies on, for --all-using) and
build(entry, ctx) -> Clip, which poses and keyframes the figure and adds the equipment."""
import importlib
from dataclasses import dataclass, field


@dataclass
class Ctx:
    body: object
    rig: object
    effort: tuple  # the materials' effort Value nodes: keyframe 0..1 for how hard the muscles work


@dataclass
class Clip:
    frames: int
    camera: tuple  # (direction from the figure to the camera, lens in mm); the distance is fitted
    contacts: list
    anchors: list
    muscles: list  # muscle ids from muscles_agg84.py: the ones that work
    secondary: list = field(default_factory=list)  # and the ones that help, lit weaker
    soft: dict = field(default_factory=dict)  # {start of a mesh's name: metres the body may press into it}
    balance: tuple = ()  # the centre of mass over the floor through the clip: least and most x, least and most y
    curve: list = field(default_factory=list)  # (s, effort) per frame: equal pairs are the same picture
    uses: list = field(default_factory=list)
    flies: bool = False  # the whole figure leaves the floor for a moment: running, jumping
    allow_touch: list = field(default_factory=list)
    show: list = field(default_factory=list)  # equipment objects the camera must keep in frame
    over: object = None  # over(frame, eye, rays, light, whole, cover, place): draws on the finished picture, see swim.py

    def unique(self, step=1):
        """The first frame of every different picture (every `step`-th of them), the last of them included."""
        first = {}
        for f, at in enumerate(self.curve or range(self.frames), start=1):
            first.setdefault(at, f)
        frames = sorted(first.values())
        return sorted({*frames[::step], frames[-1]})



def load(pattern):
    return importlib.import_module(f"motions.{pattern}")
