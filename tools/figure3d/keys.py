"""Movements in many phases: each value of a pose runs through its own keys over one round of the clip."""
import math

import numpy as np

import kit
from kit import SX, Matrix, Quaternion, Vector, direction, rad

FLING = 40.0  # degrees a joint's speed may change per frame where the body is thrown: running, jumping, swinging
HEEL = 0.052  # the back of the heel, behind the ankle
ROLLED = 0.005  # rolled up on the toes, the ball of the foot sits a little higher than standing flat


def track(keys, smooth=False):
    """A value over the round: `keys` is {time 0..1: number or tuple}. It loops. Between equal keys it holds still and
    it never swings past a key; `smooth` rounds it more and lets it."""
    t = np.array(sorted(keys), float)
    v = np.array([np.atleast_1d(np.array(keys[k], float)) for k in sorted(keys)])
    one = v.shape[1] == 1
    if len(t) == 1:
        return lambda x: float(v[0, 0]) if one else v[0].copy()
    h = np.diff(np.append(t, t[0] + 1.0))[:, None]
    d = (np.roll(v, -1, 0) - v) / h
    dp, hp = np.roll(d, 1, 0), np.roll(h, 1, 0)
    if smooth:
        n = len(t)
        a = np.zeros((n, n))
        for i in range(n):
            a[i, i - 1] += h[i, 0]
            a[i, i] += 2 * (hp[i, 0] + h[i, 0])
            a[i, (i + 1) % n] += hp[i, 0]
        m = np.linalg.solve(a, 3 * (h * dp + hp * d))
    else:
        same = dp * d > 0
        w1, w2 = 2 * h + hp, h + 2 * hp
        safe = np.where(same, dp, 1.0), np.where(same, d, 1.0)
        m = np.where(same, (w1 + w2) / (w1 / safe[0] + w2 / safe[1]), 0.0)

    def at(x):
        x = (x - t[0]) % 1.0 + t[0]
        i = int(np.searchsorted(t, x, "right")) - 1
        w, u = h[i, 0], (x - t[i]) / h[i, 0]
        j = (i + 1) % len(t)
        out = ((1 + 2 * u) * (1 - u) ** 2 * v[i] + u * (1 - u) ** 2 * w * m[i]
               + u * u * (3 - 2 * u) * v[j] + u * u * (u - 1) * w * m[j])
        return float(out[0]) if one else out
    return at


def tracks(table, smooth=()):
    """{name: keys} to a function of time that gives {name: value}."""
    run = {n: track(k if isinstance(k, dict) else {0: k}, n in smooth) for n, k in table.items()}
    return lambda t: {n: f(t) for n, f in run.items()}


def timed(total, table, smooth=()):
    """As tracks(), with the times in seconds of a round that takes `total`."""
    return tracks({n: {t / total: v for t, v in k.items()} if isinstance(k, dict) else k for n, k in table.items()}, smooth)


def body(P, hip, pitch=0.0, roll=0.0, yaw=0.0, flex=0.0, side=0.0, twist=0.0, gaze=None):
    P.hips(hip, pitch=pitch, roll=roll, yaw=yaw)
    if flex or side or twist:
        P.spine(flex, side, twist)
    if gaze is not None:
        P.gaze(gaze)


def tipped(P, side, x, y, clear=0.0, tip=0.0, toes=4.0):
    """Where the ankle is when a foot that would stand flat with its ankle at (x, y) is tipped `tip` degrees: heel up
    about its ball, or, below zero, toes up about its heel; `clear` metres over the floor."""
    s = SX[side]
    turn = Quaternion((0, 0, 1), rad(s * toes))
    if tip >= 0:
        ball = P.rest[f"ball_{side}"].translation - P.rest[f"foot_{side}"].translation
        ahead = turn @ Vector((0, -math.hypot(ball.x, ball.y), 0))
        return P.ankle_on_toes(side, (s * x + ahead.x, y + ahead.y, kit.BALL + clear + ROLLED * min(1.0, tip / 30)), tip, toes)
    heel = Vector((s * x, y, clear)) + turn @ Vector((0, HEEL, 0))
    return heel + turn @ (Quaternion((1, 0, 0), rad(tip)) @ Vector((0, -HEEL, kit.ANKLE)))


def step(P, side, x, y, clear=0.0, tip=0.0, toes=4.0, knee=(0.04, -1, 0), ground=None, slope=0.0):
    """Reach the foot there, over a floor that rises `slope` degrees ahead and is `ground` metres up under the hips."""
    a = tipped(P, side, x, y, clear, tip, toes)
    if slope or ground:
        a = Quaternion((1, 0, 0), rad(-slope)) @ a + Vector((0, 0, ground or 0.0))
    P.leg(side, a, Vector((SX[side] * knee[0], knee[1], knee[2])))
    bend = max(0.0, min(tip, 60.0)) * kit.ease(1 - clear / 0.3)  # the toes stay flat while they stand on the floor
    P.foot(side, toes, tip - slope, ball=bend)


def soles(ctx, P, wide=0.12):
    """How much higher a foot has to stand for its skin to rest on the floor, by how far it is tipped up on its toes, or
    below zero back on its heel."""
    skin, tips, up = kit.Skin(ctx, P), (-75, -66, -55, -40, 0, 15, 30, 45, 60), []
    for tip in tips:
        P.reset()
        P.hips((0, 0, 0.90))
        step(P, "l", wide, 0.0, 0.0, tip, 7)
        up.append(-0.001 - skin.low("foot_l", "ball_l") if tip else 0.0)
    P.reset()
    return lambda tip: float(np.interp(tip, tips, up))


def arm(P, side, out, ahead, bend, across=0.0, palm=None, blade=None, lean=0.0):
    """A free arm by its angles: the upper arm `out` from the side and `ahead` to the front, the elbow bent `bend`,
    the forearm `across` degrees towards the middle. `lean` turns the arm with a trunk that leans forward."""
    ahead -= lean
    u, f = direction(out, ahead, side), direction(out - across, ahead + bend, side)
    P.free = {**getattr(P, "free", {}), side: {n: P.M[n].copy() for n in P.below[f"clavicle_{side}"]}}  # for plant()
    if blade is None:
        lift = math.degrees(math.acos(max(-1.0, min(1.0, -u.z))))
        blade = (kit.follow_blade(lift), max(-14.0, min(16.0, 0.2 * ahead)))
    P.blade(side, *blade)
    a = P.head(f"upperarm_{side}")
    elbow = a + P.length[f"upperarm_{side}"] * u
    wrist = elbow + P.length[f"lowerarm_{side}"] * f
    off = (elbow - a) - (elbow - a).project(wrist - a)
    P.limb("arm", side, wrist, off if off.length > 0.004 else kit.BACK)
    if palm is None:  # the thumb up and ahead, the palm towards the body
        inward = Vector((-SX[side], 0, 0))
        palm = inward - inward.dot(f) * f
    P.hand(side, f, Vector(palm) if not isinstance(palm, tuple) else Vector((SX[side] * palm[0], palm[1], palm[2])))


def plant(P, side, down, spot, out=6.0, pole=(0.6, 1.0, 0.35)):
    """An arm posed free with arm(), brought `down` (0..1) to a palm on the floor with its wrist at `spot` (out, y, z)."""
    if down <= 0:
        return
    s, free = SX[side], P.head(f"hand_{side}")
    f = (free - P.head(f"lowerarm_{side}")).normalized()
    a, b = P.head(f"upperarm_{side}"), P.head(f"lowerarm_{side}")
    bend = (b - a) - (b - a).project(free - a)
    P.M.update({n: m.copy() for n, m in P.free[side].items()})
    P.arm(side, free.lerp(Vector((s * spot[0], spot[1], spot[2])), down), (bend.normalized() if bend.length > 0.01 else kit.BACK).lerp(Vector((s * pole[0], pole[1], pole[2])).normalized(), down))
    r = math.radians(s * out)
    inward = Vector((-s, 0, 0))
    P.hand(side, f.lerp(Vector((math.sin(r), -math.cos(r), 0)), down).normalized(), (inward - inward.dot(f) * f).normalized().lerp(Vector((0, 0, -1)), down).normalized())


def rounds(seconds, work=0.9):
    """The curve of a movement that goes round once in the clip."""
    return kit.cycle(seconds, work)


def pulse(seconds, work):
    """As rounds(), with the effort from `work`, a function of time."""
    n = round(seconds * kit.FPS)
    return [(i / n, round(min(1.0, max(0.0, work(i / n))), 4)) for i in range(n)]


def tilt(deg, at=(0, 0, 0)):
    """World matrix that raises what lies ahead of the point `at` by `deg` degrees."""
    a = Vector(at)
    return Matrix.Translation(a) @ Matrix.Rotation(rad(-deg), 4, "X") @ Matrix.Translation(-a)


def act(P, v, wide=0.13, toes=10.0, knee=(0.2, -1, 0), gear=None):
    """A whole pose from the values of a table. The body: `hip` (y, z), `sway` to its left, pitch, roll, yaw, flex, side, twist,
    gaze. Each foot: `out`, `y` (its ankle's if it stood flat), `up`, `tip`, `toes`, `knee`. Each hand: `at` (out, y, z), the
    elbow's `pole`, and the fingers `along` and the `palm`, or with `gear` {side: what it grips} the `thumb`. All directions
    are the left side's and mirrored; a value for one side only is called name_l or name_r."""
    get = lambda n, s, d=None: v.get(f"{n}_{s}", v.get(n, d))
    y, z = v["hip"]
    P.reset()
    body(P, (v.get("sway", 0.0), y, z), v.get("pitch", 0.0), v.get("roll", 0.0), v.get("yaw", 0.0), v.get("flex", 0.0), v.get("side", 0.0), v.get("twist", 0.0), v.get("gaze"))
    for s in "lr":
        step(P, s, get("out", s, wide), get("y", s, 0.0), max(0.0, get("up", s, 0.0)), get("tip", s, 0.0), get("toes", s, toes), knee=get("knee", s, knee))
    out = {}
    for s in "lr":
        m = lambda d: Vector((SX[s] * d[0], d[1], d[2]))
        at, pole = m(get("at", s)), m(get("pole", s, (0.4, 1, 0)))
        if gear and gear.get(s):
            thumb = m(get("thumb", s)).normalized()
            P.hold(s, at, thumb, pole)
            out[gear[s]] = kit.bar_matrix(at, thumb)
        else:
            P.arm(s, at, pole)
            P.hand(s, m(get("along", s)).normalized(), m(get("palm", s)).normalized())
    return out


def flight(start, end, high, base=0.0, n=4):
    """Keys for a thrown body: from `base` at `start` up by `high` and back at `end`."""
    mid, half = (start + end) / 2, (end - start) / 2
    return {round(mid + half * k / n, 5): base + high * (1 - (k / n) ** 2) for k in range(-n, n + 1)}
