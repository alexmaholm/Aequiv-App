import { useId } from "react";
import type { Region } from "@/lib/muscleRegions";
import {
  add,
  f2,
  figureFilters,
  hand,
  HAIR,
  LIGHT,
  mul,
  norm,
  part,
  piece,
  renderHandDetails,
  renderMass,
  renderMuscle,
  SKIN,
  SKIN_FAR,
  smooth,
  taper,
  type Grip,
  type J,
  type P,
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
const BICEPS: Profile = taper(UPPER.slice(3, 8).map(([u, f]) => [u, f * 0.94, -0.4]));
const DELTS: Profile = taper(UPPER.slice(0, 4).map(([u, f, b]) => [u, f * 0.95, b * 0.95]));
const FOREARMS: Profile = taper(FORE.map(([u, f, b]) => [u, f * 0.92, b * 0.92]));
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

export function HumanBody({
  a,
  face,
  regions,
  t,
  grip,
  floor = 91,
}: {
  a: Record<J, P>;
  face: 1 | -1;
  regions: Region[];
  t: number;
  grip: Grip;
  floor?: number;
}) {
  const uid = useId().replace(/:/g, "");
  const on = (r: Region) => regions.includes(r);
  const glow = 0.3 + 0.7 * t;
  const headPt = headFrame(a.head, a.sh, face);
  const neckBase = headPt([-0.9, -3.9]);
  const headD = smooth(HEAD.map(headPt));

  const nearHand = hand(a.el, a.ha, face, grip, floor);
  const farHand = hand(a.el2, a.ha2, face, grip, floor);
  const end = (q: P, r: number) => ({ lit: add(q, mul(LIGHT, r)), dark: add(q, mul(LIGHT, -r)) });
  // Three masses, front to back: the near arm, the near leg, and the core (torso, neck, head).
  const core: Piece[] = [
    piece(a.sh, a.hip, face, TORSO),
    piece(neckBase, a.sh, face, NECK),
    { d: headD, ...end(a.head, 6) },
  ];
  const leg: Piece[] = [
    piece(a.hip, a.kn, face, THIGH),
    piece(a.kn, a.ft, face, SHIN),
    { d: foot(a.kn, a.ft, face, floor), ...end(a.ft, 3) },
  ];
  const arm: Piece[] = [
    piece(a.sh, a.el, face, UPPER),
    piece(a.el, a.ha, face, FORE),
    { d: nearHand.d, ...end(a.ha, 3) },
  ];
  const farLeg: Piece[] = [
    piece(a.hip, a.kn2, face, THIGH),
    piece(a.kn2, a.ft2, face, SHIN),
    { d: foot(a.kn2, a.ft2, face, floor), ...end(a.ft2, 3) },
  ];
  const farArm: Piece[] = [
    piece(a.sh, a.el2, face, UPPER),
    piece(a.el2, a.ha2, face, FORE),
    { d: farHand.d, ...end(a.ha2, 3) },
  ];

  /** A muscle region on a part, lit when the exercise works it. */
  const muscle = (key: string, r: Region, p: P, q: P, prof: Profile, host: Profile, far = false) =>
    on(r)
      ? renderMuscle(
          uid,
          key,
          part(p, q, face, prof, 0.4),
          part(p, q, face, host),
          far ? glow * 0.55 : glow * 0.92,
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

      {renderMass(uid, "core", core)}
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
      {muscle("chest", "chest", a.sh, a.hip, CHEST, TORSO)}
      {muscle("abs", "abs", a.sh, a.hip, ABS, TORSO)}
      {muscle("obliques", "obliques", a.sh, a.hip, OBLIQUES, TORSO)}
      {muscle("upperBack", "upperBack", a.sh, a.hip, UPPER_BACK, TORSO)}
      {muscle("lats", "lats", a.sh, a.hip, LATS, TORSO)}
      {muscle("glutes", "glutes", a.sh, a.hip, GLUTES, TORSO)}

      {renderMass(uid, "leg", leg, { shadowOn: "core" })}
      {muscle("quads", "quads", a.hip, a.kn, QUADS, THIGH)}
      {muscle("hams", "hamstrings", a.hip, a.kn, HAMSTRINGS, THIGH)}
      {muscle("calf", "calves", a.kn, a.ft, CALF, SHIN)}

      {renderMass(uid, "arm", arm, { shadowOn: "core" })}
      {muscle("triceps", "triceps", a.sh, a.el, TRICEPS, UPPER)}
      {muscle("biceps", "biceps", a.sh, a.el, BICEPS, UPPER)}
      {muscle("delts", "delts", a.sh, a.el, DELTS, UPPER)}
      {muscle("forearms", "forearms", a.el, a.ha, FOREARMS, FORE)}
      {renderHandDetails(nearHand)}
    </g>
  );
}
