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
