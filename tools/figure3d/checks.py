"""Automatic checks on a rendered clip, run before anything is written to the app.

A clip passes only when, in every checked frame: nothing passes through the equipment, the skin
stays on the floor, anchored joints (feet, hands on the floor) do not slide, the body does not pass
through itself, and the last frame's pose matches the first so the loop does not jump."""
import json
import math
from dataclasses import dataclass, field

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import contact
from rig import update, world

SINK = 0.002  # skin may press this far into equipment (soft tissue)
FLOOR_SINK = 0.003
LOOP_DEG = 1.0
JOINT_SHARE = 0.3  # triangles both weighted at least this much to one bone are a joint, not a clash

REGION_OF = {"upperarm": "arm", "lowerarm": "arm", "hand": "arm", "thumb": "arm", "index": "arm",
             "middle": "arm", "ring": "arm", "pinky": "arm", "thigh": "leg", "calf": "leg",
             "foot": "leg", "ball": "leg"}


@dataclass
class Contact:
    """Equipment the body touches. cylinder: a bar or handle along the object's local `axis`;
    surface: the body rests on the top of the object's bounding box (a bench pad)."""
    name: str
    kind: str  # "cylinder" | "surface"
    obj: object = None
    radius: float = 0.0
    half_length: float = 0.0
    max_gap: float = 0.004
    axis: tuple = (0.0, 0.0, 1.0)


@dataclass
class Anchor:
    """A bone that must stay put through the clip (a foot on the floor, a hand on a bench)."""
    bone: str
    max_slide: float = 0.004


@dataclass
class Report:
    ok: bool
    failures: list = field(default_factory=list)
    worst: dict = field(default_factory=dict)

    def to_json(self):
        return json.dumps({"ok": self.ok, "failures": self.failures, "worst": self.worst}, indent=2)


def region(bone):
    """Body region of a bone: arm_l, leg_r, ... or torso (spine, pelvis, clavicle, neck, head)."""
    stem, _, side = bone.rpartition("_")
    kind = REGION_OF.get(stem.split("_")[0])
    return f"{kind}_{side}" if kind else "torso"


def _bone_weights(body, ev):
    names = [g.name for g in body.vertex_groups]
    bones = set(body.find_armature().data.bones.keys())
    out = []
    for v in ev.data.vertices:
        out.append({names[g.group]: g.weight for g in v.groups if names[g.group] in bones and g.weight > 0.05})
    return out


LAST_PAIRS = {}  # region pairs behind the last self_clashes count, for the failure message


def self_clashes(body, allow=()):
    """Pairs of overlapping skin triangles from different regions that are not a shared joint."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.data
    m = ev.matrix_world
    verts = [m @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    weights = _bone_weights(body, ev)

    def info(pi):
        total = {}
        for vi in polys[pi]:
            for b, w in weights[vi].items():
                total[b] = total.get(b, 0.0) + w / len(polys[pi])
        top = max(total, key=total.get) if total else "pelvis"
        return region(top), {b for b, w in total.items() if w >= JOINT_SHARE}, top.partition("_")[0]

    tree = BVHTree.FromPolygons(verts, polys, all_triangles=False)
    allowed = {frozenset(a) for a in allow}
    clashes = 0
    cache = {}
    LAST_PAIRS.clear()
    for a, b in tree.overlap(tree):
        if a >= b or set(polys[a]) & set(polys[b]):
            continue
        ra, ga, bone_a = cache.get(a) or cache.setdefault(a, info(a))
        rb, gb, bone_b = cache.get(b) or cache.setdefault(b, info(b))
        if ra == rb or ga & gb:
            continue
        if any(frozenset((x, y)) in allowed for x in (ra.split("_")[0], bone_a) for y in (rb.split("_")[0], bone_b)):
            continue
        clashes += 1
        pair = " / ".join(sorted((ra, rb)))
        LAST_PAIRS[pair] = LAST_PAIRS.get(pair, 0) + 1
    return clashes


def _contact_gap(c, pts, normals):
    if c.kind == "cylinder":
        mw = c.obj.matrix_world
        axis = (mw.to_3x3() @ Vector(c.axis)).normalized()
        return contact.gap_to_cylinder(pts, mw.translation, axis, c.radius, c.half_length, normals)
    corners = [c.obj.matrix_world @ Vector(x) for x in c.obj.bound_box]
    top = max(p.z for p in corners)
    x0, x1 = min(p.x for p in corners), max(p.x for p in corners)
    y0, y1 = min(p.y for p in corners), max(p.y for p in corners)
    over = [p.z - top for p in pts if x0 <= p.x <= x1 and y0 <= p.y <= y1]
    return min(over) if over else math.inf


def _pose(rig):
    return {pb.name: pb.matrix.to_quaternion() for pb in rig.pose.bones if pb.bone.use_deform}


def run_checks(body, rig, frames, contacts=(), anchors=(), step=2, allow_touch=()):
    """Check every `step`-th frame in `frames` (and the last). `allow_touch` lists region kinds that
    may press together in this movement, e.g. [("leg", "torso")] at the bottom of a deep squat. A bone's
    name narrows it: ("upperarm", "torso") still catches a forearm or hand in the body."""
    sc = bpy.context.scene
    fails, worst = [], {}
    order = list(frames)[::step]
    if order[-1] != list(frames)[-1]:
        order.append(list(frames)[-1])
    start = {}
    for f in order:
        sc.frame_set(f)
        update()
        pts, normals = contact.skin(body)
        low = min(p.z for p in pts)
        worst["floor"] = min(worst.get("floor", math.inf), low)
        if low < -FLOOR_SINK:
            fails.append(f"floor: frame {f} skin {low * 1000:.1f} mm under the floor")
        for c in contacts:
            gap = _contact_gap(c, pts, normals)
            key = f"contact:{c.name}"
            worst[key] = min(worst.get(key, math.inf), gap)
            if gap < -SINK:
                fails.append(f"{key}: frame {f} sinks {-gap * 1000:.1f} mm into the body")
            elif gap > c.max_gap:
                fails.append(f"{key}: frame {f} floats {gap * 1000:.1f} mm off the body")
        for a in anchors:
            p = world(rig, a.bone)
            start.setdefault(a.bone, p)
            moved = (p - start[a.bone]).length
            key = f"slide:{a.bone}"
            worst[key] = max(worst.get(key, 0.0), moved)
            if moved > a.max_slide:
                fails.append(f"{key}: frame {f} moved {moved * 1000:.1f} mm")
        n = self_clashes(body, allow_touch)
        worst["self"] = max(worst.get("self", 0), n)
        if n:
            fails.append(f"self: frame {f} {n} overlapping triangles between body parts ({', '.join(f'{k} {v}' for k, v in LAST_PAIRS.items())})")
    sc.frame_set(order[0])
    first = _pose(rig)
    sc.frame_set(order[-1])
    last = _pose(rig)
    turn = max(math.degrees(first[b].rotation_difference(last[b]).angle) for b in first)
    worst["loop_deg"] = turn
    if turn > LOOP_DEG:
        fails.append(f"loop: last frame differs by {turn:.1f} degrees")
    seen = set()  # report each problem once, at its first frame
    fails = [x for x in fails if not (x.split(": frame")[0] in seen or seen.add(x.split(": frame")[0]))]
    return Report(ok=not fails, failures=fails, worst={k: round(v, 4) for k, v in worst.items()})
