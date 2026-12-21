"""Calf bulge, Achilles dip and ankle bones, shaped in the rest pose so they follow the legs when posed."""
import numpy as np

CALF = 0.004          # m, backward push of the calf muscle
ACHILLES = 0.010      # m, the back of the leg pulled forward above the heel
FRONT_DIP = 0.004     # m, the front of the leg eased back above the foot
MALLEOLUS = 0.011     # m, ankle bone push along the surface normal
FOOT_SCALE = 1.00     # the feet, scaled about the ankle and the floor
INNER_Z, OUTER_Z = 0.062, 0.050   # ankle bone heights as a fraction of body height


def bump(z, centre, width):
    return np.exp(-((z - centre) / width) ** 2)


def shape(obj):
    from armlines import _leg_depth
    me = obj.data
    n = len(me.vertices)
    co, nor = np.empty(n * 3), np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nor)
    co, nor = co.reshape(-1, 3), nor.reshape(-1, 3)
    height = co[:, 2].max()
    zf = co[:, 2] / height
    centre, half = _leg_depth(co, height)
    u = (co[:, 1] - centre) / half
    leg = (np.abs(co[:, 0]) > 0.03) * np.clip((0.3 - zf) / 0.02, 0.0, 1.0)
    back = np.clip((u - 0.1) / 0.6, 0.0, 1.0)
    co[:, 1] += CALF * bump(zf, 0.255, 0.045) * back * leg
    co[:, 1] -= ACHILLES * bump(zf, 0.092, 0.03) * np.clip((u - 0.3) / 0.5, 0.0, 1.0) * leg
    co[:, 1] += FRONT_DIP * bump(zf, 0.085, 0.025) * np.clip((-u - 0.3) / 0.5, 0.0, 1.0) * leg
    outward = np.sign(co[:, 0])
    medial = (nor[:, 0] * outward < -0.5)      # faces the other leg
    lateral = (nor[:, 0] * outward > 0.5)
    behind = np.exp(-((u - 0.1) / 0.45) ** 2)  # the bones sit a little behind the leg's middle
    push = MALLEOLUS * behind * (medial * bump(zf, INNER_Z, 0.008) + lateral * bump(zf, OUTER_Z, 0.008)) * leg
    dimple = 0.004 * bump(zf, 0.038, 0.008) * np.exp(-((u - 0.3) / 0.35) ** 2) * (np.abs(nor[:, 0]) > 0.5) * leg
    co += nor * (push - dimple)[:, None]
    ids = {g.index for g in obj.vertex_groups if "Foot" in g.name or "Toe" in g.name}
    foot = np.array([min(1.0, sum(g.weight for g in v.groups if g.group in ids)) for v in me.vertices])
    for sign in (1.0, -1.0):
        side = (co[:, 0] * sign > 0.03)
        ring = side & (np.abs(zf - 0.06) < 0.01)
        pivot = np.array([co[ring, 0].mean(), co[ring, 1].mean(), 0.0])
        w = (foot * side)[:, None] * (FOOT_SCALE - 1.0)
        co += (co - pivot) * w
    me.vertices.foreach_set("co", co.ravel())
    me.update()


if __name__ == "__main__":
    assert abs(bump(np.array(0.2), 0.2, 0.035) - 1.0) < 1e-9 and bump(np.array(0.5), 0.2, 0.035) < 1e-6
    print("legs self-check ok")

