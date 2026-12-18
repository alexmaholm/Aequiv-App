/**
 * Moves a figure between two poses the way a skeleton moves: each joint turns around its parent
 * and keeps its bone length, instead of sliding in a straight line (which shrinks a forearm to
 * nothing halfway through a 180° turn). The hip is the root and moves in a straight line.
 */
export type Point = [number, number];

/** Parent of each joint. Joints not listed here (or without a parent in the pose) move linearly. */
export const PARENT: Record<string, string> = {
  sh: "hip",
  head: "sh",
  el: "sh",
  ha: "el",
  el2: "sh",
  ha2: "el2",
  kn: "hip",
  ft: "kn",
  kn2: "hip",
  ft2: "kn2",
};
const ORDER = ["hip", "sh", "head", "el", "ha", "el2", "ha2", "kn", "ft", "kn2", "ft2"];

/** Signed angle from a to b in (-π, π]. */
function delta(a: number, b: number): number {
  let d = b - a;
  while (d <= -Math.PI) d += 2 * Math.PI;
  while (d > Math.PI) d -= 2 * Math.PI;
  return d;
}

/**
 * The pose at t (0 = a, 1 = b). `turn` picks the direction for a joint that turns more than 90°,
 * where the short way round can pass through the body (a forearm swinging up into a clean's rack
 * position): 1 = clockwise on screen, -1 = counter-clockwise. Smaller turns always take the short way.
 * `depth` lists joints that move towards or away from the viewer (a fly, an external rotation):
 * on a flat figure those look shorter halfway, so they move in a straight line instead.
 */
export function interpolatePose<K extends string>(
  a: Record<K, Point>,
  b: Record<K, Point>,
  t: number,
  turn: Partial<Record<string, 1 | -1>> = {},
  depth: readonly string[] = [],
): Record<K, Point> {
  const out = {} as Record<string, Point>;
  const A = a as Record<string, Point>;
  const B = b as Record<string, Point>;
  const lin = (j: string): Point => [
    A[j]![0] + (B[j]![0] - A[j]![0]) * t,
    A[j]![1] + (B[j]![1] - A[j]![1]) * t,
  ];
  const keys = Object.keys(A);
  const ordered = [
    ...ORDER.filter((j) => keys.includes(j)),
    ...keys.filter((j) => !ORDER.includes(j)),
  ];
  for (const j of ordered) {
    const parent = PARENT[j];
    if (!parent || !A[parent] || !B[j]) {
      out[j] = lin(j);
      continue;
    }
    if (depth.includes(j)) {
      // Straight line relative to the parent, so the limb foreshortens as it turns through depth.
      const p = out[parent]!;
      const ra: Point = [A[j]![0] - A[parent]![0], A[j]![1] - A[parent]![1]];
      const rb: Point = [B[j]![0] - B[parent]![0], B[j]![1] - B[parent]![1]];
      out[j] = [p[0] + ra[0] + (rb[0] - ra[0]) * t, p[1] + ra[1] + (rb[1] - ra[1]) * t];
      continue;
    }
    const va: Point = [A[j]![0] - A[parent]![0], A[j]![1] - A[parent]![1]];
    const vb: Point = [B[j]![0] - B[parent]![0], B[j]![1] - B[parent]![1]];
    const la = Math.hypot(va[0], va[1]);
    const lb = Math.hypot(vb[0], vb[1]);
    if (la < 1e-6 || lb < 1e-6) {
      out[j] = lin(j);
      continue;
    }
    const aa = Math.atan2(va[1], va[0]);
    let d = delta(aa, Math.atan2(vb[1], vb[0]));
    const hint = turn[j];
    if (hint && Math.abs(d) > Math.PI / 2 && Math.sign(d) !== hint) {
      d += hint * 2 * Math.PI;
    }
    const ang = aa + d * t;
    const l = la + (lb - la) * t;
    const p = out[parent]!;
    out[j] = [p[0] + Math.cos(ang) * l, p[1] + Math.sin(ang) * l];
  }
  // Planted hands and feet (same place at both ends) stay put: solve the elbow or knee so the
  // limb reaches them with its own length, bending to the side of the end pose where it is bent
  // most. A limb drawn nearly straight can lean a hair either way, which says nothing.
  for (const [root, mid, end] of LIMBS) {
    if (!A[end] || !B[end] || !A[mid] || !A[root] || depth.includes(end) || depth.includes(mid))
      continue;
    if (Math.hypot(A[end]![0] - B[end]![0], A[end]![1] - B[end]![1]) > 0.5) continue;
    const l1 = lerpLen(A, B, root, mid, t);
    const l2 = lerpLen(A, B, mid, end, t);
    const side = bendSide(A, B, root, mid, end) || 1;
    const target = lin(end);
    const r = out[root]!;
    const m = twoBone(r, target, l1, l2, side);
    out[mid] = m;
    // The end itself follows only when the limb can reach it.
    const dir = norm2(sub(target, m));
    out[end] = [m[0] + dir[0] * l2, m[1] + dir[1] * l2];
  }
  return out as Record<K, Point>;
}

/** Which way a limb bends: the side of whichever end pose bends it most, 0 if neither does. */
function bendSide(
  A: Record<string, Point>,
  B: Record<string, Point>,
  root: string,
  mid: string,
  end: string,
): number {
  const bend = (P: Record<string, Point>) => {
    if (!P[root] || !P[mid] || !P[end]) return 0;
    const u = sub(P[end]!, P[root]!);
    const v = sub(P[mid]!, P[root]!);
    return cross(u, v) / (Math.hypot(u[0], u[1]) * Math.hypot(v[0], v[1]) || 1);
  };
  const bendA = bend(A);
  const bendB = bend(B);
  return Math.sign(Math.abs(bendA) >= Math.abs(bendB) ? bendA : bendB);
}

const LIMBS: [string, string, string][] = [
  ["sh", "el", "ha"],
  ["sh", "el2", "ha2"],
  ["hip", "kn", "ft"],
  ["hip", "kn2", "ft2"],
];
const sub = (a: Point, b: Point): Point => [a[0] - b[0], a[1] - b[1]];
const cross = (a: Point, b: Point) => a[0] * b[1] - a[1] * b[0];
const norm2 = (v: Point): Point => {
  const l = Math.hypot(v[0], v[1]) || 1;
  return [v[0] / l, v[1] / l];
};
function lerpLen(
  A: Record<string, Point>,
  B: Record<string, Point>,
  p: string,
  q: string,
  t: number,
) {
  const la = Math.hypot(A[q]![0] - A[p]![0], A[q]![1] - A[p]![1]);
  const lb = Math.hypot(B[q]![0] - B[p]![0], B[q]![1] - B[p]![1]);
  return la + (lb - la) * t;
}

/** Where the middle joint goes so two bones from `root` reach `target`; `side` picks the bend. */
export function twoBone(root: Point, target: Point, l1: number, l2: number, side: number): Point {
  const v = sub(target, root);
  const d = Math.min(l1 + l2 - 1e-6, Math.max(Math.abs(l1 - l2) + 1e-6, Math.hypot(v[0], v[1])));
  const base = Math.atan2(v[1], v[0]);
  const ang = Math.acos(Math.min(1, Math.max(-1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))));
  const a = base + side * ang;
  return [root[0] + Math.cos(a) * l1, root[1] + Math.sin(a) * l1];
}

/** The two end poses of a movement, an optional pose halfway, and the hints for `interpolatePose`. */
export type SceneMotion<K extends string> = {
  a: Record<K, Point>;
  b: Record<K, Point>;
  mid?: Record<K, Point> | undefined;
  turn?: Partial<Record<K, 1 | -1>> | undefined;
  depth?: readonly K[] | undefined;
  /** Where the figure stands, if not on the demo's floor. */
  floorAt?: number | undefined;
};

/** The demo's floor line; y grows downwards. */
export const FLOOR_Y = 91;

/**
 * The pose at t (0 = a, 1 = b), through the halfway pose at t = 0.5 when there is one. A hand or
 * foot never goes below the floor: turning around hip and knee, a foot stepping from one spot on
 * the floor to another would otherwise dip through it halfway.
 */
export function poseAt<K extends string>(sc: SceneMotion<K>, t: number): Record<K, Point> {
  const { a, b, mid, turn, depth } = sc;
  const [from, to, u] = !mid ? [a, b, t] : t < 0.5 ? [a, mid, t * 2] : [mid, b, (t - 0.5) * 2];
  return keepAboveFloor(interpolatePose(from, to, u, turn, depth), from, to, sc.floorAt ?? FLOOR_Y);
}

/**
 * Lifts a hand or foot that is below the floor back onto it, solving the elbow or knee so both
 * bones keep their length. The limb bends to the side of the end pose where it is bent most, as
 * a planted limb does: halfway, a nearly straight leg can lean a hair either way.
 */
function keepAboveFloor<K extends string>(
  pose: Record<K, Point>,
  from: Record<K, Point>,
  to: Record<K, Point>,
  floor: number,
): Record<K, Point> {
  const out = pose as Record<string, Point>;
  const A = from as Record<string, Point>;
  const B = to as Record<string, Point>;
  for (const [root, mid, end] of LIMBS) {
    const r = out[root];
    const m = out[mid];
    const e = out[end];
    if (!r || !m || !e || e[1] <= floor || r[1] >= floor) continue;
    const l1 = Math.hypot(m[0] - r[0], m[1] - r[1]);
    const l2 = Math.hypot(e[0] - m[0], e[1] - m[1]);
    const side = bendSide(A, B, root, mid, end) || Math.sign(cross(sub(e, r), sub(m, r))) || 1;
    const target: Point = [e[0], floor];
    const knee = twoBone(r, target, l1, l2, side);
    const dir = norm2(sub(target, knee));
    out[mid] = knee;
    out[end] = [knee[0] + dir[0] * l2, knee[1] + dir[1] * l2];
  }
  return pose;
}
