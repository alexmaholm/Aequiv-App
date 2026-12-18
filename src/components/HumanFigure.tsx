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
  piece,
  renderHandDetails,
  renderMass,
  renderMuscle,
  renderShoe,
  shoe,
  SKIN,
  SKIN_FAR,
  smooth,
  taper,
  turnBetween,
  type DefCurve,
  type Grip,
  type J,
  type P,
  type PartOpts,
  type Piece,
  type Profile,
} from "@/components/figureKit";

/**
 * The exercise figure seen from the side, styled after a matte clay sculpture. Each body part is a
 * smooth outline with a front and a back contour along its bone; one light from the top left shades
 * the body as three masses (core, near leg, near arm), so it reads as one form.
 */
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
// Muscles, as regions inside their part: [u, front offset, back offset] (negative = past the axis).
const QUADS: Profile = taper(THIGH.slice(1, 6).map(([u, f]) => [u, f * 0.96, -0.8]));
const HAMSTRINGS: Profile = taper(THIGH.slice(1, 6).map(([u, , b]) => [u, -0.6, b * 0.95]));
const GLUTES: Profile = taper(TORSO.slice(9, 13).map(([u, , b]) => [u, -1.6, b * 0.95]));
const CHEST: Profile = taper(TORSO.slice(2, 7).map(([u, f]) => [u, f * 0.97, -2.6]));
const ABS: Profile = taper(TORSO.slice(6, 10).map(([u, f]) => [u, f * 0.95, -2.4]));
const OBLIQUES: Profile = taper(TORSO.slice(6, 10).map(([u, f, b]) => [u, f * 0.45, b * 0.2]));
const UPPER_BACK: Profile = taper(TORSO.slice(1, 5).map(([u, , b]) => [u, -2.2, b * 0.95]));
const LATS: Profile = taper(TORSO.slice(4, 8).map(([u, , b]) => [u, -1.2, b * 0.95]));
const TRICEPS: Profile = taper(UPPER.slice(3, 8).map(([u, , b]) => [u, -0.4, b * 0.94]));
// The biceps: a belly on the front of the arm, from below the shoulder to the elbow.
const BICEPS: Profile = [
  [0.28, 2.6, -0.9],
  [0.44, 3.2, 0.5],
  [0.6, 3.2, 0.9],
  [0.76, 2.7, 0.5],
  [0.9, 2.0, -0.3],
];
// The deltoid caps the shoulder and narrows to where it grips the arm, halfway down its side.
const DELTS: Profile = [
  [-0.18, 2.5, 2.9],
  [-0.02, 4.0, 4.0],
  [0.16, 3.7, 3.5],
  [0.3, 2.5, 2.3],
  [0.42, 1.2, 1.1],
  [0.5, 0.45, 0.4],
];
const FOREARMS: Profile = taper(FORE.map(([u, f, b]) => [u, f * 0.92, b * 0.92]));
const CALF: Profile = taper(SHIN.slice(1, 5).map(([u, , b]) => [u, -0.6, b * 0.95]));

// Where one muscle meets the next, as soft folds (groove) and ridges in the light (high):
// [u along the bone, offset] with the offset towards the part's front (chest, biceps, quads, shin).
const g = (...pts: P[]): DefCurve => ({ pts, tone: "groove" });
const h = (...pts: P[]): DefCurve => ({ pts, tone: "high" });
const TORSO_DEFS: DefCurve[] = [
  g([0.37, 5.6], [0.34, 4.3], [0.29, 3.0]), // under the pectoral
  h([0.1, 5.2], [0.18, 5.9], [0.26, 5.9]), // the top of the pectoral
  g([0.42, 3.8], [0.5, 2.6], [0.56, 1.2]), // the edge of the ribs
  g([0.8, 4.4], [0.88, 2.2], [0.93, -0.4]), // the hip bone, under the obliques
  g([0.96, -1.0], [1.06, -1.8], [1.16, -2.0]), // the hollow beside the glutes
  h([0.5, -4.2], [0.66, -3.6], [0.8, -4.0]), // the muscles along the spine
];
const UPPER_DEFS: DefCurve[] = [
  g([0.22, 3.5], [0.36, 1.9], [0.5, 0.0], [0.36, -1.8], [0.22, -3.1]), // the deltoid's lower edge
  h([-0.06, 0.4], [0.08, 1.2], [0.22, 0.8]), // the round of the shoulder
  g([0.56, -0.4], [0.72, -0.2], [0.88, 0.0]), // between biceps and triceps
];
const FORE_DEFS: DefCurve[] = [g([0.08, 1.3], [0.32, 0.5], [0.58, 0.0])];
const THIGH_DEFS: DefCurve[] = [
  g([0.2, -0.7], [0.5, -1.0], [0.82, -0.6]), // between quads and hamstrings
  h([0.24, 4.6], [0.46, 5.0], [0.66, 4.2]), // the sweep of the quads
  g([0.74, 3.2], [0.84, 1.6], [0.9, -0.2]), // the quads' lower edge, above the knee
];
const SHIN_DEFS: DefCurve[] = [
  g([0.4, -3.8], [0.52, -2.4], [0.6, -1.2]), // where the calf ends
  h([0.14, 2.1], [0.45, 1.9], [0.78, 1.3]), // the shin bone
];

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

export function HumanBody({
  a,
  face,
  regions,
  t,
  grip,
  floor = 91,
  pointedFeet = false,
}: {
  a: Record<J, P>;
  face: 1 | -1;
  regions: Region[];
  t: number;
  grip: Grip;
  floor?: number;
  /** Lying on the stomach: the feet stretch out in line with the shins. */
  pointedFeet?: boolean | undefined;
}) {
  const uid = useId().replace(/:/g, "");
  const on = (r: Region) => regions.includes(r);
  const glow = 0.3 + 0.7 * t;
  const headPt = headFrame(a.head, a.sh, face);
  const neckBase = headPt([-0.9, -3.9]);
  const headD = smooth(HEAD.map(headPt));

  // The hip. Bent, the buttocks (the torso's end past the hip joint) turn with the near thigh
  // and wrap round the joint, and the near thigh's top ends at the joint, so its rounded edge
  // reads as the fold under the buttocks. Straight, both are drawn as they are standing.
  const hipBend = turnBetween(
    norm([a.hip[0] - a.sh[0], a.hip[1] - a.sh[1]]),
    norm([a.kn[0] - a.hip[0], a.kn[1] - a.hip[1]]),
  );
  const flex = Math.min(1, Math.abs(hipBend) / (Math.PI / 2));
  const torsoOpts: PartOpts = { bend: hipBend };
  const nearThigh: Profile = THIGH.map(([u, f, b], i) => [i === 0 ? u * (1 - flex) : u, f, b]);
  const thighOpts: PartOpts = { startRound: 0.7 * (1 - 0.5 * flex) };

  const nearShoe = shoe(a.kn, a.ft, face, floor, pointedFeet);
  const farShoe = shoe(a.kn2, a.ft2, face, floor, pointedFeet);
  const nearHand = hand(a.el, a.ha, face, grip, floor);
  const farHand = hand(a.el2, a.ha2, face, grip, floor);
  const end = (q: P, r: number) => ({ lit: add(q, mul(LIGHT, r)), dark: add(q, mul(LIGHT, -r)) });
  // Three masses, front to back: the near arm, the near leg, and the core (torso, neck, head).
  const core: Piece[] = [
    piece(a.sh, a.hip, face, TORSO, torsoOpts),
    piece(neckBase, a.sh, face, NECK),
    { d: headD, ...end(a.head, 6) },
  ];
  const leg: Piece[] = [
    piece(a.hip, a.kn, face, nearThigh, thighOpts),
    piece(a.kn, a.ft, face, SHIN),
    { d: nearShoe.d, ...end(a.ft, 3) },
  ];
  const arm: Piece[] = [
    piece(a.sh, a.el, face, UPPER),
    piece(a.el, a.ha, face, FORE),
    { d: nearHand.d, ...end(a.ha, 3) },
  ];
  const farLeg: Piece[] = [
    piece(a.hip, a.kn2, face, THIGH),
    piece(a.kn2, a.ft2, face, SHIN),
    { d: farShoe.d, ...end(a.ft2, 3) },
  ];
  const farArm: Piece[] = [
    piece(a.sh, a.el2, face, UPPER),
    piece(a.el2, a.ha2, face, FORE),
    { d: farHand.d, ...end(a.ha2, 3) },
  ];

  /** A muscle region on a part, lit when the exercise works it; `opts` shape the part as drawn. */
  const muscle = (
    key: string,
    r: Region,
    p: P,
    q: P,
    prof: Profile,
    host: Profile,
    far = false,
    opts: PartOpts = {},
  ) =>
    on(r)
      ? renderMuscle(
          uid,
          key,
          muscleShape(p, q, face, prof, host, opts),
          far ? glow * 0.55 : glow * 0.92,
          "fill-coral",
          r,
        )
      : null;

  // Contact shadows where hands and feet meet the floor.
  const contacts: P[] = [];
  for (const ft of [a.ft, a.ft2])
    if (ft[1] > floor - 5) contacts.push([ft[0] + face * 2.6, floor + 0.4]);
  for (const ha of [a.ha, a.ha2])
    if (ha[1] > floor - 2.5) contacts.push([ha[0] + face * 2.6, floor + 0.3]);

  return (
    <g>
      {figureFilters(uid)}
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
      {renderMass(uid, "farLeg", farLeg, { fill: SKIN_FAR })}
      {muscle("farQuads", "quads", a.hip, a.kn2, QUADS, THIGH, true)}
      {muscle("farHams", "hamstrings", a.hip, a.kn2, HAMSTRINGS, THIGH, true)}
      {muscle("farCalf", "calves", a.kn2, a.ft2, CALF, SHIN, true)}
      {renderShoe(farShoe, `${uid}farLeg`)}
      {renderMass(uid, "farArm", farArm, { fill: SKIN_FAR })}
      {renderHandDetails(farHand, true)}
      {muscle("farTriceps", "triceps", a.sh, a.el2, TRICEPS, UPPER, true)}
      {muscle("farBiceps", "biceps", a.sh, a.el2, BICEPS, UPPER, true)}
      {muscle("farDelts", "delts", a.sh, a.el2, DELTS, UPPER, true)}
      {muscle("farFore", "forearms", a.el2, a.ha2, FOREARMS, FORE, true)}

      {/* One outline around the whole near body; the fills on top hide every inner edge. */}
      <g fill={SKIN} stroke="rgba(0,0,0,0.32)" strokeWidth={0.9} strokeLinejoin="round">
        {[...core, ...leg, ...arm].map((p, i) => (
          <path key={i} d={p.d} />
        ))}
      </g>

      {renderMass(uid, "core", core, {
        defs: defsAlong(a.sh, a.hip, face, TORSO_DEFS, TORSO, torsoOpts),
      })}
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
      {muscle("chest", "chest", a.sh, a.hip, CHEST, TORSO, false, torsoOpts)}
      {muscle("abs", "abs", a.sh, a.hip, ABS, TORSO, false, torsoOpts)}
      {muscle("obliques", "obliques", a.sh, a.hip, OBLIQUES, TORSO, false, torsoOpts)}
      {muscle("upperBack", "upperBack", a.sh, a.hip, UPPER_BACK, TORSO, false, torsoOpts)}
      {muscle("lats", "lats", a.sh, a.hip, LATS, TORSO, false, torsoOpts)}
      {muscle("glutes", "glutes", a.sh, a.hip, GLUTES, TORSO, false, torsoOpts)}

      {renderMass(uid, "leg", leg, {
        shadowOn: "core",
        defs: [
          ...defsAlong(a.hip, a.kn, face, THIGH_DEFS, THIGH),
          ...defsAlong(a.kn, a.ft, face, SHIN_DEFS, SHIN),
        ],
      })}
      {muscle("quads", "quads", a.hip, a.kn, QUADS, nearThigh, false, thighOpts)}
      {muscle("hams", "hamstrings", a.hip, a.kn, HAMSTRINGS, nearThigh, false, thighOpts)}
      {muscle("calf", "calves", a.kn, a.ft, CALF, SHIN)}
      {renderShoe(nearShoe, `${uid}leg`)}

      {renderMass(uid, "arm", arm, {
        shadowOn: "core",
        defs: [
          ...defsAlong(a.sh, a.el, face, UPPER_DEFS, UPPER),
          ...defsAlong(a.el, a.ha, face, FORE_DEFS, FORE),
        ],
      })}
      {muscle("triceps", "triceps", a.sh, a.el, TRICEPS, UPPER)}
      {muscle("biceps", "biceps", a.sh, a.el, BICEPS, UPPER)}
      {muscle("delts", "delts", a.sh, a.el, DELTS, UPPER)}
      {muscle("forearms", "forearms", a.el, a.ha, FOREARMS, FORE)}
      {renderHandDetails(nearHand)}
    </g>
  );
}
