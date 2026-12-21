"""Head as a tilted egg unioned with a neck: analytic side and front outlines, fitted to the traced tables.
Run in Blender: Blender -b -P eggfit.py   (prints the fitted parameters and the residual)"""
import math, sys, random
sys.path.insert(0, "/Users/alexholm/Developer/ai-media/aequiv-figure")

NECK_FRONT, NECK_BACK, NECK_HALF, NECK_TOP = 428.0, 472.0, 18.0, 200.0   # throat column, nape column, half width, row the neck starts


CHIN = (412.0, 216.0, 22.0, 20.0)
JAW = (405.0, 228.0, 0.2)     # the flat underside of the jaw: column and row at the chin, and how many rows it rises per column toward the ear
JAWBONE = (432.0, 208.0, 50.0, 27.0)   # side view: the jaw as a block of the lower face, centre column, row, half width, half height
JAW_END = 455.0               # column where the jaw plane ends
JAW_FRONT_ROW = 231.0         # front view: the same underside as a row   # side view: centre column, centre row, half width, half height of the chin


def smax(a, b, k):
    return -smin(-a, -b, k)


def smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


def side_field(p, col, row):
    """Egg tilted by `tilt` degrees (crown toward the back) unioned with the neck band; negative inside."""
    cc, rc, a_top, a_bot, b, tilt = p
    t = math.radians(tilt)
    dx, dy = col - cc, row - rc
    u = -(dx * math.sin(t) + dy * math.cos(t))      # toward the crown (up on screen is -row)
    v = dx * math.cos(t) - dy * math.sin(t)
    egg = (u / (a_top if u > 0 else a_bot)) ** 2 + (v / b) ** 2 - 1.0
    neck = max(((col - (NECK_FRONT + NECK_BACK) / 2) / ((NECK_BACK - NECK_FRONT) / 2)) ** 4 - 1.0, (NECK_TOP - row) / 8.0)
    jawbone = ((col - JAWBONE[0]) / JAWBONE[2]) ** 2 + ((row - JAWBONE[1]) / JAWBONE[3]) ** 2 - 1.0
    chin = ((col - CHIN[0]) / CHIN[2]) ** 2 + ((row - CHIN[1]) / CHIN[3]) ** 2 - 1.0
    under = (row - (JAW[1] - (col - JAW[0]) * JAW[2])) / 6.0     # > 0 below the jaw plane
    under = smin(under, (JAW_END - col) / 6.0, 0.3)               # the plane stops at the ear: the back of the skull stays round
    return smin(smax(smin(smin(egg, chin, 0.7), jawbone, 0.2), under, 0.04), neck, 0.04)


def front_field(q, x, row):
    rc, a_top, a_bot, b = q
    # the lower face is a squarer shape (exponent 2.4) so the jaw keeps its width and then turns in at a clear angle
    dr = abs(row - rc) / (a_top if row < rc else a_bot)
    egg = (x / b) ** 2 + dr ** (2 if row < rc else 2.4) - 1.0
    neck = max((x / NECK_HALF) ** 4 - 1.0, (NECK_TOP - row) / 8.0)
    egg = smax(egg, (row - JAW_FRONT_ROW) / 6.0, 0.04)
    return smin(egg, neck, 0.04)


def side_extent(p, row):
    cols = [c * 0.5 for c in range(500, 1300)]
    inside = [c for c in cols if side_field(p, c, row) < 0]
    return (inside[0], inside[-1]) if inside else None


def front_half(q, row):
    xs = [i * 0.25 for i in range(0, 400)]
    inside = [x for x in xs if front_field(q, x, row) < 0]
    return inside[-1] if inside else 0.0


if __name__ == "__main__":
    import faceless
    side = [(r, f, b) for r, f, b in faceless.SIDE if r <= 227]
    front = [(r, h) for r, h in faceless.FRONT if 78 <= r <= 220]

    def err_side(p):
        e = 0.0
        for r, f, b in side:
            ex = side_extent(p, r)
            e += 400 if ex is None else (ex[0] - f) ** 2 + (ex[1] - b) ** 2
        return e / len(side)

    def err_front(q):
        return sum((front_half(q, r) - h) ** 2 for r, h in front) / len(front)

    def fit(x, err, steps):
        best = err(x)
        for s in steps:
            for _ in range(60):
                moved = False
                for i in range(len(x)):
                    for d in (-s, s):
                        y = list(x); y[i] += d * (1 if i else 1)
                        e = err(y)
                        if e < best - 1e-9:
                            x, best, moved = y, e, True
                if not moved:
                    break
        return x, best

    p, e1 = fit([462, 142, 78, 62, 56, 22], err_side, (8, 4, 2, 1, 0.5, 0.25))
    q, e2 = fit([128, 56, 100, 52], err_front, (8, 4, 2, 1, 0.5, 0.25))
    print("SIDE params", [round(v, 2) for v in p], "rms", round(math.sqrt(e1), 2))
    print("FRONT params", [round(v, 2) for v in q], "rms", round(math.sqrt(e2), 2))
