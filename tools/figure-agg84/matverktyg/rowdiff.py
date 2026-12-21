"""rowdiff.py a.gray b.gray: mean absolute difference per band of 50 rows (600x700 gray), to see where two renders differ"""
import sys
a, b = (open(p, 'rb').read() for p in sys.argv[1:3])
for r0 in range(0, 700, 50):
    s = sum(abs(a[i] - b[i]) for i in range(r0 * 600, (r0 + 50) * 600))
    print(f"rows {r0:3d}-{r0 + 49:3d}: {s / (50 * 600):5.2f}")
