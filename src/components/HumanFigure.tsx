import { useId } from "react";

/**
 * SPIKE: an anatomical human figure drawn from the demo skeleton (side view), styled after a matte
 * clay sculpture. Each body part is a smooth outline with a front and a back contour along its
 * bone; one light from the top left shades every part the same way, so the body reads as one form.
 */
type P = [number, number];
type J = "head" | "sh" | "hip" | "kn" | "ft" | "el" | "ha" | "kn2" | "ft2" | "el2" | "ha2";
type Seg = "torso" | "thigh" | "shin" | "upper" | "fore";
/** [u along the bone (0 = start joint, 1 = end joint), front width, back width] */
type Profile = [number, number, number][];
export type Grip = "fist" | "flat" | "open";

const f2 = (p: P) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`;
const add = (a: P, b: P): P => [a[0] + b[0], a[1] + b[1]];
const mul = (a: P, k: number): P => [a[0] * k, a[1] * k];
const norm = (v: P): P => {
  const l = Math.hypot(v[0], v[1]) || 1;
  return [v[0] / l, v[1] / l];
};
/** Where the light comes from, on screen (top left). */
const LIGHT: P = norm([-0.55, -0.83]);

const SKIN = "color-mix(in oklab, var(--foreground) 86%, var(--card))";
const SKIN_FAR = "color-mix(in oklab, var(--foreground) 46%, var(--card))";
// Short hair in the same matte material, a shade darker, as on a clay bust.
const HAIR = "color-mix(in oklab, var(--foreground) 74%, var(--card))";

/** Closed Catmull-Rom spline through the points, as cubic Béziers. */
function smooth(pts: P[]): string {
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

type Frame = { at: (u: number) => P; d: P; n: P; L: number };
function frame(p: P, q: P, face: number): Frame {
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

/** A body part along a bone: the front contour down one side, the back contour up the other. */
function part(p: P, q: P, face: number, prof: Profile, round = 0.7): string {
  const { at, d, n } = frame(p, q, face);
  const first = prof[0]!;
  const last = prof[prof.length - 1]!;
  const front = prof.map(([u, f]) => add(at(u), mul(n, f)));
  const back = [...prof].reverse().map(([u, , b]) => add(at(u), mul(n, -b)));
  const end = add(
    at(last[0]),
    add(mul(d, ((last[1] + last[2]) / 2) * round), mul(n, (last[1] - last[2]) / 2)),
  );
  const start = add(
    at(first[0]),
    add(mul(d, (-(first[1] + first[2]) / 2) * round), mul(n, (first[1] - first[2]) / 2)),
  );
  return smooth([...front, end, ...back, start]);
}

/** The light falls across a part from its lit edge to its shaded edge. */
function lightAcross(p: P, q: P, face: number, prof: Profile): [P, P] {
  const { at, n } = frame(p, q, face);
  const w = Math.max(...prof.map((r) => Math.max(r[1], r[2])));
  const s = n[0] * LIGHT[0] + n[1] * LIGHT[1] >= 0 ? 1 : -1;
  const mid = at(0.5);
  return [add(mid, mul(n, s * w)), add(mid, mul(n, -s * w))];
}

// Anatomy, side view, in figure units (about 86 tall). Front = chest, quads, shin; back = spine.
const TORSO: Profile = [
  [-0.16, 2.0, 2.6],
  [-0.06, 3.4, 4.4],
  [0.02, 4.8, 5.6],
  [0.14, 6.4, 6.0],
  [0.26, 6.9, 6.2],
  [0.36, 6.2, 5.9],
  [0.48, 5.3, 5.0],
  [0.62, 5.0, 4.2],
  [0.78, 5.3, 4.6],
  [0.92, 5.4, 6.2],
  [1.04, 4.8, 7.4],
  [1.16, 3.6, 6.8],
  [1.28, 2.0, 4.6],
];
const UPPER: Profile = [
  [-0.2, 2.8, 3.2],
  [-0.02, 4.3, 4.3],
  [0.18, 4.0, 3.9],
  [0.32, 3.3, 3.4],
  [0.5, 3.4, 3.6],
  [0.72, 2.9, 2.9],
  [0.92, 2.2, 2.3],
  [1.04, 2.0, 2.2],
];
const FORE: Profile = [
  [-0.04, 2.2, 2.3],
  [0.18, 2.9, 2.6],
  [0.38, 2.6, 2.3],
  [0.7, 1.9, 1.8],
  [0.98, 1.5, 1.5],
];
const THIGH: Profile = [
  [-0.06, 5.6, 6.4],
  [0.12, 6.6, 6.0],
  [0.34, 6.8, 5.5],
  [0.58, 6.1, 4.9],
  [0.8, 5.0, 4.0],
  [0.94, 3.9, 3.4],
  [1.04, 3.4, 3.2],
];
const SHIN: Profile = [
  [-0.03, 3.4, 3.2],
  [0.1, 3.0, 4.0],
  [0.24, 2.8, 4.9],
  [0.42, 2.6, 4.2],
  [0.62, 2.2, 2.7],
  [0.82, 1.8, 1.9],
  [0.98, 1.7, 1.9],
];
const NECK: Profile = [
  [0.0, 2.3, 2.6],
  [1.0, 2.8, 3.4],
];

// Working muscles, drawn over their part: a region between two offsets (negative = past the axis).
/** Narrow a muscle region towards its ends, so it reads as a muscle belly and not a patch. */
const taper = (prof: Profile): Profile =>
  prof.map(([u, f, b], i) => {
    const k = i === 0 || i === prof.length - 1 ? 0.55 : 1;
    const mid = (f - b) / 2;
    return [u, mid + (f - mid) * k, -(mid - (mid + b) * k)];
  });
const QUADS: Profile = taper(THIGH.slice(1, 6).map(([u, f]) => [u, f * 0.96, -0.8]));
const GLUTES: Profile = taper(TORSO.slice(9, 13).map(([u, , b]) => [u, -1.6, b * 0.95]));
const CHEST: Profile = taper(TORSO.slice(2, 7).map(([u, f]) => [u, f * 0.97, -2.6]));
const TRICEPS: Profile = taper(UPPER.slice(3, 8).map(([u, , b]) => [u, -0.4, b * 0.94]));
const FRONT_DELT: Profile = taper(UPPER.slice(0, 4).map(([u, f]) => [u, f * 0.95, -0.6]));
const CALF: Profile = taper(SHIN.slice(1, 5).map(([u, , b]) => [u, -0.6, b * 0.95]));

/** Head in profile: x points to the face, y up from the skull centre. */
const HEAD: P[] = [
  [-5.1, 0.6],
  [-4.6, 4.0],
  [-1.6, 6.6],
  [2.0, 6.3],
  [4.0, 4.0],
  [4.7, 1.8],
  [4.5, 0.6],
  [5.5, -0.9],
  [4.8, -1.8],
  [5.0, -2.7],
  [4.6, -4.1],
  [3.1, -5.3],
  [0.6, -4.9],
  [-2.0, -4.7],
  [-4.4, -2.5],
];
const HAIR_CAP: P[] = [
  [3.3, 4.6],
  [1.8, 6.3],
  [-1.6, 6.7],
  [-4.5, 4.3],
  [-5.0, 1.2],
  [-4.3, -0.9],
  [-3.6, 0.9],
  [-1.4, 4.0],
  [1.6, 5.0],
];

function headFrame(h: P, sh: P, face: number) {
  const up = norm([h[0] - sh[0], h[1] - sh[1]]);
  const fwd: P = [-face * up[1], face * up[0]];
  return ([x, y]: P): P => add(h, add(mul(fwd, x), mul(up, y)));
}

/** Foot: flat when the ankle is near the floor, otherwise pointing along the front of the shin. */
function foot(kn: P, ft: P, face: number, floor: number): string {
  const dx = ft[0] - kn[0];
  const dy = ft[1] - kn[1];
  const L = Math.hypot(dx, dy) || 1;
  const grounded = ft[1] > floor - 5 && Math.abs(dy / L) > 0.6;
  const along: P = grounded ? [face, 0] : [face * (dy / L), -face * (dx / L)];
  const upv: P = grounded ? [0, -1] : [-dx / L, -dy / L];
  const pt = ([x, y]: P): P => add(ft, add(mul(along, x), mul(upv, y)));
  return smooth(
    (
      [
        [-2.9, 0.5],
        [-2.6, -1.8],
        [-0.6, -2.4],
        [2.6, -1.9],
        [6.0, -1.1],
        [8.2, -0.6],
        [8.6, 0.7],
        [6.4, 1.5],
        [3.4, 1.0],
        [0.4, 1.6],
      ] as P[]
    ).map(pt),
  );
}

type HandShape = { d: string; thumb: string; lines: [P, P][] };

/** Hand: a fist around a bar, flat on the floor, or relaxed. Fingers and thumb read as a hand. */
function hand(el: P, ha: P, face: number, grip: Grip, floor: number): HandShape {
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
    const base = at(1);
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
type Piece = { d: string; lit: P; dark: P };
const piece = (p: P, q: P, face: number, prof: Profile): Piece => {
  const [lit, dark] = lightAcross(p, q, face, prof);
  return { d: part(p, q, face, prof), lit, dark };
};
const SHADE_STOPS = (
  <>
    <stop offset="0" stopColor="#fff" stopOpacity="0.22" />
    <stop offset="0.42" stopColor="#fff" stopOpacity="0" />
    <stop offset="0.84" stopColor="#000" stopOpacity="0.4" />
    {/* A faint rim of light along the shaded edge lifts the figure off the dark background. */}
    <stop offset="1" stopColor="#fff" stopOpacity="0.1" />
  </>
);

export function HumanBody({
  a,
  face,
  work,
  t,
  grip,
  floor = 91,
}: {
  a: Record<J, P>;
  face: 1 | -1;
  work: Seg[];
  t: number;
  grip: Grip;
  floor?: number;
}) {
  const uid = useId().replace(/:/g, "");
  const hot = (s: Seg) => work.includes(s);
  const glow = 0.3 + 0.7 * t;
  const push = hot("torso") || hot("upper");
  const headPt = headFrame(a.head, a.sh, face);
  const neckBase = headPt([-0.9, -3.9]);
  const headD = smooth(HEAD.map(headPt));

  // Three masses, front to back: the near arm, the near leg, and the core (torso, neck, head).
  const nearHand = hand(a.el, a.ha, face, grip, floor);
  const farHand = hand(a.el2, a.ha2, face, grip, floor);
  const core: Piece[] = [
    piece(a.sh, a.hip, face, TORSO),
    piece(neckBase, a.sh, face, NECK),
    {
      d: headD,
      lit: add(a.head, mul(LIGHT, 6)),
      dark: add(a.head, mul(LIGHT, -6)),
    },
  ];
  const leg: Piece[] = [
    piece(a.hip, a.kn, face, THIGH),
    piece(a.kn, a.ft, face, SHIN),
    {
      d: foot(a.kn, a.ft, face, floor),
      lit: add(a.ft, mul(LIGHT, 3)),
      dark: add(a.ft, mul(LIGHT, -3)),
    },
  ];
  const arm: Piece[] = [
    piece(a.sh, a.el, face, UPPER),
    piece(a.el, a.ha, face, FORE),
    { d: nearHand.d, lit: add(a.ha, mul(LIGHT, 3)), dark: add(a.ha, mul(LIGHT, -3)) },
  ];
  const all = [...core, ...leg, ...arm];
  /** Away from the light: where a part's shadow lands on what is behind it. */
  const cast = mul(LIGHT, -1.8);

  /** Fill a mass as one form, then light it as one form (blurred so its joints have no seams). */
  const mass = (key: string, pieces: Piece[], shadowOn?: string, fill = SKIN) => (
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
      {shadowOn && (
        <g clipPath={`url(#${uid}${shadowOn})`}>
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
        </g>
      </g>
    </g>
  );

  /** A working muscle glows from inside its body part: soft edges, clipped to the part. */
  const muscle = (
    key: string,
    p: P,
    q: P,
    prof: Profile,
    on: boolean,
    host: Profile,
    far = false,
  ) =>
    on ? (
      <g key={key}>
        <defs>
          <clipPath id={`${uid}c${key}`}>
            <path d={part(p, q, face, host)} />
          </clipPath>
        </defs>
        <path
          d={part(p, q, face, prof, 0.4)}
          className="fill-coral"
          opacity={far ? glow * 0.55 : glow * 0.92}
          filter={`url(#${uid}soft)`}
          clipPath={`url(#${uid}c${key})`}
        />
      </g>
    ) : null;

  const handDetails = (h: HandShape, far = false) => (
    <g stroke={far ? "rgba(0,0,0,0.12)" : "rgba(0,0,0,0.2)"} strokeWidth={0.25} fill="none">
      <path d={h.thumb} fill={far ? SKIN_FAR : SKIN} />
      {h.lines.map(([p, q], i) => (
        <path key={i} d={`M${f2(p)} L${f2(q)}`} strokeLinecap="round" />
      ))}
    </g>
  );

  // Contact shadows where hands and feet meet the floor.
  const contacts: P[] = [];
  for (const [k, ft] of [
    [a.kn, a.ft],
    [a.kn2, a.ft2],
  ] as [P, P][]) {
    void k;
    if (ft[1] > floor - 5) contacts.push([ft[0] + face * 2.6, floor + 0.4]);
  }
  for (const ha of [a.ha, a.ha2])
    if (ha[1] > floor - 2.5) contacts.push([ha[0] + face * 2.6, floor + 0.3]);

  return (
    <g>
      <defs>
        <filter id={`${uid}soft`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="1" />
        </filter>
        <filter id={`${uid}blur`} x="-20%" y="-20%" width="140%" height="140%">
          <feGaussianBlur stdDeviation="1.1" />
        </filter>
      </defs>
      {contacts.map(([x, y], i) => (
        <ellipse
          key={i}
          cx={x}
          cy={y}
          rx="5.2"
          ry="1.1"
          fill="#000"
          opacity="0.45"
          filter={`url(#${uid}soft)`}
        />
      ))}

      {/* Far side, behind the torso, in shade. */}
      {mass(
        "farLeg",
        [
          piece(a.hip, a.kn2, face, THIGH),
          piece(a.kn2, a.ft2, face, SHIN),
          {
            d: foot(a.kn2, a.ft2, face, floor),
            lit: add(a.ft2, mul(LIGHT, 3)),
            dark: add(a.ft2, mul(LIGHT, -3)),
          },
        ],
        undefined,
        SKIN_FAR,
      )}
      {muscle("farQuads", a.hip, a.kn2, QUADS, hot("thigh"), THIGH, true)}
      {mass(
        "farArm",
        [
          piece(a.sh, a.el2, face, UPPER),
          piece(a.el2, a.ha2, face, FORE),
          { d: farHand.d, lit: add(a.ha2, mul(LIGHT, 3)), dark: add(a.ha2, mul(LIGHT, -3)) },
        ],
        undefined,
        SKIN_FAR,
      )}
      {handDetails(farHand, true)}
      {muscle("farTriceps", a.sh, a.el2, TRICEPS, hot("upper"), UPPER, true)}

      {/* One outline around the whole near body; the fills on top hide every inner edge. */}
      <g fill={SKIN} stroke="rgba(0,0,0,0.32)" strokeWidth={0.9} strokeLinejoin="round">
        {all.map((p, i) => (
          <path key={i} d={p.d} />
        ))}
      </g>

      {mass("core", core)}
      <path d={smooth(HAIR_CAP.map(headPt))} fill={HAIR} clipPath={`url(#${uid}core)`} />
      <path
        d={`M${f2(headPt([-0.1, 1.2]))} C${f2(headPt([-1.7, 1.4]))} ${f2(headPt([-1.9, -1.5]))} ${f2(headPt([-0.3, -1.8]))}`}
        fill="none"
        stroke="rgba(0,0,0,0.2)"
        strokeWidth="0.35"
        strokeLinecap="round"
      />
      <ellipse
        cx={headPt([3.4, 0.9])[0]}
        cy={headPt([3.4, 0.9])[1]}
        rx="1.15"
        ry="0.75"
        fill="#000"
        opacity="0.2"
        filter={`url(#${uid}soft)`}
        clipPath={`url(#${uid}core)`}
      />
      <path
        d={`M${f2(headPt([2.6, 2.1]))} Q${f2(headPt([3.8, 2.5]))} ${f2(headPt([4.6, 1.9]))}`}
        fill="none"
        stroke="#fff"
        strokeOpacity="0.18"
        strokeWidth="0.45"
        strokeLinecap="round"
      />
      {muscle("chest", a.sh, a.hip, CHEST, push, TORSO)}
      {muscle("glutes", a.sh, a.hip, GLUTES, hot("thigh"), TORSO)}

      {mass("leg", leg, "core")}
      {muscle("quads", a.hip, a.kn, QUADS, hot("thigh"), THIGH)}
      {muscle("calf", a.kn, a.ft, CALF, hot("shin"), SHIN)}

      {mass("arm", arm, "core")}
      {muscle("triceps", a.sh, a.el, TRICEPS, hot("upper"), UPPER)}
      {muscle("frontDelt", a.sh, a.el, FRONT_DELT, push, UPPER)}
      {muscle("forearm", a.el, a.ha, FORE, hot("fore"), FORE)}
      {handDetails(nearHand)}
    </g>
  );
}
