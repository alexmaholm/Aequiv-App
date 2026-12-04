import { useId } from "react";
import type { Region } from "@/lib/muscleRegions";
import {
  add,
  defsAlong,
  f2,
  figureFilters,
  hand,
  HAIR,
  LIGHT,
  mul,
  muscleShape,
  norm,
  part,
  piece,
  renderHandDetails,
  renderMass,
  renderMuscle,
  renderShoe,
  SKIN,
  smooth,
  smoothOpen,
  taper,
  type DefCurve,
  type Grip,
  type J,
  type P,
  type Piece,
  type Profile,
} from "@/components/figureKit";

/**
 * The exercise figure seen from the front, in the same clay material and light as the side view.
 * The skeleton has one shoulder and one hip point in the middle; the shoulder and hip joints are
 * set out to either side, and each arm and leg hangs from its own joint.
 */

// Widths across the body: torso symmetric; on a limb the "front" width is its outer side.
// An athletic V: broad across the chest and lats, narrow at the waist, the hips no wider than the chest.
const TORSO: Profile = [
  [-0.16, 2.6, 2.6],
  [-0.06, 6.4, 6.4],
  [0.03, 8.6, 8.6],
  [0.16, 8.5, 8.5],
  [0.32, 8.0, 8.0],
  [0.5, 6.8, 6.8],
  [0.7, 6.3, 6.3],
  [0.88, 6.9, 6.9],
  [1.02, 7.3, 7.3],
  [1.14, 6.4, 6.4],
  [1.24, 4.0, 4.0],
];
const NECK: Profile = [
  [0.0, 2.5, 2.5],
  [1.0, 3.2, 3.2],
];
const UPPER: Profile = [
  [-0.18, 3.0, 3.0],
  [0.02, 3.8, 3.6],
  [0.25, 3.5, 3.2],
  [0.55, 3.0, 3.0],
  [0.85, 2.4, 2.4],
  [1.03, 2.1, 2.1],
];
const FORE: Profile = [
  [-0.04, 2.2, 2.2],
  [0.2, 2.7, 2.5],
  [0.55, 2.1, 1.9],
  [0.97, 1.6, 1.5],
];
// The thigh is widest halfway down, where the quads sweep out, not at the hip.
const THIGH: Profile = [
  [-0.06, 3.8, 4.4],
  [0.14, 4.6, 4.7],
  [0.38, 5.0, 4.4],
  [0.62, 4.6, 3.9],
  [0.84, 3.8, 3.4],
  [1.02, 3.3, 3.1],
];
const SHIN: Profile = [
  [-0.02, 3.1, 3.0],
  [0.2, 3.5, 3.4],
  [0.45, 3.0, 2.9],
  [0.8, 2.0, 2.0],
  [0.97, 1.8, 1.8],
];

// The deltoid caps the shoulder and narrows to where it grips the arm, on its outer side.
const DELTS: Profile = [
  [-0.16, 2.6, 2.5],
  [0.02, 3.6, 3.3],
  [0.18, 3.3, 2.4],
  [0.32, 2.8, 0.6],
  [0.44, 2.2, -1.0],
  [0.52, 1.6, -1.2],
];
const BICEPS: Profile = [
  [0.3, 1.2, 1.0],
  [0.42, 2.0, 1.8],
  [0.58, 2.2, 2.0],
  [0.74, 1.8, 1.6],
  [0.88, 1.0, 0.9],
];
// From the front, the triceps shows along the outer side of the arm.
const TRICEPS: Profile = [
  [0.22, 2.9, -1.4],
  [0.4, 3.1, -0.9],
  [0.58, 2.9, -0.9],
  [0.74, 2.3, -1.0],
  [0.86, 1.7, -1.1],
];
const FOREARMS: Profile = taper(FORE.map(([u, f, b]) => [u, f * 0.9, b * 0.9]));
const QUADS: Profile = taper(THIGH.slice(1, 5).map(([u, f, b]) => [u, f * 0.85, b * 0.55]));
const ADDUCTORS: Profile = taper(THIGH.slice(0, 4).map(([u, , b]) => [u, -b * 0.2, b * 0.95]));
const CALVES: Profile = [
  [0.04, 2.2, 2.2],
  [0.16, 3.0, 2.9],
  [0.3, 3.1, 3.0],
  [0.44, 2.6, 2.5],
  [0.56, 1.6, 1.5],
];
// Seen from behind: the hamstrings, the full calf and the triceps fill the back of each limb.
const HAMSTRINGS: Profile = taper(THIGH.slice(1, 5).map(([u, f, b]) => [u, f * 0.8, b * 0.8]));
const CALVES_BACK: Profile = taper(SHIN.slice(0, 4).map(([u, f, b]) => [u, f * 0.95, b * 0.95]));
const TRICEPS_BACK: Profile = taper(UPPER.slice(1, 5).map(([u, f, b]) => [u, f * 0.8, b * 0.8]));

// Where one muscle meets the next, as soft folds (groove) and ridges in the light (high).
const g = (...pts: P[]): DefCurve => ({ pts, tone: "groove" });
const h = (...pts: P[]): DefCurve => ({ pts, tone: "high" });
/** On a limb: [u along the bone, offset] with the offset towards its outer side. */
const LIMB_DEFS = {
  thigh: [
    g([0.08, 3.2], [0.45, 0.6], [0.85, -2.2]), // the sartorius, across the thigh
    g([0.6, -0.4], [0.76, -1.8], [0.9, -2.6]), // the teardrop above the knee
    h([0.2, 3.4], [0.5, 3.9], [0.75, 3.0]), // the outer sweep of the quads
  ],
  shin: [
    h([0.1, 0.4], [0.5, 0.2], [0.85, 0.1]), // the shin bone
    g([0.12, -2.6], [0.3, -2.2], [0.5, -1.2]), // the inner calf
  ],
  upper: [
    g([0.16, -2.5], [0.32, -0.6], [0.44, 1.0], [0.52, 1.5]), // the deltoid's lower edge
    g([0.4, 2.0], [0.6, 2.2], [0.8, 1.6]), // between biceps and triceps
  ],
};
/** The same seen from behind. */
const LIMB_BACK_DEFS = {
  thigh: [
    g([0.18, 0.2], [0.5, 0.4], [0.84, 0.0]), // between the hamstrings
    h([0.25, 2.6], [0.5, 2.8], [0.75, 2.0]),
  ],
  shin: [
    g([0.06, 0.1], [0.24, 0.2], [0.4, 0.0]), // between the calf's two heads
    g([0.36, 2.6], [0.5, 0.8], [0.52, -0.6], [0.38, -2.4]), // where the calf ends
  ],
  upper: [g([0.42, 1.8], [0.6, 0.6], [0.6, -0.6], [0.42, -1.8])], // the triceps' horseshoe
};
/** On the torso, [across, along] as its muscles; `both` lines are drawn on both sides. */
type TorsoLine = DefCurve & { both?: boolean };
const TORSO_DEFS: TorsoLine[] = [
  { ...g([0.8, 0.3], [3.4, 0.345], [6.4, 0.22]), both: true }, // under the pectorals
  { ...h([1.5, 0.12], [3.6, 0.14], [5.6, 0.15]), both: true }, // the top of the pectorals
  { ...h([1.0, -0.02], [3.6, 0.0], [6.2, 0.03]), both: true }, // the collarbones
  g([0, 0.06], [0, 0.18], [0, 0.32]), // the breastbone
  g([0, 0.4], [0, 0.65], [0, 0.92]), // the middle of the six-pack
  { ...g([3.0, 0.44], [3.1, 0.68], [3.4, 0.9]), both: true }, // its sides
  g([-2.6, 0.54], [0, 0.545], [2.6, 0.54]), // between its blocks
  g([-2.5, 0.69], [0, 0.695], [2.5, 0.69]),
  { ...g([6.2, 0.86], [4.2, 0.98], [1.6, 1.1]), both: true }, // the V down to the groin
];
const BACK_DEFS: TorsoLine[] = [
  g([0, 0.08], [0, 0.5], [0, 0.92]), // the spine
  { ...g([2.4, 0.06], [2.6, 0.2], [3.4, 0.36]), both: true }, // the shoulder blades' inner edges
  { ...g([6.6, 0.5], [4.6, 0.74], [1.6, 0.9]), both: true }, // the lats' lower edges
  { ...h([1.2, 0.5], [1.4, 0.72], [1.2, 0.92]), both: true }, // the muscles along the spine
  { ...g([0.8, 0.94], [3.4, 0.9], [6.4, 0.96]), both: true }, // the top of the glutes
];

/** A trainer from the front, x outwards and y down from the ankle; its sole and its laces. */
const FRONT_SHOE: P[] = [
  [-1.9, -0.7],
  [1.9, -0.7],
  [2.8, 1.6],
  [2.4, 2.8],
  [-1.7, 2.8],
  [-2.2, 1.4],
];
const FRONT_SOLE: P[] = [
  [-2.15, 1.9],
  [2.75, 1.9],
  [2.45, 2.8],
  [-1.75, 2.8],
];
const FRONT_LACES: P[] = [
  [-0.9, -0.1],
  [0.1, 0.5],
  [1.1, 1.1],
];

/** Head from the front: x across, y up from the skull centre. */
const HEAD: P[] = [
  [0, 6.6],
  [2.6, 6.2],
  [4.2, 4.6],
  [4.7, 1.8],
  [4.5, -1.0],
  [3.8, -3.4],
  [2.4, -5.1],
  [0, -5.8],
  [-2.4, -5.1],
  [-3.8, -3.4],
  [-4.5, -1.0],
  [-4.7, 1.8],
  [-4.2, 4.6],
  [-2.6, 6.2],
];
const HAIR_CAP: P[] = [
  [-4.5, 2.4],
  [-4.2, 4.8],
  [-2.6, 6.5],
  [0, 6.9],
  [2.6, 6.5],
  [4.2, 4.8],
  [4.5, 2.4],
  [3.4, 4.5],
  [1.4, 5.2],
  [-1.4, 5.2],
  [-3.4, 4.5],
];
/** Hair seen from behind: the whole head down to the nape. */
const HAIR_BACK: P[] = [
  [-4.6, 2.0],
  [-4.4, 4.6],
  [-2.6, 6.6],
  [0, 7.0],
  [2.6, 6.6],
  [4.4, 4.6],
  [4.6, 2.0],
  [4.4, -1.5],
  [3.4, -3.5],
  [1.6, -4.3],
  [0, -4.5],
  [-1.6, -4.3],
  [-3.4, -3.5],
  [-4.4, -1.5],
];
const EAR: P[] = [
  [4.4, 1.6],
  [5.3, 1.4],
  [5.5, 0.0],
  [5.0, -1.4],
  [4.3, -1.2],
];

/**
 * A torso muscle as its anatomy draws it, on the right side of the body: outline points
 * [across, along] (along: 0 = shoulders, 1 = hips), drawn on both sides. A `whole` muscle crosses
 * the middle: its points run from the top of the midline round the right side to the bottom, and
 * the left half mirrors them. Fibre lines are drawn on both sides too.
 */
type TorsoShape = { pts: P[]; whole?: boolean; fibres?: P[][] };

/** A block of the six-pack between two tendons, from the midline out to `x1`. */
const absBlock = (u0: number, u1: number, x1: number): TorsoShape => {
  const [x0, rx, ru] = [0.3, 0.55, 0.025];
  return {
    pts: [
      [x0, u0 + ru],
      [x0 + rx, u0],
      [x1 - rx, u0],
      [x1, u0 + ru],
      [x1, u1 - ru],
      [x1 - rx, u1],
      [x0 + rx, u1],
      [x0, u1 - ru],
    ],
  };
};

const TORSO_MUSCLES: Partial<Record<Region, TorsoShape[]>> = {
  // The pectorals fan out from the breastbone to the arm.
  chest: [
    {
      pts: [
        [0.5, 0.03],
        [3.0, 0.01],
        [5.6, 0.04],
        [7.2, 0.1],
        [7.0, 0.18],
        [5.6, 0.28],
        [3.4, 0.335],
        [1.2, 0.315],
        [0.45, 0.22],
      ],
      fibres: [
        [
          [1.2, 0.06],
          [4.0, 0.06],
          [6.6, 0.1],
        ],
        [
          [1.3, 0.27],
          [4.0, 0.29],
          [6.6, 0.16],
        ],
      ],
    },
  ],
  abs: [absBlock(0.395, 0.525, 2.75), absBlock(0.55, 0.675, 2.6), absBlock(0.7, 0.83, 2.4)],
  // The obliques run down and in, from the ribs to the groin.
  obliques: [
    {
      pts: [
        [4.2, 0.43],
        [6.0, 0.4],
        [6.5, 0.55],
        [6.6, 0.75],
        [6.9, 0.9],
        [5.2, 0.97],
        [3.5, 0.93],
        [3.0, 0.72],
        [3.2, 0.52],
      ],
      fibres: [
        [
          [5.9, 0.47],
          [4.8, 0.56],
          [3.6, 0.64],
        ],
        [
          [6.3, 0.66],
          [5.0, 0.76],
          [3.6, 0.86],
        ],
      ],
    },
  ],
  lats: [
    {
      pts: [
        [6.9, 0.14],
        [7.9, 0.2],
        [7.7, 0.34],
        [6.6, 0.5],
        [6.1, 0.56],
        [6.0, 0.42],
        [6.4, 0.26],
      ],
    },
  ],
  // The top of the trapezius, sloping from the neck to the shoulder.
  upperBack: [
    {
      pts: [
        [2.0, -0.15],
        [3.2, -0.12],
        [5.2, -0.05],
        [6.9, 0.02],
        [5.4, 0.035],
        [3.4, 0.0],
        [2.2, -0.05],
      ],
      fibres: [
        [
          [2.5, -0.1],
          [4.2, -0.06],
          [6.0, -0.005],
        ],
      ],
    },
  ],
  glutes: [
    {
      pts: [
        [6.0, 0.86],
        [7.3, 0.88],
        [7.8, 1.0],
        [7.2, 1.1],
        [6.3, 1.04],
        [5.8, 0.95],
      ],
    },
  ],
};
/** The same from behind: the shoulder blades under the trapezius, the wide lats, and the glutes. */
const BACK_TORSO_MUSCLES: Partial<Record<Region, TorsoShape[]>> = {
  upperBack: [
    {
      pts: [
        [3.4, 0.12],
        [5.6, 0.09],
        [7.0, 0.16],
        [6.6, 0.28],
        [5.0, 0.36],
        [3.6, 0.3],
      ],
    },
    {
      whole: true,
      pts: [
        [0, -0.16],
        [2.4, -0.13],
        [4.8, -0.05],
        [7.0, 0.02],
        [5.0, 0.1],
        [3.2, 0.22],
        [1.6, 0.4],
        [0, 0.58],
      ],
      fibres: [
        [
          [0.4, -0.08],
          [3.4, -0.05],
          [6.4, 0.02],
        ],
        [
          [0.5, 0.35],
          [2.6, 0.18],
          [5.0, 0.06],
        ],
      ],
    },
  ],
  // The lats sweep up from the lower back to the armpit.
  lats: [
    {
      pts: [
        [5.4, 0.3],
        [7.6, 0.2],
        [7.8, 0.3],
        [6.8, 0.5],
        [5.6, 0.7],
        [3.2, 0.86],
        [1.0, 0.9],
        [1.2, 0.74],
        [3.0, 0.55],
        [4.4, 0.38],
      ],
      fibres: [
        [
          [1.6, 0.84],
          [4.6, 0.62],
          [7.3, 0.3],
        ],
        [
          [3.6, 0.8],
          [5.8, 0.62],
          [7.2, 0.38],
        ],
      ],
    },
  ],
  glutes: [
    {
      pts: [
        [0.5, 0.93],
        [3.2, 0.88],
        [6.2, 0.95],
        [7.2, 1.08],
        [6.4, 1.22],
        [3.6, 1.27],
        [0.8, 1.22],
        [0.35, 1.08],
      ],
      fibres: [
        [
          [0.9, 0.98],
          [3.6, 1.05],
          [6.3, 1.13],
        ],
        [
          [1.0, 1.14],
          [3.4, 1.19],
          [5.6, 1.22],
        ],
      ],
    },
  ],
};

export function FrontBody({
  a,
  regions,
  t,
  grip,
  armSide,
  legSide,
  floor = 91,
  back = false,
  paint,
  skin = SKIN,
  hair = HAIR,
}: {
  a: Record<J, P>;
  regions: Region[];
  t: number;
  grip: Grip;
  /** Which side of the body (1 = screen right) the arm `el`/`ha` and the leg `kn`/`ft` hang on. */
  armSide: 1 | -1;
  legSide: 1 | -1;
  floor?: number;
  /** Seen from behind: hair over the head, no face, and the back muscles. */
  back?: boolean;
  /** A colour class per muscle, for a body map in several colours. By default `regions` light coral. */
  paint?: (r: Region) => string | undefined;
  skin?: string;
  hair?: string;
}) {
  const uid = useId().replace(/:/g, "");
  const cls = (r: Region) => (paint ? paint(r) : regions.includes(r) ? "fill-coral" : undefined);
  const on = (r: Region) => cls(r) !== undefined;
  const glow = 0.3 + 0.7 * t;

  // Body axes: down the torso, and across it.
  const down = norm([a.hip[0] - a.sh[0], a.hip[1] - a.sh[1]]);
  const across: P = [down[1], -down[0]];
  const torsoLen = Math.hypot(a.hip[0] - a.sh[0], a.hip[1] - a.sh[1]);
  const shA = add(add(a.sh, mul(across, armSide * 7)), mul(down, 1.2));
  const shB = add(add(a.sh, mul(across, -armSide * 7)), mul(down, 1.2));
  const hipA = add(a.hip, mul(across, legSide * 4.6));
  const hipB = add(a.hip, mul(across, -legSide * 4.6));

  const up = norm([a.head[0] - a.sh[0], a.head[1] - a.sh[1]]);
  const sideways: P = [-up[1], up[0]];
  const headPt = ([x, y]: P): P => add(a.head, add(mul(sideways, x), mul(up, y)));
  const neckBase = headPt([0, -4.2]);
  const end = (q: P, r: number) => ({ lit: add(q, mul(LIGHT, r)), dark: add(q, mul(LIGHT, -r)) });

  /** A shoe seen from the front, turned slightly out: its outline, its sole, and its laces. */
  const foot = (ft: P, side: number) => {
    const out: P = [side, 0];
    const pt = ([x, y]: P): P => add(ft, add(mul(out, x), [0, y]));
    return {
      d: smooth(FRONT_SHOE.map(pt)),
      sole: smooth(FRONT_SOLE.map(pt)),
      lines: smoothOpen(FRONT_LACES.map(pt)),
    };
  };
  const shoeA = foot(a.ft, legSide);
  const shoeB = foot(a.ft2, -legSide);

  const handA = hand(a.el, a.ha, armSide, grip, floor);
  const handB = hand(a.el2, a.ha2, -armSide as 1 | -1, grip, floor);
  const core: Piece[] = [
    piece(a.sh, a.hip, 1, TORSO),
    piece(neckBase, a.sh, 1, NECK),
    { d: smooth(EAR.map(headPt)), ...end(headPt([5, 0]), 2) },
    { d: smooth(EAR.map(([x, y]) => headPt([-x, y]))), ...end(headPt([-5, 0]), 2) },
    { d: smooth(HEAD.map(headPt)), ...end(a.head, 6) },
  ];
  const legA: Piece[] = [
    piece(hipA, a.kn, legSide, THIGH),
    piece(a.kn, a.ft, legSide, SHIN),
    { d: shoeA.d, ...end(a.ft, 3) },
  ];
  const legB: Piece[] = [
    piece(hipB, a.kn2, -legSide, THIGH),
    piece(a.kn2, a.ft2, -legSide, SHIN),
    { d: shoeB.d, ...end(a.ft2, 3) },
  ];
  const armA: Piece[] = [
    piece(shA, a.el, armSide, UPPER),
    piece(a.el, a.ha, armSide, FORE),
    { d: handA.d, ...end(a.ha, 3) },
  ];
  const armB: Piece[] = [
    piece(shB, a.el2, -armSide, UPPER),
    piece(a.el2, a.ha2, -armSide, FORE),
    { d: handB.d, ...end(a.ha2, 3) },
  ];

  const limbMuscle = (
    key: string,
    r: Region,
    p: P,
    q: P,
    face: number,
    prof: Profile,
    host: Profile,
  ) =>
    on(r)
      ? renderMuscle(uid, key, muscleShape(p, q, face, prof, host), glow * 0.92, cls(r), r)
      : null;
  const torsoD = part(a.sh, a.hip, 1, TORSO);
  const torsoSet = back ? BACK_TORSO_MUSCLES : TORSO_MUSCLES;
  const onTorso = ([x, u]: P): P => add(add(a.sh, mul(down, u * torsoLen)), mul(across, x));
  const mirror = ([x, u]: P): P => [-x, u];
  const torsoMuscle = (r: Region) => {
    const shapes = torsoSet[r];
    if (!shapes || !on(r)) return null;
    const blocks = shapes.flatMap(({ pts, whole }) =>
      whole
        ? [smooth([...pts, ...pts.slice(1, -1).reverse().map(mirror)].map(onTorso))]
        : [smooth(pts.map(onTorso)), smooth(pts.map(mirror).map(onTorso))],
    );
    const fibers = shapes
      .flatMap(({ fibres = [] }) => fibres.flatMap((f) => [f, f.map(mirror)]))
      .map((f) => smoothOpen(f.map(onTorso)))
      .join(" ");
    const m = { region: blocks.join(" "), host: torsoD, fibers, blocks };
    return renderMuscle(uid, `t${r}`, m, glow * 0.92, cls(r), r);
  };

  const torsoDefs = (back ? BACK_DEFS : TORSO_DEFS).flatMap(({ pts, tone, both }) =>
    (both ? [pts, pts.map(mirror)] : [pts]).map((ps) => ({ d: smoothOpen(ps.map(onTorso)), tone })),
  );
  const limbDefs = back ? LIMB_BACK_DEFS : LIMB_DEFS;
  const legDefs = (hip: P, kn: P, ft: P, side: number) => [
    ...defsAlong(hip, kn, side, limbDefs.thigh, THIGH),
    ...defsAlong(kn, ft, side, limbDefs.shin, SHIN),
  ];
  const armDefs = (sh: P, el: P, side: number) => defsAlong(sh, el, side, limbDefs.upper, UPPER);

  const contacts: P[] = [];
  for (const ft of [a.ft, a.ft2]) if (ft[1] > floor - 5) contacts.push([ft[0], floor + 0.4]);
  for (const ha of [a.ha, a.ha2]) if (ha[1] > floor - 2.5) contacts.push([ha[0], floor + 0.3]);

  return (
    <g>
      {figureFilters(uid)}
      {contacts.map(([x, y], i) => (
        <ellipse
          key={i}
          cx={x}
          cy={y}
          rx="4.2"
          ry="1.1"
          fill="#000"
          opacity="0.45"
          filter={`url(#${uid}soft)`}
        />
      ))}

      {/* One outline around the whole body; the fills on top hide every inner edge. */}
      <g fill={skin} stroke="rgba(0,0,0,0.32)" strokeWidth={0.9} strokeLinejoin="round">
        {[...legA, ...legB, ...core, ...armA, ...armB].map((p, i) => (
          <path key={i} d={p.d} />
        ))}
      </g>

      {renderMass(uid, "legB", legB, { fill: skin, defs: legDefs(hipB, a.kn2, a.ft2, -legSide) })}
      {renderMass(uid, "legA", legA, { fill: skin, defs: legDefs(hipA, a.kn, a.ft, legSide) })}
      {back ? (
        <>
          {limbMuscle("hamB", "hamstrings", hipB, a.kn2, -legSide, HAMSTRINGS, THIGH)}
          {limbMuscle("hamA", "hamstrings", hipA, a.kn, legSide, HAMSTRINGS, THIGH)}
          {limbMuscle("calfB", "calves", a.kn2, a.ft2, -legSide, CALVES_BACK, SHIN)}
          {limbMuscle("calfA", "calves", a.kn, a.ft, legSide, CALVES_BACK, SHIN)}
        </>
      ) : (
        <>
          {limbMuscle("quadsB", "quads", hipB, a.kn2, -legSide, QUADS, THIGH)}
          {limbMuscle("quadsA", "quads", hipA, a.kn, legSide, QUADS, THIGH)}
          {limbMuscle("addB", "adductors", hipB, a.kn2, -legSide, ADDUCTORS, THIGH)}
          {limbMuscle("addA", "adductors", hipA, a.kn, legSide, ADDUCTORS, THIGH)}
          {limbMuscle("calfB", "calves", a.kn2, a.ft2, -legSide, CALVES, SHIN)}
          {limbMuscle("calfA", "calves", a.kn, a.ft, legSide, CALVES, SHIN)}
        </>
      )}

      {renderShoe(shoeB, `${uid}legB`)}
      {renderShoe(shoeA, `${uid}legA`)}

      {renderMass(uid, "core", core, { fill: skin, defs: torsoDefs })}
      <path
        d={smooth((back ? HAIR_BACK : HAIR_CAP).map(headPt))}
        fill={hair}
        clipPath={`url(#${uid}core)`}
      />
      {/* Face, barely there, as on a clay bust: eye sockets, nose and mouth. */}
      <g clipPath={`url(#${uid}core)`} display={back ? "none" : undefined}>
        {[1.7, -1.7].map((x) => (
          <ellipse
            key={x}
            cx={headPt([x, 0.6])[0]}
            cy={headPt([x, 0.6])[1]}
            rx="1.1"
            ry="0.7"
            fill="#000"
            opacity="0.18"
            filter={`url(#${uid}soft)`}
          />
        ))}
        <path
          d={`M${f2(headPt([0.1, 0.4]))} L${f2(headPt([0.35, -1.7]))}`}
          stroke="rgba(0,0,0,0.16)"
          strokeWidth="0.35"
          strokeLinecap="round"
        />
        <path
          d={`M${f2(headPt([-1.1, -3.2]))} Q${f2(headPt([0, -3.45]))} ${f2(headPt([1.1, -3.2]))}`}
          fill="none"
          stroke="rgba(0,0,0,0.16)"
          strokeWidth="0.35"
          strokeLinecap="round"
        />
      </g>
      {(Object.keys(torsoSet) as Region[]).map(torsoMuscle)}

      {renderMass(uid, "armB", armB, {
        shadowOn: "core",
        fill: skin,
        defs: armDefs(shB, a.el2, -armSide),
      })}
      {renderMass(uid, "armA", armA, {
        shadowOn: "core",
        fill: skin,
        defs: armDefs(shA, a.el, armSide),
      })}
      {limbMuscle("deltsB", "delts", shB, a.el2, -armSide, DELTS, UPPER)}
      {limbMuscle("deltsA", "delts", shA, a.el, armSide, DELTS, UPPER)}
      {!back && limbMuscle("bicB", "biceps", shB, a.el2, -armSide, BICEPS, UPPER)}
      {!back && limbMuscle("bicA", "biceps", shA, a.el, armSide, BICEPS, UPPER)}
      {limbMuscle("triB", "triceps", shB, a.el2, -armSide, back ? TRICEPS_BACK : TRICEPS, UPPER)}
      {limbMuscle("triA", "triceps", shA, a.el, armSide, back ? TRICEPS_BACK : TRICEPS, UPPER)}
      {limbMuscle("foreB", "forearms", a.el2, a.ha2, -armSide, FOREARMS, FORE)}
      {limbMuscle("foreA", "forearms", a.el, a.ha, armSide, FOREARMS, FORE)}
      {renderHandDetails(handB, false, skin)}
      {renderHandDetails(handA, false, skin)}
    </g>
  );
}
