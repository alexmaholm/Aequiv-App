"""Where does a plate change land? -- <a.blend> <b.blend>: vertices moved > 5 mm between a and b, by dominant bone and posed place."""
import sys
import bpy
import numpy as np
sys.path.insert(0, "/private/tmp/claude-501/s/714831183311/scratchpad/vF2")
import project

def grab(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    body = bpy.data.objects["AequivAthlete.body"]
    co = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", co)
    pos = np.array(project._posed(body)[0])
    dom = []
    names = {g.index: g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        gs = [(g.weight, names[g.group]) for g in v.groups if names[g.group].startswith("mixamorig:")]
        dom.append(max(gs)[1].replace("mixamorig:", "") if gs else "-")
    return co.reshape(-1, 3), pos, dom

a, b = sys.argv[sys.argv.index("--") + 1:][:2]
ca, pa, dom = grab(a)
cb, pb, _ = grab(b)
move = np.linalg.norm(cb - ca, axis=1)
big = np.flatnonzero(move > 0.005)
assert len(big), "nothing moved"
print(f"moved >5mm: {len(big)} vertices, most {move.max()*1000:.1f} mm")
from collections import Counter
w = Counter()
for k in big:
    w[dom[k]] += move[k]
tot = sum(w.values())
for name, s in w.most_common(8):
    print(f"  {name:16s} {100*s/tot:5.1f}% of the movement")
x, z, y = np.abs(pa[big, 0]), pa[big, 2], pa[big, 1]
wt = move[big]
print(f"posed |x| mm: weighted mean {1000*np.average(x, weights=wt):.0f}, 10-90% {1000*np.percentile(x,10):.0f}-{1000*np.percentile(x,90):.0f}")
print(f"posed z m:   10-90% {np.percentile(z,10):.3f}-{np.percentile(z,90):.3f};  y (back +) 10-90% {np.percentile(y,10):.3f}-{np.percentile(y,90):.3f}")
for lo, hi in ((0, 0.10), (0.10, 0.15), (0.15, 0.20), (0.20, 0.30)):
    m = (x >= lo) & (x < hi)
    print(f"  |x| {lo:.2f}-{hi:.2f}: {m.sum():4d} verts, max move {1000*(wt[m].max() if m.any() else 0):.1f} mm")
