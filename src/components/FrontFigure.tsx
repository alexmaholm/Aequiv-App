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
  smooth,
  taper,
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
const TORSO: Profile = [
  [-0.16, 2.6, 2.6],
  [-0.06, 6.2, 6.2],
  [0.03, 8.4, 8.4],
  [0.16, 8.3, 8.3],
  [0.32, 7.9, 7.9],
  [0.5, 6.7, 6.7],
  [0.7, 6.4, 6.4],
  [0.88, 7.2, 7.2],
  [1.02, 7.6, 7.6],
  [1.14, 6.6, 6.6],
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
const THIGH: Profile = [
  [-0.06, 5.2, 4.4],
  [0.18, 5.8, 4.8],
  [0.48, 5.2, 4.3],
  [0.8, 4.0, 3.5],
  [1.02, 3.4, 3.2],
];
const SHIN: Profile = [
  [-0.02, 3.1, 3.0],
  [0.2, 3.5, 3.4],
  [0.45, 3.0, 2.9],
  [0.8, 2.0, 2.0],
  [0.97, 1.8, 1.8],
];

const DELTS: Profile = taper(UPPER.slice(0, 3).map(([u, f, b]) => [u, f * 0.95, b * 0.95]));
const BICEPS: Profile = taper(UPPER.slice(2, 5).map(([u, f, b]) => [u, f * 0.7, b * 0.7]));
const TRICEPS: Profile = taper(UPPER.slice(2, 5).map(([u, f]) => [u, f * 0.95, -f * 0.35]));
const FOREARMS: Profile = taper(FORE.map(([u, f, b]) => [u, f * 0.9, b * 0.9]));
const QUADS: Profile = taper(THIGH.slice(1, 5).map(([u, f, b]) => [u, f * 0.85, b * 0.55]));
const ADDUCTORS: Profile = taper(THIGH.slice(0, 4).map(([u, , b]) => [u, -b * 0.2, b * 0.95]));
const CALVES: Profile = taper(SHIN.slice(0, 3).map(([u, f, b]) => [u, f * 0.85, b * 0.85]));
// Seen from behind: the hamstrings, the full calf and the triceps fill the back of each limb.
const HAMSTRINGS: Profile = taper(THIGH.slice(1, 5).map(([u, f, b]) => [u, f * 0.8, b * 0.8]));
const CALVES_BACK: Profile = taper(SHIN.slice(0, 4).map(([u, f, b]) => [u, f * 0.95, b * 0.95]));
const TRICEPS_BACK: Profile = taper(UPPER.slice(1, 5).map(([u, f, b]) => [u, f * 0.8, b * 0.8]));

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

/** Torso muscles as soft ovals: [across, along (0 = shoulders, 1 = hips), rx, ry], mirrored. */
const TORSO_MUSCLES: Partial<Record<Region, [number, number, number, number][]>> = {
  chest: [[3.6, 0.17, 3.5, 2.6]],
  abs: [[0, 0.58, 2.7, 5.2]],
  obliques: [[5.4, 0.62, 1.5, 3.6]],
  lats: [[7.2, 0.33, 1.3, 3.4]],
  upperBack: [[3.6, -0.06, 2.8, 1.3]],
  glutes: [[7.0, 0.98, 1.8, 2.4]],
};
/** The same from behind: trapezius and shoulder blades, the wide lats, and the glutes. */
const BACK_TORSO_MUSCLES: Partial<Record<Region, [number, number, number, number][]>> = {
  upperBack: [
    [0, 0.15, 4.4, 3.9],
    [3.6, -0.02, 2.6, 1.3],
  ],
  lats: [[4.9, 0.45, 2.5, 5.2]],
  glutes: [[3.2, 1.08, 3.3, 3.0]],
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

  /** A foot seen from the front, turned slightly out. */
  const foot = (ft: P, side: number): string => {
    const out: P = [side, 0];
    const pt = ([x, y]: P): P => add(ft, add(mul(out, x), [0, y]));
    return smooth(
      (
        [
          [-1.6, -0.4],
          [1.8, -0.4],
          [2.6, 2.0],
          [1.6, 2.8],
          [-1.4, 2.8],
          [-1.9, 1.2],
        ] as P[]
      ).map(pt),
    );
  };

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
    { d: foot(a.ft, legSide), ...end(a.ft, 3) },
  ];
  const legB: Piece[] = [
    piece(hipB, a.kn2, -legSide, THIGH),
    piece(a.kn2, a.ft2, -legSide, SHIN),
    { d: foot(a.ft2, -legSide), ...end(a.ft2, 3) },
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
      ? renderMuscle(
          uid,
          key,
          part(p, q, face, prof, 0.4),
          part(p, q, face, host),
          glow * 0.92,
          cls(r),
        )
      : null;
  const torsoD = part(a.sh, a.hip, 1, TORSO);
  const angle = (Math.atan2(down[1], down[0]) * 180) / Math.PI - 90;
  const torsoSet = back ? BACK_TORSO_MUSCLES : TORSO_MUSCLES;
  const torsoMuscles = (Object.keys(torsoSet) as Region[]).filter(on).flatMap((r) =>
    (torsoSet[r] ?? []).flatMap(([x, u, rx, ry]) =>
      (x === 0 ? [0] : [x, -x]).map((xx) => {
        const c = add(add(a.sh, mul(down, u * torsoLen)), mul(across, xx));
        return { key: `${r}${xx}`, r, c, rx, ry };
      }),
    ),
  );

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

      {renderMass(uid, "legB", legB, { fill: skin })}
      {renderMass(uid, "legA", legA, { fill: skin })}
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

      {renderMass(uid, "core", core, { fill: skin })}
      <path
        d={smooth((back ? HAIR_BACK : HAIR_CAP).map(headPt))}
        fill={hair}
        clipPath={`url(#${uid}core)`}
      />
      {/* From behind: the groove of the spine, faint. */}
      {back && (
        <path
          d={`M${f2(add(a.sh, mul(down, torsoLen * 0.08)))} L${f2(add(a.sh, mul(down, torsoLen * 0.92)))}`}
          stroke="rgba(0,0,0,0.22)"
          strokeWidth="0.7"
          strokeLinecap="round"
          filter={`url(#${uid}soft)`}
          clipPath={`url(#${uid}core)`}
        />
      )}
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
      <defs>
        <clipPath id={`${uid}torso`}>
          <path d={torsoD} />
        </clipPath>
      </defs>
      <g clipPath={`url(#${uid}torso)`}>
        {torsoMuscles.map(({ key, r, c, rx, ry }) => (
          <ellipse
            key={key}
            cx={c[0]}
            cy={c[1]}
            rx={rx}
            ry={ry}
            transform={`rotate(${angle} ${c[0]} ${c[1]})`}
            className={cls(r)}
            opacity={glow * 0.92}
            filter={`url(#${uid}soft)`}
          />
        ))}
      </g>

      {renderMass(uid, "armB", armB, { shadowOn: "core", fill: skin })}
      {renderMass(uid, "armA", armA, { shadowOn: "core", fill: skin })}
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
