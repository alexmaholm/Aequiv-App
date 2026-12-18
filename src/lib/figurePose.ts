/**
 * How the exercise figure is seen. The demo poses are flat drawings: a side view unless the arms or
 * legs are mirrored around the body, and facing right unless the joints say otherwise.
 */
type P = [number, number];
type Joint = "head" | "sh" | "hip" | "kn" | "ft" | "el" | "ha" | "kn2" | "ft2" | "el2" | "ha2";
type Pose = Partial<Record<Joint, P>>;

/**
 * Front view when the legs mirror each other around the hips: apart, as far out on either side and
 * at the same height. Seen from the side the legs stand together, or split front to back at
 * different heights (running, a lunge); the arms are no guide, since a running arm swing mirrors too.
 * The torso must be upright: a plank or crawl from the side can have its knees level.
 */
export function viewOf(a: Pose, b?: Pose): "side" | "front" {
  const legsMirrored = (p: Pose) => {
    const u = p.kn;
    const v = p.kn2;
    const c = p.hip;
    const sh = p.sh;
    if (!u || !v || !c || !sh) return false;
    // A plank or crawl seen from the side can have its knees level; a front view stands upright.
    const upright = Math.abs(c[0] - sh[0]) < Math.abs(c[1] - sh[1]);
    return (
      upright &&
      Math.abs(u[0] - v[0]) >= 5 &&
      Math.abs(u[0] - c[0] + (v[0] - c[0])) < 3 &&
      Math.abs(u[1] - v[1]) < 3
    );
  };
  return legsMirrored(a) || (!!b && legsMirrored(b)) ? "front" : "side";
}

const cross = (u: P, v: P) => u[0] * v[1] - u[1] * v[0];
const sub = (p: P, q: P): P => [p[0] - q[0], p[1] - q[1]];

/**
 * Which way a side-view figure faces (1 = right, -1 = left). A knee only bends backwards, so a
 * bent knee shows the front; an elbow only bends forwards and is the fallback. Facing right when
 * both limbs are straight in both poses.
 */
export function facingOf(a: Pose, b: Pose): 1 | -1 {
  let score = 0;
  for (const p of [a, b]) {
    if (!p.hip || !p.kn || !p.ft || !p.sh || !p.el || !p.ha) continue;
    const knee = cross(sub(p.kn, p.hip), sub(p.ft, p.kn));
    const elbow = cross(sub(p.el, p.sh), sub(p.ha, p.el));
    if (Math.abs(knee) > 60) score += 2 * Math.sign(knee);
    else if (Math.abs(elbow) > 60) score -= Math.sign(elbow);
  }
  return score < 0 ? -1 : 1;
}

/** Which way the chest faces while the torso is horizontal: up when lying on the back, down when
 * lying on the stomach, in a plank, on all fours or bent forward. */
export type Chest = "up" | "down";

/** The torso is horizontal when the shoulders are further from the hips sideways than up or down. */
export function torsoHorizontal(p: Pose): boolean {
  if (!p.sh || !p.hip) return false;
  return Math.abs(p.sh[0] - p.hip[0]) > 1.3 * Math.abs(p.sh[1] - p.hip[1]);
}

/**
 * Which way the figure faces (1 = right, -1 = left). A scene that states its chest is turned from
 * the first pose (a, mid, b) where the torso is horizontal: chest up means the front faces the
 * sky. The front of a body part is drawn on the side of `[-face·u.y, face·u.x]`, where u runs from
 * hip to shoulder, so chest up gives face = -sign(u.x). Without a stated chest, or without a
 * horizontal torso, the joints decide (`facingOf`).
 */
export function faceOf(a: Pose, b: Pose, chest?: Chest, mid?: Pose): 1 | -1 {
  const flat = chest ? [a, mid, b].find((p) => p && torsoHorizontal(p)) : undefined;
  if (!chest || !flat?.sh || !flat.hip) return facingOf(a, b);
  const right = flat.sh[0] > flat.hip[0];
  const up = chest === "up";
  return right === up ? -1 : 1;
}

/**
 * Where the far elbow or knee goes when the far hand or foot is drawn `shift` units left of the
 * near one and the root (shoulder, hip) is shared. Moving the joint by the same share of the shift
 * as its place along the limb keeps it on the same side of the limb's line, so the far limb bends
 * the way the near one does. Moving the whole joint by `shift` (as the poses used to) can put a
 * nearly straight far knee behind its line, and the movement then bends it backwards.
 */
export function farJoint(root: P, joint: P, end: P, shift = 3): P {
  const v = sub(end, root);
  const w = sub(joint, root);
  const L2 = v[0] * v[0] + v[1] * v[1];
  const s = L2 > 0 ? Math.min(1, Math.max(0, (w[0] * v[0] + w[1] * v[1]) / L2)) : 0;
  return [joint[0] - shift * s, joint[1]];
}
