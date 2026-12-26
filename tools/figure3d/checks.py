"""Automatic checks on a rendered clip, run before anything is written to the app.

A clip passes only when, in every checked frame: nothing passes through the equipment, the skin
stays on the floor, anchored joints (feet, hands on the floor) do not slide, the body does not pass
through itself, and the last frame's pose matches the first so the loop does not jump."""
import json
import math
from dataclasses import dataclass, field

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import contact
from rig import update, world

SINK = 0.002  # skin may press this far into equipment (soft tissue)
FLOOR_SINK = 0.003
FLOATS = 0.012  # a foot or hand on the floor may show this much air under it, no more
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
    offset: float = 0.0  # where along the axis the hand sits, for a bar held in two hands


@dataclass
class Anchor:
    """A bone that must stay put through the clip (a foot on the floor, a hand on a bench)."""
    bone: str
    max_slide: float = 0.004
    on: float | None = 0.0  # the height of what it stands on; None where that is not level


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


_SKIN = {}
LAST_PAIRS = {}  # region pairs behind the last self_clashes count, for the failure message


def self_clashes(body, allow=()):
    """Pairs of overlapping skin triangles from different regions that are not a shared joint."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.data
    m = ev.matrix_world
    verts = [m @ v.co for v in me.vertices]
    known = _SKIN.get("size") == (body.name, len(me.vertices), len(me.polygons))
    if not known:  # the skin's faces and weights are the same in every pose
        _SKIN.clear()
        _SKIN.update(size=(body.name, len(me.vertices), len(me.polygons)), polys=[tuple(p.vertices) for p in me.polygons],
                     weights=_bone_weights(body, ev), info={})
    polys, weights = _SKIN["polys"], _SKIN["weights"]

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
    cache = _SKIN["info"]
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


PIERCE = 0.003  # equipment may enter the skin this far where nothing else is said
LONG = 0.02  # metres: shorter edges cannot cross the body unseen
CLOTH = 0.006  # the shorts have an inside too: out of the cloth is not out of the body
GRIPPED = ("Handle", "Shaft", "Horn", "Knee")  # held parts: how the hand meets them is what contacts measure


def bone_names(body):
    """Per skin vertex, the bone that moves it most ("hand_l", "index_01_r", "spine_03", ...)."""
    names = [g.name for g in body.vertex_groups]
    bones = set(body.find_armature().data.bones.keys())
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for v in body.evaluated_get(dg).data.vertices:
        best = max(((g.weight, names[g.group]) for g in v.groups if names[g.group] in bones), default=(0, "pelvis"))
        out.append(best[1])
    return out


def kind(bone):
    """"hand", "index", "spine", ... : the bone's name without number and side."""
    return bone.partition("_")[0]


HAND = {"hand", "thumb", "index", "middle", "ring", "pinky"}


def outside(tree, p):
    """Whether every way out of a closed mesh from here meets an even number of walls. Next to the edge of a thin band
    the nearest wall alone does not tell which side a point is on."""
    for d in (Vector((0.58, 0.61, 0.54)), Vector((-0.71, 0.32, -0.63)), Vector((0.13, -0.85, 0.51))):
        walls, at = 0, p
        while (hit := tree.ray_cast(at, d)[0]) is not None:
            walls, at = walls + 1, hit + 1e-6 * d
        if walls % 2:
            return False
    return True


def pierced(pts, kinds, ob):
    """How deep the skin's points lie inside a closed piece of equipment, and where: (metres, bone kind)."""
    dg = bpy.context.evaluated_depsgraph_get()
    m = np.array(ob.matrix_world.inverted())
    p = pts @ m[:3, :3].T + m[:3, 3]
    box = np.array([c[:] for c in ob.evaluated_get(dg).bound_box])
    near = np.flatnonzero(((p > box.min(0)) & (p < box.max(0))).all(1))
    if not len(near):
        return 0.0, ""
    tree = BVHTree.FromObject(ob, dg)
    scale = ob.matrix_world.to_scale()
    gripped = ob.name.startswith(GRIPPED)
    worst = (0.0, "")
    for i in near:
        if gripped and kinds[i] in HAND:
            continue
        q = Vector(p[i])
        at, n, _, _ = tree.find_nearest(q)
        if (q - at).dot(n) < 0 and not outside(tree, q):
            d = (q - at) * scale
            worst = max(worst, (d.length, kinds[i]))
    return worst


def surface(body):
    """What equipment must stay out of: the skin with the shorts over it, as (points, bone kind per point, polygons)."""
    points, kinds, polys = [], [], []
    for ob in (body, bpy.data.objects.get("AequivAthlete.shorts")):
        if ob:
            base = len(points)
            points += contact.skin(ob)[0]
            kinds += [kind(n) for n in bone_names(ob)]
            me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            polys += [tuple(i + base for i in p.vertices) for p in me.polygons]
    return points, kinds, polys


def depth_at(tree, p):
    """How far inside the skin a point lies; 0 outside."""
    at, n, _, dist = tree.find_nearest(p)
    return dist if (p - at).dot(n) < 0 else 0.0


def through(tree, faces, ob):
    """How deep a long edge of the equipment runs inside the body, and where: a thin bar can pass right through a leg
    without a single point of the skin inside it. `faces` is the bone kind per polygon of the skin's `tree`."""
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    at = [ob.matrix_world @ v.co for v in me.vertices]
    gripped = ob.name.startswith(GRIPPED)
    worst = (0.0, "")
    for e in me.edges:
        a, b = (at[i] for i in e.vertices)
        length = (b - a).length
        if length < LONG:
            continue
        d, t, entry, where = (b - a) / length, 0.0, None, ""
        while True:
            _, n, face, dist = tree.ray_cast(a + t * d, d, length - t)
            if face is None:
                break
            t += dist + 1e-5
            if gripped and faces[face] in HAND:
                continue
            if n.dot(d) < 0:
                entry, where = t if entry is None else entry, faces[face]
            elif entry is None or t - entry > CLOTH:
                worst = max(worst, (depth_at(tree, a + ((entry or 0.0) + t) / 2 * d), faces[face]))
                entry = None
        if entry is not None:
            worst = max(worst, (depth_at(tree, b), where))
    return worst


def _contact_gap(c, pts, normals):
    if c.kind == "cylinder":
        mw = c.obj.matrix_world
        axis = (mw.to_3x3() @ Vector(c.axis)).normalized()
        return contact.gap_to_cylinder(pts, mw.translation + c.offset * axis, axis, c.radius, c.half_length, normals)
    corners = [c.obj.matrix_world @ Vector(x) for x in c.obj.bound_box]
    top = max(p.z for p in corners)
    x0, x1 = min(p.x for p in corners), max(p.x for p in corners)
    y0, y1 = min(p.y for p in corners), max(p.y for p in corners)
    over = [p.z - top for p in pts if x0 <= p.x <= x1 and y0 <= p.y <= y1]
    return min(over) if over else math.inf


def _pose(rig):
    return {pb.name: pb.matrix.to_quaternion() for pb in rig.pose.bones if pb.bone.use_deform}


def run_checks(body, rig, frames, contacts=(), anchors=(), step=2, allow_touch=(), solids=(), soft=None, flies=False):
    """Check every `step`-th frame in `frames` (and the last). `allow_touch` lists region kinds that
    may press together in this movement, e.g. [("leg", "torso")] at the bottom of a deep squat. A bone's
    name narrows it: ("upperarm", "torso") still catches a forearm or hand in the body. `solids` are the pieces of
    equipment nothing may sink into, but for the depths in `soft` ({start of the mesh's name: metres}: pads)."""
    soft = soft or {}
    names = bone_names(body)
    kinds = [kind(n) for n in names]
    planted = {a.bone: [i for i, n in enumerate(names) if n[-2:] == a.bone[-2:] and kinds[i] in
                        (HAND if kind(a.bone) in HAND else {"foot", "ball"} if kind(a.bone) in ("foot", "ball") else {kind(a.bone)})]
               for a in anchors}
    shorts = bpy.data.objects.get("AequivAthlete.shorts")
    _, dressed, polys = surface(body) if solids else ((), [], [])
    faces = [dressed[p[0]] for p in polys]
    sc = bpy.context.scene
    fails, worst, when = {}, {}, {}

    def fail(size, text):
        """Keep each problem once, at the frame where it is worst."""
        what = text.split(": frame")[0]
        fails[what] = max(fails.get(what, (0, "")), (size, text))
        when.setdefault(what, []).append(f)

    order = list(frames)[::step]
    if order[-1] != list(frames)[-1]:
        order.append(list(frames)[-1])
    end = sc.frame_end  # the loop is judged on the clip's own last frame
    start = {}
    for f in order:
        sc.frame_set(f)
        update()
        pts, normals = contact.skin(body)
        low = min(min(p.z for p in pts), min(p.z for p in contact.skin(shorts)[0]) if shorts else 0.0)
        worst["floor"] = min(worst.get("floor", math.inf), low)
        if low < -FLOOR_SINK:
            where = f" ({names[min(range(len(pts)), key=lambda i: pts[i].z)]})" if names else ""
            fail(-low, f"floor: frame {f} skin {low * 1000:.1f} mm under the floor{where}")
        if low > FLOATS and not solids and not flies:
            fail(low, f"air: frame {f} the whole figure hangs {low * 1000:.0f} mm over the floor")
        for c in contacts:
            gap = _contact_gap(c, pts, normals)
            key = f"contact:{c.name}"
            worst[key] = min(worst.get(key, math.inf), gap)
            if gap < -SINK:
                fail(-gap, f"{key}: frame {f} sinks {-gap * 1000:.1f} mm into the body")
            elif gap > c.max_gap:
                fail(gap, f"{key}: frame {f} floats {gap * 1000:.1f} mm off the body")
        if solids:
            cover = pts + (contact.skin(shorts)[0] if shorts else [])
            cloud, tree = np.array(cover), BVHTree.FromPolygons(cover, polys)
        for ob in solids:
            depth, where = max(pierced(cloud, dressed, ob), through(tree, faces, ob))
            stem = ob.name.split(".")[0]
            key = f"pierce:{stem}"
            worst[key] = max(worst.get(key, 0.0), depth)
            limit = next((d for n, d in soft.items() if ob.name.startswith(n)), PIERCE)
            if depth > limit:
                fail(depth, f"{key}: frame {f} {depth * 1000:.1f} mm into the {where}")
            low = min((ob.matrix_world @ Vector(c)).z for c in ob.bound_box) if len(ob.data.vertices) else 0
            if low < -0.012:  # the box of a turned ball or cylinder reaches lower than the thing itself
                low = min((ob.matrix_world @ v.co).z for v in ob.data.vertices)
            if low < -0.012:
                fail(-low, f"under:{stem}: frame {f} {low * 1000:.0f} mm under the floor")
        for a in anchors:
            p = world(rig, a.bone)
            start.setdefault(a.bone, p)
            moved = (p - start[a.bone]).length
            key = f"slide:{a.bone}"
            worst[key] = max(worst.get(key, 0.0), moved)
            if moved > a.max_slide:
                fail(moved, f"{key}: frame {f} moved {moved * 1000:.1f} mm")
            if a.on is None:
                continue
            over = min(pts[i].z for i in planted[a.bone]) - a.on
            key = f"stands:{a.bone}"
            worst[key] = max(worst.get(key, 0.0), over)
            if over > FLOATS:
                fail(over, f"{key}: frame {f} floats {over * 1000:.0f} mm over what it stands on")
        n = self_clashes(body, allow_touch)
        worst["self"] = max(worst.get("self", 0), n)
        if n:
            fail(n, f"self: frame {f} {n} overlapping triangles between body parts ({', '.join(f'{k} {v}' for k, v in LAST_PAIRS.items())})")
    sc.frame_set(order[0])
    first = _pose(rig)
    sc.frame_set(end - 1)
    before = _pose(rig)
    sc.frame_set(end)
    last = _pose(rig)
    apart = lambda p, q: max(math.degrees(2 * math.acos(min(1.0, abs(p[b].dot(q[b]))))) for b in p)
    turn = apart(first, last)
    worst["loop_deg"] = turn
    if turn > max(LOOP_DEG, (2.5 if flies else 1.5) * apart(before, last)):  # one more step of the same size is no jump
        fail(turn, f"loop: last frame differs by {turn:.1f} degrees")
    return Report(ok=not fails, failures=[f"{text} (frames {min(when[k])}-{max(when[k])})" for k, (_, text) in fails.items()], worst={k: round(v, 4) for k, v in worst.items()})
