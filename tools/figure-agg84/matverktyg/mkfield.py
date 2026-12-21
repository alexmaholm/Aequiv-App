"""mkfield.py <src plates.py> <dst plates.py> <inner half width m>: replace agg82's "shoulder back" ridge by a smooth push field."""
import sys

src, dst, inner = sys.argv[1:4]
s = open(src).read()
lines = s.split("\n")


def drop(start_text, count=1):
    """Remove `count` lines from the one line that starts with start_text (after its indent)."""
    hits = [k for k, line in enumerate(lines) if line.strip().startswith(start_text)]
    assert len(hits) == 1, (start_text, hits)
    del lines[hits[0]:hits[0] + count]


drop("# the back of the shoulder cap, rounded out to the reference's side view", 3)      # 2 comment lines + the ridge
drop('if name == "shoulder back":                                    # only skin that faces back', 2)
drop('push = np.zeros(len(rest))')
s = "\n".join(lines)
edits = [
    ('            if name == "shoulder back":       # pushed straight back: lifting its up-facing skin along the normal raised the shoulder line\n'
     '                push += amount * weight\n            else:\n                lift += amount * weight\n',
     '            lift += amount * weight\n'),
    ("    push = _smooth(push, i, j, count, SOFTEN)\n", "    push = _smooth(shoulder_back(flat, nor), i, j, count, SOFTEN)\n"),
    ("\n\ndef smoothstep(t):", f'''
# the back of the shoulder, pushed straight back so the cap and not the upper back makes the outline behind the shoulder (ref/mal_a.png):
# (z, |x| of the most moved skin, m moved), read off agg82's push (disp.py). agg82 pushed it as a ridge around the arm whose weight stopped
# sharply 11-13 cm from the arm bone and at up-facing skin, so the back showed a frame of edges across the shoulder blades.
SHOULDER_BACK = ((1.44, 0.19, 0.003), (1.46, 0.19, 0.011), (1.48, 0.20, 0.025), (1.50, 0.20, 0.040), (1.52, 0.20, 0.046), (1.54, 0.18, 0.042),
                 (1.56, 0.18, 0.043), (1.58, 0.17, 0.040), (1.60, 0.16, 0.034), (1.62, 0.12, 0.022), (1.64, 0.10, 0.008), (1.66, 0.10, 0.0))
SHOULDER_IN, SHOULDER_OUT = {inner}, 0.04       # m, half widths toward the spine (wide, so the shoulder blade rises into the cap) and out over the arm


def shoulder_back(flat, nor):
    """How far (m) to push each vertex straight back: a smooth hill over the back of the shoulder, only on skin that faces back."""
    zs, centres, amounts = np.array(SHOULDER_BACK).T
    centre = np.interp(flat[:, 1], zs, centres)
    amount = np.interp(flat[:, 1], zs, amounts, left=0.0, right=0.0)
    dx = flat[:, 0] - centre
    return amount * np.exp(-(dx / np.where(dx < 0, SHOULDER_IN, SHOULDER_OUT)) ** 2) * smoothstep((nor[:, 1] + 0.10) / 0.60)


def smoothstep(t):'''),
]
for old, new in edits:
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)
assert "shoulder back" not in s.replace("shoulder_back", ""), "a shoulder back ridge is left"
open(dst, "w").write(s)
print("wrote", dst, "inner", inner)
