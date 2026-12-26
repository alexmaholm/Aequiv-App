"""Does a movement look natural? What the render's own checks let through: how far body parts sink into each other where
the movement lets them touch, a body that hovers just over the floor or a hand just over what it is at, an arm that flips
over when it is almost straight, a wrist bent sideways, and an ankle folded too far. sheet.py prints them for every clip.

The limits are what flesh gave in close-ups of the finished clips. What passes them is marked "!": look at that frame."""
import math

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import checks
import contact
import grip
import rig as rigs

REGIONS = ("arm_l", "arm_r", "leg_l", "leg_r", "torso")
SHOWS = 0.006  # metres: a shallower overlap cannot be seen
ARM = 0.065  # half an arm's thickness: what seems deeper has slipped in at the open shoulder
FOLD = {"arm": ("upperarm", 0.15), "leg": ("thigh", 0.27)}  # so near its joint a limb folds against the trunk, as flesh does
BEND = {"arm": ("lowerarm", 0.11), "leg": ("calf", 0.15)}  # and so near the elbow or knee against its own upper half
PART = {"upperarm": "upperarm", "lowerarm": "forearm", **{h: "forearm" for h in checks.HAND},
        "thigh": "thigh", "calf": "shin", "foot": "shin", "ball": "shin"}
RESTS, HOVERS = 0.006, 0.13  # metres over the floor: lies on it, and so near that it should have
AT, PALM = 0.05, 0.010  # metres from the equipment: a hand so near is at it, and a palm so far off it does not touch
LIMBS = {f"{bone}_{s}": parent for s in "lr" for bone, parent in (("upperarm", "spine_03"), ("thigh", "pelvis"))}
SPINS = 90  # degrees a limb turns about its own length in a clip: more, and it has flipped over
SIDEWAYS = 45  # degrees towards the little finger or the thumb: more than a wrist can
ANKLE = 57  # degrees between the shin and upright over the foot: the deepest squat has 56


def gives(a, b, own=False):
    """How many millimetres bone kind `a` may sink into `b` before it looks wrong; `own`: into the upper half of its own limb."""
    a, b = PART.get(a, "trunk"), PART.get(b, "trunk")
    if own:
        return 85 if b == "thigh" else 55
    if {a, b} == {"thigh", "trunk"}:
        return 78
    if {a, b} == {"upperarm", "trunk"}:
        return 45
    if {a, b} <= {"thigh", "shin"}:
        return 30
    return 20 if {a, b} <= {"upperarm", "forearm"} else 25


class Flesh:
    """The figure's skin, sorted by body part once, and measured in any pose."""

    def __init__(self, body):
        self.body, self.rig, self.names = body, body.find_armature(), checks.bone_names(body)
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        self.polys = [tuple(p.vertices) for p in ev.data.polygons]
        self.near = [{checks.region(b) for b in w} for w in checks._bone_weights(body, ev)]
        region = [checks.region(n) for n in self.names]
        upper = [n.startswith(("upperarm", "thigh")) for n in self.names]
        most = lambda p, wanted: 2 * sum(map(wanted, p)) > len(p)
        self.verts = {r: np.array([i for i, x in enumerate(region) if x == r]) for r in REGIONS}
        self.skin = {r: [p for p in self.polys if most(p, lambda i: region[i] == r)] for r in REGIONS}
        self.half = {r: [p for p in self.polys if most(p, lambda i: region[i] == r and upper[i])] for r in REGIONS[:4]}
        self.of = [max(REGIONS, key=lambda r: sum(region[i] == r for i in p)) for p in self.polys]
        self.lower = {r: [i for i in self.verts[r] if not upper[i]] for r in REGIONS[:4]}

    def inside(self, whole, p, n, r):
        """Rays from here leave through the skin of region `r` more often than they enter it."""
        votes = 0
        for d in (Vector((0.31, 0.82, 0.48)), Vector((-0.71, 0.2, 0.67)), Vector((0.12, -0.55, 0.83))):
            at, out = p + 0.0015 * n, 0
            for _ in range(40):
                hit, m, j, _ = whole.ray_cast(at, d)
                if hit is None:
                    break
                out += (self.of[j] == r) * (1 if m.dot(d) > 0 else -1)
                at = hit + 1e-5 * d
            votes += out > 0
        return votes >= 2

    def sunk(self):
        """{(bone, bone it lies in, whether that is its own limb): millimetres} in the pose of this frame."""
        pts, normals = contact.skin(self.body)
        co, whole, found = np.array(pts), None, {}
        joint = lambda table, r: (rigs.world(self.rig, f"{table[r[:3]][0]}_{r[-1]}"), table[r[:3]][1])
        fold = {r: joint(FOLD, r) for r in REGIONS[:4]}
        for b in REGIONS:
            tree, box = BVHTree.FromPolygons(pts, self.skin[b]), co[self.verts[b]]
            for a in REGIONS:
                if a == b:
                    continue
                mine, hits = co[self.verts[a]], []
                for i in self.verts[a][((mine > box.min(0)) & (mine < box.max(0))).all(1)]:
                    if b in self.near[i]:
                        continue
                    if "torso" in (a, b):
                        at, reach = fold[a if b == "torso" else b]
                        if (pts[i] - at).length < reach:
                            continue
                    q, n, j, d = tree.find_nearest(pts[i], 0.10)
                    if q is None or d < SHOWS or (b[:3] == "arm" and d > ARM) or (pts[i] - q).dot(n) >= 0:
                        continue
                    if not any(a in self.near[v] for v in self.skin[b][j]):
                        hits.append((d, i, j))
                for d, i, j in sorted(hits, reverse=True):
                    key = (self.names[i], self.names[self.skin[b][j][0]], False)
                    if key in found:
                        continue
                    whole = whole or BVHTree.FromPolygons(pts, self.polys)
                    if self.inside(whole, pts[i], normals[i], b):
                        found[key] = round(d * 1000)
        for r in REGIONS[:4]:  # a calf in its own thigh, a forearm in its own upper arm
            tree, (at, reach) = BVHTree.FromPolygons(pts, self.half[r]), joint(BEND, r)
            for i in self.lower[r]:
                if (pts[i] - at).length < reach:
                    continue
                q, n, j, d = tree.find_nearest(pts[i], 0.10)
                if q is None or d < SHOWS or (r[:3] == "arm" and d > ARM) or (pts[i] - q).dot(n) >= -0.6 * d or (q - at).length < 0.8 * reach:
                    continue
                key = (self.names[i], self.names[self.half[r][j][0]], True)
                found[key] = max(found.get(key, 0), round(d * 1000))
        return found


def lowest(body):
    """How near the floor the trunk, the thighs or the upper arms come, in metres."""
    pts, kinds, _ = checks.surface(body)
    return min(p.z for p, k in zip(pts, kinds) if k in ("pelvis", "spine", "thigh", "upperarm"))


def hovering_hands(body, gear):
    """The hands that are at some equipment without touching it: the palm off it, and at most two fingers on it."""
    names, pts, dg = checks.bone_names(body), contact.skin(body)[0], bpy.context.evaluated_depsgraph_get()
    trees = [BVHTree.FromPolygons([ob.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
             for ob in gear if ob.type == "MESH" for me in (ob.evaluated_get(dg).data,)]
    gaps = {f"hand_{s}": dict.fromkeys(checks.HAND, AT) for s in "lr"}
    for p, name in zip(pts, names):
        if checks.kind(name) in checks.HAND:
            near = gaps[f"hand_{name[-1]}"]
            near[checks.kind(name)] = min([near[checks.kind(name)], *(d for t in trees for d in t.find_nearest(p, AT)[3:] if d is not None)])
    return {h for h, near in gaps.items() if min(near.values()) < AT and near["hand"] > PALM and sum(d < RESTS for d in near.values()) < 3}


def sideways(rig, side):
    """How far the hand is bent towards the little finger or the thumb from the line of the forearm: degrees."""
    hand = rig.pose.bones[f"hand_{side}"]
    along, palm = (hand.matrix.to_3x3().normalized() @ v for v in grip.rest_frame(rig, side))
    fore = (hand.head - rig.pose.bones[f"lowerarm_{side}"].head).normalized()
    return math.degrees(math.asin(min(1.0, abs(fore.dot(along.cross(palm))))))


def ankle(rig, side):
    """How far the shin leans over the toes, from upright over the sole: degrees."""
    foot, ball = (rig.data.bones[f"{b}_{side}"] for b in ("foot", "ball"))
    turn = rig.pose.bones[foot.name].matrix.to_3x3() @ foot.matrix_local.to_3x3().inverted()
    ahead = (ball.head_local - foot.head_local).to_2d().to_3d().normalized()
    shin = rig.pose.bones[f"calf_{side}"].head - rig.pose.bones[foot.name].head
    return math.degrees(math.atan2(shin.dot(turn @ ahead), shin.dot(turn @ Vector((0, 0, 1)))))


def spin(poses):
    """How far a limb turns about its own length through its poses, the swing from one to the next taken out: degrees."""
    at = [0.0]
    for last, now in zip(poses, poses[1:]):
        q = last.col[1].rotation_difference(now.col[1]).inverted() @ (now @ last.inverted()).to_quaternion()
        at.append(at[-1] + (math.degrees(2 * math.atan2(Vector(q[1:]).dot(last.col[1]), q.w)) + 180) % 360 - 180)
    return max(at) - min(at)


def describe(body, frames, gear=(), samples=12):
    """One line about the clip: the deepest overlaps, what stays just over the floor or the equipment all the way, and limbs that flip over."""
    flesh, deepest, height, hover, poses = Flesh(body), {}, [], {"hand_l", "hand_r"}, {b: [] for b in LIMBS}
    bent, folded = dict.fromkeys("lr", (0, 0)), dict.fromkeys("lr", (0, 0))
    for f in sorted({frames[round(i * (len(frames) - 1) / (samples - 1))] for i in range(samples)}):
        bpy.context.scene.frame_set(f)
        checks.update()
        for key, mm in flesh.sunk().items():
            deepest[key] = max(deepest.get(key, (0, 0)), (mm, f))
        height.append(lowest(body))
        hover &= hovering_hands(body, gear)
        bent = {s: max(b, (sideways(flesh.rig, s), f)) for s, b in bent.items()}
        folded = {s: max(b, (ankle(flesh.rig, s), f)) for s, b in folded.items()}
        for bone, parent in LIMBS.items():
            now, base = (flesh.rig.pose.bones[b].matrix.to_3x3().normalized() for b in (bone, parent))
            poses[bone].append(base.inverted() @ now)
    said = []
    for (a, b, own), (mm, f) in sorted(deepest.items(), key=lambda t: -t[1][0]):
        deep = mm > gives(checks.kind(a), checks.kind(b), own)
        if deep or len(said) < 3:
            said.append(f"{'! ' if deep else ''}{a} {mm} mm into {'its own ' if own else ''}{b} @{f}")
    if min(height) > RESTS and max(height) < HOVERS:
        said.append(f"! the body hovers {min(height) * 1000:.0f} mm over the floor")
    said += [f"! {h} hovers over what it is at" for h in sorted(hover)]
    said += [f"! hand_{s} bends {d:.0f} degrees sideways @{f}" for s, (d, f) in bent.items() if d > SIDEWAYS]
    said += [f"! the ankle foot_{s} bends {d:.0f} degrees @{f}" for s, (d, f) in folded.items() if d > ANKLE]
    said += [f"! {b} turns {spin(p):.0f} degrees about its own length" for b, p in poses.items() if spin(p) > SPINS]
    return ", ".join(said) or "nothing sinks in"
