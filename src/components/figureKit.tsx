/* eslint-disable react-refresh/only-export-components -- drawing helpers shared by the figures, not a component module */
/**
 * Shared drawing kit for the exercise figures (side view and front view): geometry along a bone,
 * the light, the clay colours, hands, and how a body mass and a glowing muscle are drawn.
 */
import { useId, type ReactNode } from "react";
import type { Region } from "@/lib/muscleRegions";

export type P = [number, number];
export type J = "head" | "sh" | "hip" | "kn" | "ft" | "el" | "ha" | "kn2" | "ft2" | "el2" | "ha2";
type Seg = "torso" | "thigh" | "shin" | "upper" | "fore";
/** [u along the bone (0 = start joint, 1 = end joint), front width, back width] */
export type Profile = [number, number, number][];
export type Grip = "fist" | "flat" | "open";

export const f2 = (p: P) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`;
export const add = (a: P, b: P): P => [a[0] + b[0], a[1] + b[1]];
export const mul = (a: P, k: number): P => [a[0] * k, a[1] * k];
export const norm = (v: P): P => {
  const l = Math.hypot(v[0], v[1]) || 1;
  return [v[0] / l, v[1] / l];
};
/** Where the light comes from, on screen (top left). */
export const LIGHT: P = norm([-0.55, -0.83]);

export const SKIN = "color-mix(in oklab, var(--foreground) 86%, var(--card))";
export const SKIN_FAR = "color-mix(in oklab, var(--foreground) 46%, var(--card))";
// Short hair in the same matte material, a shade darker, as on a clay bust.
export const HAIR = "color-mix(in oklab, var(--foreground) 74%, var(--card))";

/** Closed Catmull-Rom spline through the points, as cubic Béziers. */
export function smooth(pts: P[]): string {
  const n = pts.length;
  let d = `M${f2(pts[0]!)}`;
  for (let i = 0; i < n; i++) {
    const p0 = pts[(i - 1 + n) % n]!;
    const p1 = pts[i]!;
    const p2 = pts[(i + 1) % n]!;
    const p3 = pts[(i + 2) % n]!;
    const c1: P = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2: P = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${f2(c1)} ${f2(c2)} ${f2(p2)}`;
  }
  return `${d}Z`;
}

/** Open Catmull-Rom spline through the points, as cubic Béziers: a curve along a muscle's fibres. */
export function smoothOpen(pts: P[]): string {
  const n = pts.length;
  let d = `M${f2(pts[0]!)}`;
  for (let i = 0; i < n - 1; i++) {
    const p0 = pts[Math.max(0, i - 1)]!;
    const p1 = pts[i]!;
    const p2 = pts[i + 1]!;
    const p3 = pts[Math.min(n - 1, i + 2)]!;
    const c1: P = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2: P = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${f2(c1)} ${f2(c2)} ${f2(p2)}`;
  }
  return d;
}

/**
 * A trainer around the foot, from the heel up round the toe and back over the laces to the ankle:
 * x along the foot from the ankle, y up (negative towards the sole). The sole is flat from heel to
 * ball, so a standing shoe rests on the floor along its length.
 */
const SHOE: P[] = [
  [-3.0, 1.2],
  [-3.45, -0.6],
  [-3.2, -2.1],
  [-1.6, -2.4],
  [2.4, -2.4],
  [6.4, -2.35],
  [8.9, -1.9],
  [9.5, -0.8],
  [8.9, 0.3],
  [6.8, 1.0],
  [4.0, 1.35],
  [1.6, 1.6],
  [0.0, 1.6],
  [-1.6, 1.5],
];
/** The sole: the shoe's bottom edge and a line a sole's thickness above it. */
const SHOE_SOLE: P[] = [
  [-3.3, -1.2],
  [-3.2, -2.1],
  [-1.6, -2.4],
  [2.4, -2.4],
  [6.4, -2.35],
  [8.9, -1.9],
  [9.4, -1.0],
  [8.4, -1.1],
  [6.2, -1.4],
  [2.4, -1.45],
  [-1.4, -1.4],
];
/** The opening round the ankle, and the laces down the instep. */
const SHOE_LINES: P[][] = [
  [
    [-2.8, 0.8],
    [-1.5, 1.15],
    [0.0, 1.25],
  ],
  [
    [1.4, 1.2],
    [3.0, 1.05],
    [4.6, 0.9],
  ],
];
// The top of the foot stays as low as the bare foot's, so a kneeling figure's shoe (its top on
// the floor) rests on the floor and does not go through it.

/** How far the sole lies below the ankle: a standing shoe's sole is this far under the floor line. */
export const SOLE = -Math.min(...SHOE.map(([, y]) => y));
const turn = ([x, y]: P, r: number): P => [
  x * Math.cos(r) - y * Math.sin(r),
  x * Math.sin(r) + y * Math.cos(r),
];

/**
 * Where a shoe's points lie for an ankle `ft`: flat when the ankle is near the floor, otherwise
 * pointing along the front of the shin, or stretched out in line with the shin when `pointed`
 * (lying on the stomach). A shoe never goes through the floor: where it would, the ankle turns
 * until the toes rest on it.
 */
function footFrame(kn: P, ft: P, face: number, floor: number, pointed: boolean) {
  const dx = ft[0] - kn[0];
  const dy = ft[1] - kn[1];
  const L = Math.hypot(dx, dy) || 1;
  const grounded = ft[1] > floor - 5 && Math.abs(dy / L) > 0.6;
  // Square to the shin, on its front: where the toes point with the ankle at rest.
  const front: P = [face * (dy / L), -face * (dx / L)];
  let along: P = grounded ? [face, 0] : pointed ? [dx / L, dy / L] : front;
  let up: P = grounded ? [0, -1] : pointed ? front : [-dx / L, -dy / L];
  const outline = (al: P, u: P) => SHOE.map(([x, y]) => add(ft, add(mul(al, x), mul(u, y))));
  const lowest = (pts: P[]) => Math.max(...pts.map((q) => q[1]));
  // A standing shoe's sole is exactly at the limit; only a shoe below it turns.
  const limit = floor + SOLE + 1e-6;
  let pts = outline(along, up);
  if (lowest(pts) > limit) {
    // Turn the shortest way towards lying flat, with the toes on the side they already point to
    // (away from the knee when they point straight up or down), until the shoe rests on the floor.
    const forward = Math.abs(along[0]) > 0.1 ? along[0] > 0 : dx >= 0;
    let d = (forward ? 0 : Math.PI) - Math.atan2(along[1], along[0]);
    while (d <= -Math.PI) d += 2 * Math.PI;
    while (d > Math.PI) d -= 2 * Math.PI;
    const step = (Math.sign(d) * Math.PI) / 180;
    for (let i = 0; i < Math.round(Math.abs(d) / Math.abs(step || 1)) && lowest(pts) > limit; i++) {
      along = turn(along, step);
      up = turn(up, step);
      pts = outline(along, up);
    }
  }
  return ([x, y]: P): P => add(ft, add(mul(along, x), mul(up, y)));
}

/** The outline of the shoe at the ankle `ft` (see footFrame). */
export function footPoints(kn: P, ft: P, face: number, floor: number, pointed = false): P[] {
  return SHOE.map(footFrame(kn, ft, face, floor, pointed));
}

/** A shoe as drawn: its outline, its sole, and the lines of its opening and laces. */
export function shoe(kn: P, ft: P, face: number, floor: number, pointed = false) {
  const pt = footFrame(kn, ft, face, floor, pointed);
  return {
    d: smooth(SHOE.map(pt)),
    sole: smooth(SHOE_SOLE.map(pt)),
    lines: SHOE_LINES.map((l) => smoothOpen(l.map(pt))).join(" "),
  };
}

/** Darker clay than the skin, with a dark sole, and the lines of its opening and laces. */
export function renderShoe(s: { d: string; sole: string; lines: string }, clip: string): ReactNode {
  return (
    <g clipPath={`url(#${clip})`}>
      <path d={s.d} fill="#000" opacity={0.24} />
      <path d={s.sole} data-sole="" fill="#000" opacity={0.42} />
      <path
        d={s.lines}
        fill="none"
        stroke="rgba(0,0,0,0.3)"
        strokeWidth={0.35}
        strokeLinecap="round"
      />
    </g>
  );
}

export type Frame = { at: (u: number) => P; d: P; n: P; L: number };
export function frame(p: P, q: P, face: number): Frame {
  const dx = q[0] - p[0];
  const dy = q[1] - p[1];
  const L = Math.hypot(dx, dy) || 1;
  const d: P = [dx / L, dy / L];
  return {
    at: (u) => [p[0] + d[0] * L * u, p[1] + d[1] * L * u],
    d,
    n: [face * d[1], -face * d[0]],
    L,
  };
}

/** The angle that turns direction u into direction v, the short way (positive: clockwise on screen). */
export const turnBetween = (u: P, v: P) =>
  Math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]);

/** How far a fully turned end is drawn in towards its joint (see PartOpts.bend). */
const TUCK = 0.35;

export type PartOpts = {
  /**
   * Turn the part's end past its end joint (profile rows past u = 1) round that joint, by this
   * angle at the far end and less nearer the joint, and draw it in towards the joint as it turns.
   * The torso's end is the buttocks: bent towards the thigh, they wrap round a bent hip instead of
   * sticking out along the torso.
   */
  bend?: number;
  /** How far the rounded start reaches past the first profile row, as `round` does for both ends. */
  startRound?: number;
};

/**
 * Turns a point at `u` along a part round the end joint `q`, as PartOpts.bend describes; `span` is
 * how far the profile reaches past the joint.
 */
function bender(q: P, bend: number, span: number) {
  return (pt: P, u: number): P => {
    if (!bend || u <= 1 || span <= 0) return pt;
    const w = Math.min(1, (u - 1) / span);
    const r = bend * w;
    const k = 1 - TUCK * w * Math.min(1, Math.abs(bend) / (Math.PI / 2));
    const [x, y] = [(pt[0] - q[0]) * k, (pt[1] - q[1]) * k];
    return [q[0] + x * Math.cos(r) - y * Math.sin(r), q[1] + x * Math.sin(r) + y * Math.cos(r)];
  };
}

/** A body part along a bone: the front contour down one side, the back contour up the other. */
export function part(
  p: P,
  q: P,
  face: number,
  prof: Profile,
  round = 0.7,
  opts: PartOpts = {},
): string {
  const { at, d, n } = frame(p, q, face);
  const first = prof[0]!;
  const last = prof[prof.length - 1]!;
  const span = last[0] - 1;
  const bent = bender(q, opts.bend ?? 0, span);
  const front = prof.map(([u, f]) => bent(add(at(u), mul(n, f)), u));
  const back = [...prof].reverse().map(([u, , b]) => bent(add(at(u), mul(n, -b)), u));
  // The rounded end lies past the last row, so it turns all the way.
  const end = bent(
    add(
      at(last[0]),
      add(mul(d, ((last[1] + last[2]) / 2) * round), mul(n, (last[1] - last[2]) / 2)),
    ),
    1 + 2 * Math.max(span, 0),
  );
  const startRound = opts.startRound ?? round;
  const start = add(
    at(first[0]),
    add(mul(d, (-(first[1] + first[2]) / 2) * startRound), mul(n, (first[1] - first[2]) / 2)),
  );
  return smooth([...front, end, ...back, start]);
}

/** The light falls across a part from its lit edge to its shaded edge. */
export function lightAcross(p: P, q: P, face: number, prof: Profile): [P, P] {
  const { at, n } = frame(p, q, face);
  const w = Math.max(...prof.map((r) => Math.max(r[1], r[2])));
  const s = n[0] * LIGHT[0] + n[1] * LIGHT[1] >= 0 ? 1 : -1;
  const mid = at(0.5);
  return [add(mid, mul(n, s * w)), add(mid, mul(n, -s * w))];
}

/** Narrow a muscle region towards its ends, so it reads as a muscle belly and not a patch. */
export const taper = (prof: Profile): Profile =>
  prof.map(([u, f, b], i) => {
    const k = i === 0 || i === prof.length - 1 ? 0.55 : 1;
    const mid = (f - b) / 2;
    return [u, mid + (f - mid) * k, -(mid - (mid + b) * k)];
  });

export type HandShape = { d: string; thumb: string; lines: [P, P][] };

/** How far back along the forearm a fist's wrist lies from the handle it grips. */
export const WRIST = 1.8;

/** Hand: a fist around a bar, flat on the floor, or relaxed. Fingers and thumb read as a hand. */
export function hand(el: P, ha: P, face: number, grip: Grip, floor: number): HandShape {
  let pt: (q: P) => P;
  let outline: P[];
  let thumb: P[];
  let lines: [P, P][];
  if (grip === "flat") {
    const y0 = Math.min(floor, ha[1]);
    pt = ([x, y]) => [ha[0] + face * x, y0 + y];
    outline = [
      [-1.7, -1.5],
      [0.8, -1.9],
      [3.2, -1.4],
      [5.4, -0.9],
      [7.3, -0.45],
      [7.9, 0.15],
      [7.1, 0.5],
      [1.0, 0.5],
      [-1.9, 0.2],
    ];
    thumb = [
      [1.3, -1.8],
      [3.4, -2.3],
      [4.5, -1.7],
      [2.9, -1.3],
    ];
    lines = [
      [
        [4.9, -0.6],
        [7.0, -0.25],
      ],
      [
        [5.1, -0.05],
        [7.3, 0.2],
      ],
    ];
  } else {
    const { at, d, n } = frame(el, ha, face);
    // A fist closes round the handle at the hand joint: its wrist lies a little back along the arm.
    const base = grip === "fist" ? add(at(1), mul(d, -WRIST)) : at(1);
    pt = ([x, y]) => add(base, add(mul(d, x), mul(n, y)));
    if (grip === "fist") {
      outline = [
        [-0.6, 1.7],
        [0.8, 2.3],
        [2.6, 2.4],
        [3.9, 1.6],
        [4.3, 0.2],
        [4.0, -1.4],
        [2.9, -2.1],
        [1.2, -2.0],
        [-0.6, -1.5],
      ];
      thumb = [
        [0.5, 1.7],
        [2.2, 2.9],
        [3.4, 2.3],
        [2.1, 1.4],
      ];
      lines = [
        [
          [3.0, 1.0],
          [4.1, 0.9],
        ],
        [
          [3.1, 0.0],
          [4.25, -0.1],
        ],
        [
          [3.0, -0.9],
          [4.05, -1.0],
        ],
      ];
    } else {
      outline = [
        [-0.5, 1.5],
        [1.8, 1.8],
        [4.0, 1.4],
        [5.8, 0.9],
        [6.6, 0.2],
        [6.2, -0.6],
        [4.6, -0.9],
        [2.4, -1.5],
        [-0.5, -1.4],
      ];
      thumb = [
        [1.0, 1.4],
        [2.8, 2.6],
        [3.9, 2.4],
        [2.6, 1.3],
      ];
      lines = [
        [
          [4.4, 0.7],
          [6.1, 0.35],
        ],
        [
          [4.4, -0.1],
          [6.2, -0.2],
        ],
      ];
    }
  }
  return {
    d: smooth(outline.map(pt)),
    thumb: smooth(thumb.map(pt)),
    lines: lines.map(([p, q]) => [pt(p), pt(q)]),
  };
}

/** One shaded part inside a mass: its outline and where the light falls across it. */
export type Piece = { d: string; lit: P; dark: P };
export const piece = (p: P, q: P, face: number, prof: Profile, opts: PartOpts = {}): Piece => {
  const [lit, dark] = lightAcross(p, q, face, prof);
  return { d: part(p, q, face, prof, 0.7, opts), lit, dark };
};
export const SHADE_STOPS = (
  <>
    <stop offset="0" stopColor="#fff" stopOpacity="0.22" />
    <stop offset="0.42" stopColor="#fff" stopOpacity="0" />
    <stop offset="0.84" stopColor="#000" stopOpacity="0.4" />
    {/* A faint rim of light along the shaded edge lifts the figure off the dark background. */}
    <stop offset="1" stopColor="#fff" stopOpacity="0.16" />
  </>
);

/**
 * A line of the body's definition, where one muscle meets the next: points [u, offset] along a bone
 * (offset positive towards the part's front). A groove lies in shadow, a ridge catches the light.
 */
export type DefCurve = { pts: P[]; tone: "groove" | "high" };
/** A definition curve as drawn on the body. */
export type Def = { d: string; tone: DefCurve["tone"] };

/** Definition curves along a bone, bent round its end joint as the part `host` is (PartOpts.bend). */
export function defsAlong(
  p: P,
  q: P,
  face: number,
  curves: DefCurve[],
  host: Profile,
  opts: PartOpts = {},
): Def[] {
  const { at, n } = frame(p, q, face);
  const bent = bender(q, opts.bend ?? 0, host[host.length - 1]![0] - 1);
  return curves.map(({ pts, tone }) => ({
    d: smoothOpen(pts.map(([u, o]) => bent(add(at(u), mul(n, o)), u))),
    tone,
  }));
}

/**
 * Fill a mass as one form, then light it as one form (blurred so its joints have no seams). Its
 * definition curves are blurred with the light, so they read as soft folds and ridges, not lines.
 */
export function renderMass(
  uid: string,
  key: string,
  pieces: Piece[],
  opts: { shadowOn?: string; fill?: string; cast?: P; defs?: Def[] } = {},
): ReactNode {
  const fill = opts.fill ?? SKIN;
  const cast = opts.cast ?? mul(LIGHT, -1.8);
  return (
    <g key={key}>
      <defs>
        <clipPath id={`${uid}${key}`}>
          {pieces.map((p, i) => (
            <path key={i} d={p.d} />
          ))}
        </clipPath>
        {pieces.map((p, i) => (
          <linearGradient
            key={i}
            id={`${uid}${key}g${i}`}
            gradientUnits="userSpaceOnUse"
            x1={p.lit[0]}
            y1={p.lit[1]}
            x2={p.dark[0]}
            y2={p.dark[1]}
          >
            {SHADE_STOPS}
          </linearGradient>
        ))}
      </defs>
      {opts.shadowOn && (
        <g clipPath={`url(#${uid}${opts.shadowOn})`}>
          <g
            transform={`translate(${cast[0]} ${cast[1]})`}
            filter={`url(#${uid}blur)`}
            opacity={0.28}
          >
            {pieces.map((p, i) => (
              <path key={i} d={p.d} fill="#000" />
            ))}
          </g>
        </g>
      )}
      {pieces.map((p, i) => (
        <path key={i} d={p.d} fill={fill} />
      ))}
      <g clipPath={`url(#${uid}${key})`}>
        <g filter={`url(#${uid}blur)`}>
          {pieces.map((p, i) => (
            <path key={i} d={p.d} fill={`url(#${uid}${key}g${i})`} />
          ))}
          {opts.defs?.map((df, i) => (
            <path
              key={`d${i}`}
              d={df.d}
              data-def=""
              fill="none"
              stroke={df.tone === "groove" ? "#000" : "#fff"}
              strokeOpacity={df.tone === "groove" ? 0.36 : 0.3}
              strokeWidth={df.tone === "groove" ? 1 : 1.2}
              strokeLinecap="round"
            />
          ))}
        </g>
      </g>
    </g>
  );
}

/** A working muscle as drawn: its shape, the body part it lies on, and its fibres. */
export type MuscleShape = {
  /** The muscle's outline (several subpaths when it is in blocks). */
  region: string;
  /** The body part it lies on: nothing of the muscle reaches outside it. */
  host: string;
  /** Curves along the muscle's fibres; empty for none. */
  fibers: string;
  /** Separate blocks (a six-pack's, a pair of pectorals), each drawn and lit on its own. */
  blocks?: string[];
};

/**
 * A muscle lying on a body part: `prof` is the muscle inside the part, `host` the part itself.
 * Its fibres run along the bone, a third and two thirds of the way across the muscle.
 */
export function muscleShape(
  p: P,
  q: P,
  face: number,
  prof: Profile,
  host: Profile,
  opts: PartOpts = {},
): MuscleShape {
  const { at, n } = frame(p, q, face);
  const bend = opts.bend ?? 0;
  const bent = bender(q, bend, prof[prof.length - 1]![0] - 1);
  const fibre = (s: number) =>
    smoothOpen(prof.map(([u, f, b]) => bent(add(at(u), mul(n, f - s * (f + b))), u)));
  return {
    region: part(p, q, face, prof, 0.4, { bend }),
    host: part(p, q, face, host, 0.7, opts),
    fibers: `${fibre(1 / 3)} ${fibre(2 / 3)}`,
  };
}

/**
 * A working muscle: a sharp shape in the muscle's colour that glows softly onto the skin around
 * it, lit and shaded as a volume, with its fibres along it, all inside its body part. The colour
 * class and the opacity sit on the group, so a body map's `opacity-0` hides every layer of it.
 */
export function renderMuscle(
  uid: string,
  key: string,
  m: MuscleShape,
  opacity: number,
  cls: string | undefined,
  region: Region,
): ReactNode {
  const blocks = m.blocks ?? [m.region];
  const block = m.blocks ? { "data-block": "" } : {};
  return (
    <g
      key={key}
      data-muscle={region}
      className={cls ?? "fill-coral"}
      opacity={opacity}
      clipPath={`url(#${uid}c${key})`}
    >
      <defs>
        <clipPath id={`${uid}c${key}`}>
          <path d={m.host} />
        </clipPath>
      </defs>
      <path d={m.region} opacity={0.6} filter={`url(#${uid}soft)`} />
      {blocks.map((d, i) => (
        <path key={i} d={d} {...block} />
      ))}
      {blocks.map((d, i) => (
        <path key={`l${i}`} d={d} fill={`url(#${uid}mshade)`} />
      ))}
      {m.fibers && (
        <path
          d={m.fibers}
          data-fibers=""
          fill="none"
          stroke="#000"
          strokeOpacity={0.2}
          strokeWidth={0.22}
          strokeLinecap="round"
        />
      )}
    </g>
  );
}

/**
 * The near hand once more, drawn over what it holds: the fist closes round the handle, the handle
 * passing behind its fingers. Same outline, light and fingers as the hand in the figure.
 */
export function GripHand({
  el,
  ha,
  face,
  grip,
  floor = 91,
  fill = SKIN,
}: {
  el: P;
  ha: P;
  face: number;
  grip: Grip;
  floor?: number;
  fill?: string;
}) {
  const uid = useId().replace(/:/g, "");
  const h = hand(el, ha, face, grip, floor);
  const [lit, dark] = [add(ha, mul(LIGHT, 3)), add(ha, mul(LIGHT, -3))];
  return (
    <g data-grip="">
      <defs>
        <linearGradient
          id={`${uid}grip`}
          gradientUnits="userSpaceOnUse"
          x1={lit[0]}
          y1={lit[1]}
          x2={dark[0]}
          y2={dark[1]}
        >
          {SHADE_STOPS}
        </linearGradient>
      </defs>
      <path
        d={h.d}
        fill={fill}
        stroke="rgba(0,0,0,0.32)"
        strokeWidth={0.9}
        strokeLinejoin="round"
      />
      <path d={h.d} fill={`url(#${uid}grip)`} />
      {renderHandDetails(h, false, fill)}
    </g>
  );
}

/** Thumb and the lines between the fingers. */
export function renderHandDetails(h: HandShape, far = false, fill?: string): ReactNode {
  return (
    <g stroke={far ? "rgba(0,0,0,0.12)" : "rgba(0,0,0,0.2)"} strokeWidth={0.25} fill="none">
      <path d={h.thumb} fill={fill ?? (far ? SKIN_FAR : SKIN)} />
      {h.lines.map(([p, q], i) => (
        <path key={i} d={`M${f2(p)} L${f2(q)}`} strokeLinecap="round" />
      ))}
    </g>
  );
}

/**
 * What every figure uses: a soft blur for a muscle's glow and for shadows, a wider one for shading,
 * and the light over a working muscle (from its top left corner to its bottom right, as the body's).
 */
export function figureFilters(uid: string): ReactNode {
  return (
    <defs>
      <filter id={`${uid}soft`} x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="1" />
      </filter>
      <filter id={`${uid}blur`} x="-20%" y="-20%" width="140%" height="140%">
        <feGaussianBlur stdDeviation="1.1" />
      </filter>
      <linearGradient id={`${uid}mshade`} x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="#fff" stopOpacity="0.34" />
        <stop offset="0.45" stopColor="#fff" stopOpacity="0" />
        <stop offset="1" stopColor="#000" stopOpacity="0.3" />
      </linearGradient>
    </defs>
  );
}
