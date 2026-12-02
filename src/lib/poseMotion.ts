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
 * The pose at t (0 = a, 1 = b). `turn` picks the direction for a joint whose rotation is close to
 * 180°, where the shortest way round is ambiguous: 1 = clockwise on screen, -1 = counter-clockwise.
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
    if (hint && Math.abs(d) > (150 * Math.PI) / 180 && Math.sign(d) !== hint) {
      d += hint * 2 * Math.PI;
    }
    const ang = aa + d * t;
    const l = la + (lb - la) * t;
    const p = out[parent]!;
    out[j] = [p[0] + Math.cos(ang) * l, p[1] + Math.sin(ang) * l];
  }
  return out as Record<K, Point>;
}
