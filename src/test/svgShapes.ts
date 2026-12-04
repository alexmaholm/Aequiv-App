import type { Point } from "@/lib/poseMotion";

/**
 * The points a path's curves pass through, one list per subpath: each M and L point, and the end
 * point of each C and Q segment. Control points are left out.
 */
export function subpaths(d: string): Point[][] {
  const out: Point[][] = [];
  for (const [, c, args] of d.matchAll(/([MLCQZ])([^MLCQZ]*)/gi)) {
    const cmd = c!.toUpperCase();
    if (cmd === "Z") continue;
    const n = (args!.match(/-?\d+(?:\.\d+)?/g) ?? []).map(Number);
    const step = cmd === "C" ? 6 : cmd === "Q" ? 4 : 2;
    if (cmd === "M" || out.length === 0) out.push([]);
    const cur = out[out.length - 1]!;
    for (let i = 0; i + step <= n.length; i += step) cur.push([n[i + step - 2]!, n[i + step - 1]!]);
  }
  return out;
}

/** Every point a path passes through, all subpaths together. */
export const pathPoints = (d: string): Point[] => subpaths(d).flat();

/**
 * The body's outlines in drawing order: the paths of the group drawn with the outline stroke. From
 * the side: torso, neck, head, thigh, shin, foot, upper arm, forearm, hand.
 */
export function outlineGroup(html: string): Point[][] {
  const group = /stroke="rgba\(0,0,0,0\.32\)"[^>]*>(.*?)<\/g>/.exec(html)![1]!;
  return [...group.matchAll(/ d="([^"]+)"/g)].map((m) => pathPoints(m[1]!));
}

/** Whether a point lies inside a polygon (even-odd). */
export function inside(q: Point, poly: Point[]): boolean {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]!;
    const [xj, yj] = poly[j]!;
    if (yi > q[1] !== yj > q[1] && q[0] < ((xj - xi) * (q[1] - yi)) / (yj - yi) + xi) c = !c;
  }
  return c;
}

/** The shortest distance from a point to a polygon's edge. */
export function distanceTo(q: Point, poly: Point[]): number {
  let best = Infinity;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[j]!;
    const b = poly[i]!;
    const ab: Point = [b[0] - a[0], b[1] - a[1]];
    const L2 = ab[0] * ab[0] + ab[1] * ab[1] || 1;
    const s = Math.max(0, Math.min(1, ((q[0] - a[0]) * ab[0] + (q[1] - a[1]) * ab[1]) / L2));
    best = Math.min(best, Math.hypot(q[0] - a[0] - s * ab[0], q[1] - a[1] - s * ab[1]));
  }
  return best;
}
