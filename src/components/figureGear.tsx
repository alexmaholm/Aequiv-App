import type { ReactNode } from "react";
import { add, mul, norm, type P } from "@/components/figureKit";

/**
 * The gear of the exercise demo in the human figure's style: graphite iron, bright steel and padded
 * cushions in the theme's own greys, lit from the upper left like the body. No filters, so it stays
 * cheap to animate. Each piece is drawn round its own origin and the demo places it.
 */

/** The theme's foreground mixed into the card: the gear's greys follow the theme. */
const mix = (p: number) => `color-mix(in oklab, var(--foreground) ${p}%, var(--card))`;
/** A colour in light, or in shadow: towards white or black, so it reads the same in both themes. */
const lit = (c: string, p: number) => `color-mix(in oklab, ${c}, #fff ${p}%)`;
const dim = (c: string, p: number) => `color-mix(in oklab, ${c}, #000 ${p}%)`;

export const IRON = mix(20);
export const IRON_EDGE = mix(48);
const STEEL = mix(58);
const PAD = mix(30);

/**
 * Into the picture: a point nearer the viewer is drawn this way, down and to the right, per unit of
 * depth. A bar across the body (a barbell, a lat bar) runs along it, its near end in front of the hand.
 */
export const DEPTH: P = norm([2.2, 1.4]);

const f = (p: P) => `${p[0].toFixed(2)} ${p[1].toFixed(2)}`;
const line = (p: P, q: P) => `M${f(p)} L${f(q)}`;

/** The gradients the gear is shaded with; `id` keeps one demo's apart from another's. */
export function GearDefs({ id }: { id: string }) {
  return (
    <>
      {/* Iron: light on the upper left, in shadow on the lower right. */}
      <linearGradient id={`${id}iron`} x1="0" y1="0" x2="0.7" y2="1">
        <stop offset="0" stopColor={lit(IRON, 26)} />
        <stop offset="0.45" stopColor={IRON} />
        <stop offset="1" stopColor={dim(IRON, 38)} />
      </linearGradient>
      {/* Steel round a bar lying down: a bright line of light along its upper side. */}
      <linearGradient id={`${id}steel`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={dim(STEEL, 25)} />
        <stop offset="0.3" stopColor={lit(STEEL, 50)} />
        <stop offset="0.6" stopColor={STEEL} />
        <stop offset="1" stopColor={dim(STEEL, 45)} />
      </linearGradient>
      {/* Steel round a post standing up: the light on its left side. */}
      <linearGradient id={`${id}post`} x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stopColor={dim(STEEL, 20)} />
        <stop offset="0.3" stopColor={lit(STEEL, 45)} />
        <stop offset="1" stopColor={dim(STEEL, 50)} />
      </linearGradient>
      {/* A padded cushion: lit along its top, its side in shadow. */}
      <linearGradient id={`${id}pad`} x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stopColor={lit(PAD, 18)} />
        <stop offset="0.3" stopColor={PAD} />
        <stop offset="1" stopColor={dim(PAD, 45)} />
      </linearGradient>
    </>
  );
}

/** Where a plate's edge meets the lines along DEPTH that bound its rim, for an outline rx by ry. */
const rimAt = (rx: number, ry: number): P => {
  const th = Math.atan2(-ry * DEPTH[0], rx * DEPTH[1]);
  return [rx * Math.cos(th), ry * Math.sin(th)];
};

/**
 * A weight plate seen from the side and a little from in front: its rim running back from the face
 * along the bar, the face with its raised lip, and the light along its upper edge.
 */
function plate(id: string, face: P, back: P, ry: number): ReactNode {
  const rx = ry * 0.34;
  const t = rimAt(rx, ry);
  const rim = [add(back, t), add(face, t), add(face, mul(t, -1)), add(back, mul(t, -1))];
  const on = (k: number, deg: number): P => {
    const a = (deg * Math.PI) / 180;
    return add(face, [rx * k * Math.cos(a), ry * k * Math.sin(a)]);
  };
  const edge = dim(IRON_EDGE, 30);
  return (
    <>
      <ellipse cx={back[0]} cy={back[1]} rx={rx} ry={ry} fill={edge} />
      <path d={`M${rim.map(f).join(" L")} Z`} fill={edge} />
      <ellipse
        cx={face[0]}
        cy={face[1]}
        rx={rx}
        ry={ry}
        fill={`url(#${id}iron)`}
        stroke={IRON_EDGE}
        strokeWidth={0.45}
      />
      <ellipse
        cx={face[0]}
        cy={face[1]}
        rx={rx * 0.72}
        ry={ry * 0.72}
        fill="none"
        stroke="#000"
        strokeOpacity={0.3}
        strokeWidth={0.45}
      />
      <path
        d={`M${f(on(0.86, 196))} A${(rx * 0.86).toFixed(2)} ${(ry * 0.86).toFixed(2)} 0 0 1 ${f(on(0.86, 252))}`}
        fill="none"
        stroke="#fff"
        strokeOpacity={0.38}
        strokeWidth={0.55}
        strokeLinecap="round"
      />
    </>
  );
}

/** A length of bar: steel, with the light along its top. */
const bar = (p: P, q: P, width = 1.15) => (
  <>
    <path d={line(p, q)} stroke={STEEL} strokeWidth={width} strokeLinecap="round" />
    <path
      d={line(add(p, [0, -0.28]), add(q, [0, -0.28]))}
      stroke="#fff"
      strokeOpacity={0.35}
      strokeWidth={0.32}
      strokeLinecap="round"
    />
  </>
);

/** Along DEPTH from the hand: the near plate's inner face, the far plate's, a plate's thickness. */
const NEAR = 3.4;
const FAR = 5.8;
const THICK = 1.3;
const PLATE = 7.6;
const along = (k: number) => mul(DEPTH, k);

/**
 * A barbell held at the origin, in three layers drawn at three depths: "far" (the far plate and
 * the bar up to the hand) behind the body, "bar" (from the hand to the near plate) in front of it,
 * and "near" (the near plate and the end of the bar) in front of the hand that grips it.
 */
export function Barbell({ id, layer }: { id: string; layer: "far" | "bar" | "near" }) {
  if (layer === "far") {
    const back = along(-(FAR + THICK));
    return (
      <g data-gear="barbell-far">
        <path
          d={line(back, along(-(FAR + THICK + 1.7)))}
          stroke={dim(STEEL, 30)}
          strokeWidth={1.6}
          strokeLinecap="round"
        />
        {plate(id, along(-FAR), back, PLATE)}
        {bar(along(-FAR), [0, 0])}
      </g>
    );
  }
  if (layer === "bar") {
    const collar = along(NEAR - 0.45);
    return (
      <g data-bar="">
        {bar([0, 0], along(NEAR))}
        <ellipse
          cx={collar[0]}
          cy={collar[1]}
          rx={0.5}
          ry={1.4}
          fill={dim(STEEL, 25)}
          stroke={STEEL}
          strokeWidth={0.25}
        />
      </g>
    );
  }
  const face = along(NEAR + THICK);
  const end = along(NEAR + THICK + 1.8);
  return (
    <g data-gear="barbell">
      {plate(id, face, along(NEAR), PLATE)}
      <ellipse cx={face[0]} cy={face[1]} rx={0.75} ry={2.0} fill={dim(STEEL, 40)} />
      <path d={line(face, end)} stroke={STEEL} strokeWidth={1.6} />
      <ellipse cx={end[0]} cy={end[1]} rx={0.42} ry={0.82} fill={lit(STEEL, 30)} />
    </g>
  );
}

/** A lat bar's bent end, from where it bends: mostly down, as depth is drawn short. */
const BEND: P = norm([0.3, 0.95]);

/**
 * A lat-pulldown bar held at the origin, running into the picture like a barbell, its ends bent down
 * with rubber grips: "far" (the far end and the bar up to the hand) behind the body, "near" (the
 * bar past the hand and its near end) in front of it. The cable is hooked on at LAT_MIDDLE.
 */
export function LatBar({ layer }: { layer: "far" | "near" }) {
  const end = (from: P) => {
    const tip = add(from, mul(BEND, 2.4));
    return (
      <>
        <path d={line(from, tip)} stroke={STEEL} strokeWidth={1.0} strokeLinecap="round" />
        <path
          d={line(add(from, mul(BEND, 0.5)), tip)}
          stroke={dim(PAD, 30)}
          strokeWidth={1.7}
          strokeLinecap="round"
        />
      </>
    );
  };
  if (layer === "far")
    return (
      <g data-gear="latbar-far">
        {end(along(-7))}
        {bar(along(-7), [0, 0], 1.0)}
      </g>
    );
  return (
    <g data-gear="latbar">
      {bar([0, 0], along(3), 1.0)}
      {end(along(3))}
    </g>
  );
}
/** Where the cable is hooked on to the lat bar: halfway along it. */
export const LAT_MIDDLE: P = along(-2);

/**
 * A cable's handle held at the origin, in steel: a rope with a knot at each end, or a single
 * handle. Same shapes as the classic figure's.
 */
export function CableHandle({ kind }: { kind: "rope" | "handle" }) {
  if (kind === "rope")
    return (
      <g data-gear="rope">
        <path
          d="M0 -2 L-2.5 3 M0 -2 L2.5 3"
          stroke={dim(PAD, 25)}
          strokeWidth={1.4}
          strokeLinecap="round"
          fill="none"
        />
        <circle cx={-2.5} cy={3} r={0.95} fill={dim(PAD, 40)} />
        <circle cx={2.5} cy={3} r={0.95} fill={dim(PAD, 40)} />
      </g>
    );
  return (
    <g data-gear="handle">
      <path
        d="M-2.5 -2.5 L2.5 -2.5 L1.5 2 L-1.5 2 Z"
        fill="none"
        stroke={STEEL}
        strokeWidth={1.0}
        strokeLinejoin="round"
      />
      <path d="M-1.4 2 L1.4 2" stroke={dim(PAD, 30)} strokeWidth={1.6} strokeLinecap="round" />
    </g>
  );
}

/** A single weight plate held at the origin, its face towards the viewer. */
export function Plate({ id }: { id: string }) {
  const face = along(0.6);
  return (
    <g data-gear="plate">
      {plate(id, face, along(-0.6), 6.8)}
      <ellipse cx={face[0]} cy={face[1]} rx={0.7} ry={1.8} className="fill-card" />
    </g>
  );
}

/**
 * A dumbbell held at the origin: a knurled steel handle and two hexagonal iron heads, turned by
 * `angle` degrees (the handle lies across the hand that grips it).
 */
export function Dumbbell({ id, angle = 0 }: { id: string; angle?: number }) {
  return (
    <g data-gear="dumbbell" transform={angle ? `rotate(${angle.toFixed(1)})` : undefined}>
      <rect x={-6.6} y={-1} width={13.2} height={2} rx={1} fill={`url(#${id}steel)`} />
      {[-1, 1].map((s) => {
        const x0 = s > 0 ? 3.2 : -7.6;
        return (
          <g key={s}>
            <rect
              x={s > 0 ? 2.5 : -3.3}
              y={-2.1}
              width={0.8}
              height={4.2}
              rx={0.3}
              fill={dim(STEEL, 30)}
            />
            <rect
              data-head=""
              x={x0}
              y={-4.6}
              width={4.4}
              height={9.2}
              rx={1.3}
              fill={`url(#${id}iron)`}
              stroke={IRON_EDGE}
              strokeWidth={0.45}
            />
            {/* The edges between the head's flat sides, and the light along the top one. */}
            <path
              d={`M${x0 + 0.5} -1.6 H${x0 + 3.9} M${x0 + 0.5} 1.6 H${x0 + 3.9}`}
              stroke="#000"
              strokeOpacity={0.24}
              strokeWidth={0.4}
            />
            <path
              d={`M${x0 + 0.9} -3.4 H${x0 + 3.5}`}
              stroke="#fff"
              strokeOpacity={0.32}
              strokeWidth={0.5}
              strokeLinecap="round"
            />
          </g>
        );
      })}
    </g>
  );
}

/**
 * A kettlebell held at the origin by its handle: the bell at (bellX, bellY), the handle from
 * `handleLow` up to `handleTop`. The bell is the first circle and the handle the first path.
 */
export function Kettlebell({
  id,
  bellX,
  bellY,
  handleTop,
  handleLow,
}: {
  id: string;
  bellX: number;
  bellY: number;
  handleTop: number;
  handleLow: number;
}) {
  const low = handleLow.toFixed(2);
  const top = handleTop.toFixed(2);
  const on = (deg: number, r: number): P => {
    const a = (deg * Math.PI) / 180;
    return [bellX + r * Math.cos(a), bellY + r * Math.sin(a)];
  };
  return (
    <g data-gear="kettlebell">
      <circle
        cx={bellX}
        cy={bellY}
        r="4.5"
        fill={`url(#${id}iron)`}
        stroke={IRON_EDGE}
        strokeWidth="0.6"
      />
      <path
        d={`M-2.5 ${low} V${top} H2.5 V${low}`}
        fill="none"
        strokeWidth="1.4"
        stroke={IRON_EDGE}
        strokeLinejoin="round"
      />
      <path
        d={`M-2.75 ${low} V${(handleTop - 0.25).toFixed(2)} H2.25`}
        fill="none"
        strokeWidth="0.4"
        stroke="#fff"
        strokeOpacity="0.25"
        strokeLinejoin="round"
      />
      {/* The flat foot it stands on, and the light on the bell's shoulder. */}
      <path
        d={line(on(140, 4.5), on(40, 4.5))}
        stroke="#000"
        strokeOpacity="0.3"
        strokeWidth="0.6"
      />
      <path
        d={`M${f(on(198, 3.4))} A3.4 3.4 0 0 1 ${f(on(250, 3.4))}`}
        fill="none"
        stroke="#fff"
        strokeOpacity="0.38"
        strokeWidth="0.8"
        strokeLinecap="round"
      />
    </g>
  );
}

/**
 * A flat bench: a padded cushion on a steel frame, on steel legs with feet on the floor (y 93).
 * Each leg runs from `y` down `h` to the floor.
 */
export function Bench({
  id,
  pad,
  legs,
}: {
  id: string;
  pad: { x: number; y: number; w: number };
  legs: { x: number; y: number; h: number }[];
}) {
  return (
    <g data-gear="bench">
      {legs.map((l, i) => (
        <g key={i}>
          <rect
            data-leg=""
            x={l.x + 0.3}
            y={l.y}
            width={2.4}
            height={l.h}
            fill={`url(#${id}post)`}
          />
          <rect x={l.x - 1.6} y={91.7} width={6.2} height={1.3} rx={0.6} fill={dim(STEEL, 40)} />
        </g>
      ))}
      <rect
        x={pad.x + 1}
        y={pad.y + 3.4}
        width={pad.w - 2}
        height={1.6}
        rx={0.6}
        fill={dim(STEEL, 35)}
      />
      <rect
        x={pad.x}
        y={pad.y}
        width={pad.w}
        height={4}
        rx={2}
        fill={`url(#${id}pad)`}
        stroke={dim(PAD, 35)}
        strokeWidth={0.3}
      />
      <path
        d={`M${pad.x + 2} ${pad.y + 0.9} H${pad.x + pad.w - 2}`}
        stroke="#fff"
        strokeOpacity={0.2}
        strokeWidth={0.5}
        strokeLinecap="round"
      />
    </g>
  );
}

/** An angled cushion (an incline back, a decline seat) from `from` to `to`, lit on its upper side. */
export function BenchPad({ from, to }: { from: P; to: P }) {
  const d = norm([to[0] - from[0], to[1] - from[1]]);
  const n: P = d[0] < 0 ? [-d[1], d[0]] : [d[1], -d[0]];
  const up: P = n[1] < 0 ? n : mul(n, -1);
  const shift = (p: P, k: number) => add(p, mul(up, k));
  return (
    <g data-gear="benchpad">
      <path d={line(from, to)} stroke={dim(PAD, 40)} strokeWidth={5} strokeLinecap="round" />
      <path
        d={line(shift(from, 0.5), shift(to, 0.5))}
        stroke={PAD}
        strokeWidth={3.6}
        strokeLinecap="round"
      />
      <path
        d={line(shift(from, 1.5), shift(to, 1.5))}
        stroke="#fff"
        strokeOpacity={0.2}
        strokeWidth={0.5}
        strokeLinecap="round"
      />
    </g>
  );
}

/** A pulley wheel: a steel rim, its groove and its hub. */
export function Pulley({ at, r }: { at: P; r: number }) {
  return (
    <g data-pulley="">
      <circle cx={at[0]} cy={at[1]} r={r} fill={dim(STEEL, 45)} stroke={STEEL} strokeWidth={0.55} />
      <circle
        cx={at[0]}
        cy={at[1]}
        r={r * 0.62}
        fill="none"
        stroke="#000"
        strokeOpacity={0.3}
        strokeWidth={0.3}
      />
      <circle cx={at[0]} cy={at[1]} r={r * 0.28} fill={lit(STEEL, 25)} />
    </g>
  );
}

/**
 * A cable tower standing at x: two steel uprights, a top beam with its pulley, guide rods and a stack
 * of six plates, of which the top three are lifted by `lift` (and stay coral).
 */
export function CableTower({ id, x, lift }: { id: string; x: number; lift: number }) {
  return (
    <g data-gear="tower">
      <rect x={x + 0.8} y={4} width={6.4} height={88} rx={0.8} fill={mix(7)} />
      <path
        d={`M${x + 2.4} 6 V91.6 M${x + 5.6} 6 V91.6`}
        stroke={STEEL}
        strokeOpacity={0.55}
        strokeWidth={0.35}
      />
      <line x1={x + 4} y1={5} x2={x + 4} y2={81 - lift} stroke={dim(STEEL, 15)} strokeWidth={0.5} />
      {[0, 1, 2, 3, 4, 5].map((i) => {
        const moving = i >= 3;
        return (
          <rect
            data-plate=""
            key={i}
            x={x + 1.2}
            y={89 - i * 3.2 - (moving ? lift : 0)}
            width={5.6}
            height={2.6}
            rx={0.5}
            className={moving ? "fill-coral/80" : undefined}
            fill={moving ? undefined : `url(#${id}iron)`}
            stroke={moving ? undefined : IRON_EDGE}
            strokeWidth={moving ? undefined : 0.3}
          />
        );
      })}
      <circle cx={x + 6.3} cy={89 - 3 * 3.2 + 1.3 - lift} r={0.5} fill={lit(STEEL, 20)} />
      <rect x={x - 0.4} y={3} width={1.4} height={90} rx={0.6} fill={`url(#${id}post)`} />
      <rect x={x + 7} y={3} width={1.4} height={90} rx={0.6} fill={`url(#${id}post)`} />
      <rect x={x - 0.8} y={2.2} width={9.6} height={2} rx={0.8} fill={`url(#${id}steel)`} />
      <rect x={x - 1.2} y={91.7} width={10.4} height={1.3} rx={0.6} fill={dim(STEEL, 40)} />
      <Pulley at={[x + 4, 5]} r={1.9} />
    </g>
  );
}
