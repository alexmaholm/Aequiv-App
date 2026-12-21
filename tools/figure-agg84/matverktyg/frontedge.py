"""frontedge.py a.gray b.gray: in the torso side render (t80), the left (front) silhouette edge per row, a vs b, and the step between rows"""
import sys
def edge(p):
    b = open(p, 'rb').read()
    return [next((x for x in range(600) if b[r * 600 + x] > 40), None) for r in range(700)]
a, b = edge(sys.argv[1]), edge(sys.argv[2])
for r in range(0, 700, 10):
    if a[r] is None or b[r] is None: continue
    print(f"row {r:3d}: a {a[r]:3d} b {b[r]:3d} diff {b[r]-a[r]:+3d}   step a {a[r]-a[r-10] if r>=10 and a[r-10] else 0:+3d} b {b[r]-b[r-10] if r>=10 and b[r-10] else 0:+3d}")
