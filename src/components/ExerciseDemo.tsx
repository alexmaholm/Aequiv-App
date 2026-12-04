import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Pause, Play } from "lucide-react";
import type { ExercisePreset } from "@/lib/exercises";
import { poseAt } from "@/lib/poseMotion";
import { HumanBody } from "@/components/HumanFigure";
import { FrontBody } from "@/components/FrontFigure";
import { add, GripHand, type Grip } from "@/components/figureKit";
import {
  Barbell,
  Bench,
  BenchPad,
  CableHandle,
  CableTower,
  Dumbbell,
  GearDefs,
  IRON,
  IRON_EDGE,
  Kettlebell,
  LAT_MIDDLE,
  LatBar,
  Plate,
  Pulley,
} from "@/components/figureGear";
import { faceOf, farJoint, viewOf, type Chest } from "@/lib/figurePose";
import { regionsFor } from "@/lib/muscleRegions";

type P = [number, number];
type J = "head" | "sh" | "hip" | "kn" | "ft" | "el" | "ha" | "kn2" | "ft2" | "el2" | "ha2";
type Pose = Record<J, P>;
type Base = Partial<Pose> & Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft" | "el" | "ha">;
export type Pattern =
  | "squat"
  | "lunge"
  | "hinge"
  | "bench"
  | "fly"
  | "pushup"
  | "ohp"
  | "lateral"
  | "front"
  | "shrug"
  | "vpull"
  | "row"
  | "curl"
  | "triceps"
  | "kickback"
  | "dips"
  | "core"
  | "plank"
  | "rollout"
  | "legraise"
  | "hang"
  | "climber"
  | "bridge"
  | "hipthrust"
  | "glute"
  | "calf"
  | "legext"
  | "legcurl"
  | "sled"
  | "cardio"
  | "crossover"
  | "seatedrow"
  | "facepull"
  | "legpress"
  | "pecdeck"
  | "machinepress"
  | "cablepress"
  | "pallof"
  | "chop"
  | "straightarm"
  | "ergrow"
  | "superman"
  | "hyperext"
  | "revpecdeck"
  | "revfly"
  | "reardelt"
  | "wallsit"
  | "sidelunge"
  | "benchdip"
  | "skullcrusher"
  | "overheadtri"
  | "pullover"
  | "twist"
  | "birddog"
  | "deadbug"
  | "sidebend"
  | "kneelcrunch"
  | "machinecrunch"
  | "march"
  | "latstep"
  | "quadkick"
  | "revhyper"
  | "sidelie"
  | "abduct"
  | "cableabd"
  | "burpee"
  | "jack"
  | "bike"
  | "jump"
  | "ropes"
  | "punch"
  | "invrow"
  | "uprightrow"
  | "nordic"
  | "seatedlegcurl"
  | "standlegcurl"
  | "ballcurl"
  | "seatedcalf"
  | "handstand"
  | "pike"
  | "floorpress"
  | "floorfly"
  | "sealrow"
  | "spidercurl"
  | "renegade"
  | "svend"
  | "pistol"
  | "conccurl"
  | "hollow"
  | "lsit"
  | "extrot"
  | "crab"
  | "getup";
type Gear =
  | "barbell"
  | "dumbbell"
  | "wheel"
  | "kettlebell"
  | "cable"
  | "band"
  /** A medicine ball held in both hands (wall balls, slam ball). */
  | "medball"
  /** A weight plate held in both hands. */
  | "plate"
  | "none";
type Seg = "torso" | "thigh" | "shin" | "upper" | "fore";

/** The far arm and leg drawn 3 units behind the near ones, bending the same way (see farJoint). */
const full = (p: Base): Pose => ({
  kn2: farJoint(p.hip, p.kn, p.ft),
  ft2: [p.ft[0] - 3, p.ft[1]],
  el2: farJoint(p.sh, p.el, p.ha),
  ha2: [p.ha[0] - 3, p.ha[1]],
  ...p,
});
const stand = { head: [50, 15], sh: [50, 27], hip: [50, 55], kn: [51, 73], ft: [50, 91] } as const;
const S = (o: Partial<Pose>) => full({ ...stand, el: [52, 41], ha: [53, 55], ...o } as Base);
/** Framifrån: armar och ben speglade. */
const F = (o: Partial<Pose>) =>
  S({
    kn: [55, 73],
    ft: [57, 91],
    kn2: [45, 73],
    ft2: [43, 91],
    el: [57, 41],
    ha: [58, 55],
    el2: [43, 41],
    ha2: [42, 55],
    ...o,
  });

interface Scene {
  a: Pose;
  b: Pose;
  /** Optional pose halfway, for a natural arc (a squat sends the hips back before the knees). */
  mid?: Pose;
  /** Which way the chest faces while the torso is horizontal. Required when a side-view scene has
   * a horizontal torso in any pose; it turns the whole figure (see faceOf). */
  chest?: Chest;
  /** Lying on the stomach: the feet stretch out in line with the shins instead of standing square. */
  pointedFeet?: boolean;
  /** A jump rope from hand to hand, over the head at the start and under the feet in the jump. */
  jumpRope?: boolean;
  /** A walking pole in each hand, its tip on the floor behind the hand. */
  poles?: boolean;
  /** Direction for a joint that turns more than 90° between a and b (see interpolatePose). */
  turn?: Partial<Record<J, 1 | -1>>;
  /** Joints that move towards or away from the viewer, so they foreshorten halfway. */
  depth?: J[];
  /** Force the view when the pose alone does not tell (a side plank is seen from the front). */
  view?: "side" | "front";
  /** The band runs between the two hands (pull-apart), not from the foot to the hand. */
  bandBetween?: boolean;
  /** The band's strands, each from a fixed anchor or a joint to the joint it pulls. Without it the
   * band runs from under the front foot to the hand (or between the hands, bandBetween). */
  band?: { from: P | J; to: J }[];
  /** Captain's chair: a tall frame with a back pad and a pad under each forearm. */
  armrests?: boolean;
  /** Low handles on the floor under the hands (L-sit). */
  parallettes?: boolean;
  gear: Gear;
  gearAt?: J;
  labels: [string, string];
  work: Seg[];
  bench?: "high" | "low" | "seat";
  /** A box or step standing on the floor: its left edge, its top and its width. */
  box?: [number, number, number];
  bar?: boolean;
  mat?: boolean;
  dipbars?: boolean;
  sled?: boolean;
  /** Var kabeln går ut ur trissan (annars på tornet till höger). */
  cableAt?: P;
  /** Where this figure stands or lies, when the scene draws its own surface; otherwise y 91. */
  floorAt?: number;
  /** The stand is beside the person on the far side: drawn behind the figure at `cableAt`. */
  cableBehind?: boolean;
  dualCable?: boolean;
  /** Korsade vajrar: höger trissa till vänster hand och tvärtom (omvända flyes, Y-lyft i kabel). */
  cross?: boolean;
  legpress?: boolean;
  backrest?: boolean;
  /** A squat sled (hack squat): the back pad rides on a rail behind the back, at the back's own
   * angle, with a pad over the shoulders. The torso keeps that angle through the rep. */
  hackSled?: boolean;
  /** A pendulum squat's pivot: the back and shoulder pads hang on a lever that swings round it, so
   * the shoulders move on an arc and the back turns more upright as the hips go down. */
  pendulum?: P;
  /** The multihip machine: a column in front that the hands hold, an arm back to a pivot level with
   * the hip, and a lever along the working thigh with a roller pad on the back above the knee. */
  hipLever?: boolean;
  ergo?: boolean;
  hyper?: boolean;
  wall?: number;
  bike?: boolean;
  rope?: boolean;
  rings?: boolean;
  ball?: boolean;
}

const benchLie: Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft"> = {
  head: [22, 56],
  sh: [31, 59],
  hip: [58, 60],
  kn: [73, 66],
  ft: [80, 91],
};
const bentOver: Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft"> = {
  head: [72, 36],
  sh: [64, 41],
  hip: [41, 53],
  kn: [49, 73],
  ft: [47, 91],
};
const plankBody: Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft"> = {
  head: [80, 70],
  sh: [71, 75],
  hip: [46, 78],
  kn: [31, 83.5],
  ft: [16, 88],
};

/** A plank on the forearms, and one on straight arms (the top of a push-up). */
const forearmPlank = full({ ...plankBody, el: [71, 90], ha: [81, 90] });
const highPlank = full({
  head: [79, 60],
  sh: [70, 65],
  hip: [45, 72],
  kn: [31, 80],
  ft: [16, 88],
  el: [70, 78],
  ha: [70, 91],
});

const seatSide: Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft"> = {
  head: [42, 24],
  sh: [42, 36],
  hip: [40, 60],
  kn: [58, 60],
  ft: [60, 86],
};
const SCENES: Record<Pattern, Scene> = {
  squat: {
    gear: "barbell",
    work: ["thigh"],
    labels: ["Stå upp", "Sitt ner djupt"],
    a: S({ el: [42, 32], ha: [49, 25], el2: [40, 32], ha2: [47, 25] }),
    mid: full({
      head: [55.1, 22.3],
      sh: [53.1, 33.9],
      hip: [40.3, 57.4],
      kn: [55.4, 71.5],
      ft: [50, 91],
      el: [44.6, 38.9],
      ha: [51.6, 31.9],
      el2: [43.1, 38.9],
      ha2: [50.1, 31.9],
    }),
    b: full({
      head: [58, 39],
      sh: [55, 50],
      hip: [35, 66],
      kn: [58, 70],
      ft: [50, 91],
      el: [46, 55],
      ha: [53, 48],
      el2: [44, 55],
      ha2: [51, 48],
    }),
  },
  lunge: {
    gear: "dumbbell",
    work: ["thigh"],
    labels: ["Stå upp", "Kliv fram och sänk"],
    a: S({}),
    b: full({
      head: [50, 30],
      sh: [50, 42],
      hip: [48, 68],
      kn: [64, 72],
      ft: [66, 91],
      kn2: [38, 86],
      ft2: [26, 91],
      el: [50, 56],
      ha: [51, 70],
    }),
  },
  hinge: {
    chest: "down",
    gear: "barbell",
    work: ["torso", "thigh"],
    labels: ["Stången nere, rak rygg", "Res dig, höften fram"],
    a: full({
      head: [72, 40],
      sh: [65, 45],
      hip: [42, 56],
      kn: [54, 72],
      ft: [50, 91],
      el: [63, 62],
      ha: [61, 80],
    }),
    b: S({ el: [51, 42], ha: [53, 58] }),
  },
  bench: {
    chest: "up",
    gear: "barbell",
    bench: "high",
    work: ["torso", "upper"],
    labels: ["Sänk till bröstet", "Pressa upp"],
    a: full({ ...benchLie, el: [40, 66], ha: [36, 50] }),
    b: full({ ...benchLie, el: [36, 46], ha: [34, 30] }),
  },
  fly: {
    // The arms open out to the sides, towards and away from the viewer.
    depth: ["el", "ha", "el2", "ha2"],
    chest: "up",
    gear: "dumbbell",
    bench: "high",
    work: ["torso", "upper"],
    labels: ["Armarna ihop ovanför bröstet", "Öppna i en vid båge"],
    a: full({ ...benchLie, el: [35, 45], ha: [33, 31] }),
    // Halfway the arms lean out at about 45°; at the stretch they point at the viewer with the
    // dumbbells just below bench height, not hanging under the bench.
    mid: full({ ...benchLie, el: [35, 49], ha: [32, 39] }),
    b: full({ ...benchLie, el: [34, 64], ha: [30, 67], el2: [33, 63], ha2: [28, 66] }),
  },
  pushup: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["torso", "upper"],
    labels: ["Armarna raka", "Bröstet mot golvet"],
    a: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [31, 80],
      ft: [16, 88],
      el: [70, 78],
      ha: [70, 91],
    }),
    b: full({
      head: [80, 78],
      sh: [70, 81],
      hip: [45, 84],
      kn: [31, 86],
      ft: [16, 88],
      el: [58, 80],
      ha: [70, 91],
    }),
  },
  ohp: {
    gear: "dumbbell",
    work: ["upper"],
    labels: ["Vid axlarna", "Pressa rakt upp"],
    a: S({ el: [60, 34], ha: [57, 22] }),
    b: S({ el: [54, 13], ha: [52, 1] }),
  },
  lateral: {
    gear: "dumbbell",
    work: ["upper"],
    labels: ["Armarna längs sidan", "Lyft ut till axelhöjd"],
    a: F({}),
    b: F({ el: [63, 30], ha: [75, 29], el2: [37, 30], ha2: [25, 29] }),
  },
  front: {
    gear: "dumbbell",
    work: ["upper"],
    labels: ["Armarna nere", "Lyft rakt fram"],
    a: S({ el: [51, 42], ha: [52, 56] }),
    b: S({ el: [62, 28], ha: [74, 28] }),
  },
  shrug: {
    gear: "barbell",
    work: ["upper", "torso"],
    labels: ["Axlarna nere", "Dra upp mot öronen"],
    a: S({ el: [51, 42], ha: [52, 57] }),
    b: S({ head: [50, 13], sh: [50, 23], el: [51, 38], ha: [52, 53] }),
  },
  vpull: {
    gear: "none",
    bar: true,
    cableAt: [52, 3],
    work: ["torso", "upper"],
    labels: ["Häng med raka armar", "Dra bröstet mot stången"],
    a: full({
      head: [50, 30],
      sh: [50, 40],
      hip: [50, 66],
      kn: [54.5, 78.5],
      ft: [43, 87.5],
      el: [52, 22],
      ha: [50, 7],
    }),
    b: full({
      head: [50, 14],
      sh: [50, 25],
      hip: [50, 51],
      kn: [55, 64],
      ft: [50, 78],
      el: [38, 22],
      ha: [50, 7],
    }),
  },
  row: {
    chest: "down",
    gear: "barbell",
    work: ["torso", "upper"],
    labels: ["Armarna raka", "Dra mot magen"],
    a: full({ ...bentOver, el: [64, 56], ha: [63, 70] }),
    b: full({ ...bentOver, el: [49, 44], ha: [57, 55] }),
  },
  curl: {
    gear: "dumbbell",
    cableAt: [70, 90],
    work: ["upper", "fore"],
    labels: ["Armen rak", "Böj upp, armbågen still"],
    a: S({ el: [52, 42], ha: [55, 58] }),
    b: S({ el: [52, 42], ha: [60, 29] }),
  },
  triceps: {
    gear: "dumbbell",
    cableAt: [62, 3],
    work: ["upper"],
    labels: ["Armbågen böjd", "Sträck ut armen"],
    a: S({ el: [52, 42], ha: [61, 33] }),
    b: S({ el: [52, 42], ha: [55, 60] }),
  },
  kickback: {
    chest: "down",
    gear: "dumbbell",
    work: ["upper"],
    labels: ["Överarmen still, armbågen böjd", "Sträck armen bakåt"],
    a: full({ ...bentOver, el: [52, 48], ha: [55, 62] }),
    b: full({ ...bentOver, el: [52, 48], ha: [39, 50] }),
  },
  dips: {
    gear: "none",
    dipbars: true,
    work: ["upper", "torso"],
    labels: ["Armarna raka", "Sänk kroppen kontrollerat"],
    a: full({
      head: [50, 18],
      sh: [50, 30],
      hip: [50, 56],
      kn: [54, 72],
      ft: [42, 80],
      el: [50, 43],
      ha: [50, 56],
    }),
    b: full({
      head: [52, 30],
      sh: [52, 42],
      hip: [50, 67],
      kn: [54, 82],
      ft: [42, 89],
      el: [38, 49],
      ha: [50, 56],
    }),
  },
  core: {
    chest: "up",
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Ligg ner", "Rulla upp överkroppen"],
    a: full({
      head: [17, 83],
      sh: [27, 85],
      hip: [55, 87],
      kn: [70, 70],
      ft: [84, 90],
      el: [30, 76],
      ha: [22, 74],
    }),
    b: full({
      head: [31, 63],
      sh: [37, 72],
      hip: [55, 87],
      kn: [70, 70],
      ft: [84, 90],
      el: [45, 67],
      ha: [53, 63],
    }),
  },
  plank: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Rak linje från häl till huvud", "Spänn magen och håll"],
    a: full({ ...plankBody, el: [71, 90], ha: [81, 90] }),
    b: full({ ...plankBody, hip: [46, 77], el: [71, 90], ha: [81, 90] }),
  },
  rollout: {
    chest: "down",
    gear: "wheel",
    mat: true,
    work: ["torso"],
    labels: ["På knä, hjulet under axlarna", "Rulla fram och dra tillbaka"],
    a: full({
      head: [64, 50],
      sh: [58, 57],
      hip: [42, 72],
      kn: [40, 89],
      ft: [24, 90],
      el: [62, 72],
      ha: [64, 86],
    }),
    b: full({
      head: [80, 72],
      sh: [72, 77],
      hip: [52, 83],
      kn: [40, 89],
      ft: [24, 90],
      el: [80, 82],
      ha: [88, 86],
    }),
  },
  legraise: {
    chest: "up",
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Ligg med raka ben", "Lyft benen mot taket"],
    a: full({
      head: [16, 84],
      sh: [26, 86],
      hip: [52, 88],
      kn: [68, 88],
      ft: [84, 89],
      el: [36, 90],
      ha: [46, 90],
    }),
    b: full({
      head: [16, 84],
      sh: [26, 86],
      hip: [52, 88],
      kn: [58, 72],
      ft: [62, 55],
      el: [36, 90],
      ha: [46, 90],
    }),
  },
  hang: {
    gear: "none",
    bar: true,
    work: ["torso"],
    labels: ["Häng still", "Lyft knäna mot bröstet"],
    // Knees a little bent with the feet back, so the hanging feet clear the floor.
    a: full({
      head: [50, 20],
      sh: [50, 31],
      hip: [50, 57],
      kn: [55.7, 73],
      ft: [47.7, 88],
      el: [51, 19],
      ha: [50, 7],
    }),
    b: full({
      head: [50, 20],
      sh: [50, 31],
      hip: [50, 57],
      kn: [66, 47],
      ft: [64, 66],
      el: [51, 19],
      ha: [50, 7],
    }),
  },
  climber: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["torso", "thigh"],
    labels: ["Höger knä fram", "Vänster knä fram"],
    a: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [58, 80],
      ft: [46, 88],
      kn2: [31, 78],
      ft2: [16, 88],
      el: [70, 78],
      ha: [70, 91],
    }),
    b: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [31, 80],
      ft: [16, 88],
      kn2: [58, 80],
      ft2: [46, 88],
      el: [70, 78],
      ha: [70, 91],
    }),
  },
  bridge: {
    chest: "up",
    gear: "none",
    mat: true,
    work: ["thigh", "torso"],
    labels: ["Höften nere", "Pressa upp höften"],
    a: full({
      head: [14, 86],
      sh: [24, 88],
      hip: [46, 88],
      kn: [62, 72],
      ft: [70, 91],
      el: [34, 90],
      ha: [42, 90],
    }),
    b: full({
      head: [14, 86],
      sh: [24, 87],
      hip: [46, 73],
      kn: [63, 70],
      ft: [70, 91],
      el: [34, 90],
      ha: [42, 90],
    }),
  },
  hipthrust: {
    chest: "up",
    gear: "barbell",
    gearAt: "hip",
    bench: "low",
    work: ["thigh", "torso"],
    labels: ["Skulderbladen mot bänken", "Pressa upp höften"],
    a: full({
      head: [16, 64],
      sh: [26, 68],
      hip: [44, 84],
      kn: [62, 72],
      ft: [68, 91],
      el: [36, 78],
      ha: [44, 82],
    }),
    b: full({
      head: [16, 64],
      sh: [26, 68],
      hip: [46, 66],
      kn: [64, 67],
      ft: [68, 91],
      el: [38, 64],
      ha: [46, 64],
    }),
  },
  glute: {
    gear: "none",
    work: ["thigh"],
    labels: ["Stå stabilt", "Spark benet bakåt"],
    a: S({ el: [60, 40], ha: [68, 48] }),
    // Only the near leg kicks; the far leg stands where it stood.
    b: S({
      el: [60, 40],
      ha: [68, 48],
      kn: [40, 70],
      ft: [28, 82],
      kn2: [49.5, 73],
      ft2: [47, 91],
    }),
  },
  calf: {
    gear: "dumbbell",
    work: ["shin"],
    labels: ["Hälarna ner", "Upp på tå"],
    a: S({}),
    b: S({
      head: [50, 11],
      sh: [50, 23],
      hip: [50, 51],
      kn: [51, 69],
      ft: [50, 88],
      el: [52, 37],
      ha: [53, 51],
    }),
  },
  legext: {
    gear: "none",
    bench: "seat",
    work: ["thigh"],
    labels: ["Knäna böjda", "Sträck ut benen"],
    a: full({
      head: [36, 22],
      sh: [37, 34],
      hip: [40, 60],
      kn: [60, 60],
      ft: [62, 84],
      el: [39, 48],
      ha: [44, 60],
    }),
    b: full({
      head: [36, 22],
      sh: [37, 34],
      hip: [40, 60],
      kn: [60, 60],
      ft: [83, 56],
      el: [39, 48],
      ha: [44, 60],
    }),
  },
  legcurl: {
    chest: "down",
    gear: "none",
    bench: "high",
    work: ["thigh"],
    labels: ["Benen raka", "Böj hälarna mot rumpan"],
    a: full({
      head: [18, 54],
      sh: [27, 58],
      hip: [54, 59],
      kn: [73, 59],
      ft: [91, 59],
      el: [22, 66],
      ha: [18, 62],
    }),
    b: full({
      head: [18, 54],
      sh: [27, 58],
      hip: [54, 59],
      kn: [73, 59],
      ft: [68, 40],
      el: [22, 66],
      ha: [18, 62],
    }),
  },
  sled: {
    chest: "down",
    gear: "none",
    sled: true,
    work: ["thigh"],
    labels: ["Höger ben driver", "Vänster ben driver"],
    a: full({
      head: [70, 38],
      sh: [63, 43],
      hip: [43, 57],
      kn: [57, 68],
      ft: [52, 91],
      kn2: [38, 74],
      ft2: [26, 91],
      el: [72, 46],
      ha: [81, 47],
    }),
    b: full({
      head: [70, 38],
      sh: [63, 43],
      hip: [43, 57],
      kn: [38, 74],
      ft: [26, 91],
      kn2: [57, 68],
      ft2: [52, 91],
      el: [72, 46],
      ha: [81, 47],
    }),
  },
  straightarm: {
    gear: "cable",
    cableAt: [86, 6],
    work: ["upper", "torso"],
    labels: ["Raka armar framåt-uppåt", "Pressa ner stången mot låren"],
    a: S({ head: [46, 16], sh: [47, 28], el: [60, 20], ha: [72, 14] }),
    b: S({ head: [46, 16], sh: [47, 28], el: [52, 42], ha: [56, 56] }),
  },
  crossover: {
    gear: "cable",
    dualCable: true,
    work: ["torso", "upper"],
    labels: ["Armarna ute, lätt böj", "För ihop händerna framför"],
    a: F({ el: [68, 33], ha: [82, 26], el2: [32, 33], ha2: [18, 26] }),
    b: F({ el: [60, 43], ha: [53, 54], el2: [40, 43], ha2: [47, 54] }),
  },
  seatedrow: {
    gear: "cable",
    cableAt: [90, 72],
    bench: "low",
    work: ["torso", "upper"],
    labels: ["Armarna raka, bröstet upp", "Dra handtaget mot magen"],
    a: full({
      head: [42, 30],
      sh: [40, 42],
      hip: [36, 68],
      kn: [56, 58],
      ft: [74, 72],
      el: [58, 52],
      ha: [74, 58],
    }),
    b: full({
      head: [38, 29],
      sh: [37, 41],
      hip: [36, 68],
      kn: [56, 58],
      ft: [74, 72],
      el: [26, 52],
      ha: [46, 58],
    }),
  },
  facepull: {
    gear: "cable",
    cableAt: [90, 18],
    work: ["upper"],
    labels: ["Armarna raka mot trissan", "Dra repet mot pannan, armbågar högt"],
    a: S({ el: [66, 24], ha: [80, 20] }),
    b: S({ el: [42, 20], ha: [56, 15] }),
  },
  legpress: {
    gear: "none",
    gearAt: "ft",
    legpress: true,
    work: ["thigh"],
    labels: ["Knäna böjda mot bröstet", "Pressa plattan, mjuka knän"],
    a: full({
      head: [17, 47],
      sh: [24, 56],
      hip: [38, 72],
      kn: [46, 48],
      ft: [64, 54],
      el: [30, 66],
      ha: [38, 76],
    }),
    b: full({
      head: [17, 47],
      sh: [24, 56],
      hip: [38, 72],
      kn: [56, 57],
      ft: [72, 46],
      el: [30, 66],
      ha: [38, 76],
    }),
  },
  pecdeck: {
    gear: "none",
    backrest: true,
    bench: "seat",
    work: ["torso", "upper"],
    labels: ["Armarna ute, armbågar i axelhöjd", "För ihop dynorna framför bröstet"],
    a: F({
      hip: [50, 60],
      kn: [58, 64],
      ft: [58, 88],
      kn2: [42, 64],
      ft2: [42, 88],
      el: [70, 30],
      ha: [72, 17],
      el2: [30, 30],
      ha2: [28, 17],
    }),
    b: F({
      hip: [50, 60],
      kn: [58, 64],
      ft: [58, 88],
      kn2: [42, 64],
      ft2: [42, 88],
      el: [56, 31],
      ha: [53, 17],
      el2: [44, 31],
      ha2: [47, 17],
    }),
  },
  machinepress: {
    gear: "none",
    backrest: true,
    bench: "seat",
    work: ["torso", "upper"],
    labels: ["Handtagen vid bröstet", "Pressa rakt fram"],
    a: full({ ...seatSide, el: [32, 44], ha: [46, 40] }),
    b: full({ ...seatSide, el: [58, 39], ha: [72, 39] }),
  },
  cablepress: {
    gear: "cable",
    cableAt: [8, 38],
    // The staggered stance would otherwise read as a front view; from the side the press shows.
    view: "side",
    work: ["torso", "upper"],
    labels: ["Handtagen vid bröstet", "Pressa fram och ihop"],
    a: S({ kn: [56, 73], ft: [60, 91], kn2: [44, 74], ft2: [36, 91], el: [38, 40], ha: [52, 38] }),
    b: S({ kn: [56, 73], ft: [60, 91], kn2: [44, 74], ft2: [36, 91], el: [62, 36], ha: [77, 37] }),
  },
  pallof: {
    gear: "cable",
    // Seen from the side so the press forward shows; the stand is beside the person, behind the
    // figure, and the cable runs out from it to the hands.
    cableAt: [47, 37],
    cableBehind: true,
    work: ["torso"],
    labels: ["Handtaget mot bröstet", "Pressa ut – låt inte kroppen vrida"],
    a: S({ el: [49, 40], ha: [57, 34] }),
    b: S({ el: [62, 30], ha: [76, 31] }),
  },
  chop: {
    gear: "cable",
    cableAt: [10, 8],
    work: ["torso"],
    labels: ["Händerna högt vid trissan", "Dra diagonalt ner över kroppen"],
    a: F({ head: [47, 15], el: [36, 24], ha: [24, 14], el2: [38, 26], ha2: [26, 16] }),
    b: F({
      head: [53, 16],
      sh: [52, 27],
      el: [64, 50],
      ha: [74, 64],
      el2: [62, 52],
      ha2: [72, 66],
    }),
  },
  ergrow: {
    gear: "none",
    ergo: true,
    work: ["torso", "thigh", "upper"],
    labels: ["Fram: knän böjda, armar raka", "Driv med benen, dra till magen"],
    a: full({
      head: [55, 45],
      sh: [50, 56],
      hip: [38, 80],
      kn: [56, 62],
      ft: [70, 82],
      el: [60, 63],
      ha: [70, 66],
    }),
    b: full({
      head: [30, 46],
      sh: [33, 57],
      hip: [38, 80],
      kn: [58, 76],
      ft: [76, 83],
      el: [30, 70],
      ha: [44, 67],
    }),
  },
  superman: {
    chest: "down",
    pointedFeet: true,
    gear: "none",
    mat: true,
    work: ["torso", "thigh"],
    labels: ["Ligg på magen, armar fram", "Lyft armar och ben samtidigt"],
    a: full({
      head: [22, 85],
      sh: [30, 88],
      hip: [55, 89],
      kn: [71, 89],
      ft: [87, 89],
      el: [18, 88],
      ha: [7, 88],
    }),
    b: full({
      head: [21, 79],
      sh: [30, 84],
      hip: [55, 89],
      kn: [71, 86],
      ft: [86, 81],
      el: [18, 81],
      ha: [8, 77],
    }),
  },
  hyperext: {
    chest: "down",
    gear: "none",
    hyper: true,
    work: ["torso", "thigh"],
    labels: ["Fäll fram med rak rygg", "Res upp i linje med benen"],
    a: full({
      head: [64, 84],
      sh: [62, 72],
      hip: [50, 50],
      kn: [38, 63],
      ft: [27, 76],
      el: [54.7, 66.9],
      ha: [58.9, 72.6],
    }),
    b: full({
      head: [72, 30],
      sh: [66, 38],
      hip: [50, 50],
      kn: [38, 63],
      ft: [27, 76],
      el: [62, 46],
      ha: [67, 41],
    }),
  },
  revpecdeck: {
    gear: "none",
    backrest: true,
    bench: "seat",
    work: ["upper", "torso"],
    labels: ["Handtagen framför bröstet", "För armarna bakåt, skulderbladen ihop"],
    a: F({
      hip: [50, 60],
      kn: [58, 64],
      ft: [58, 88],
      kn2: [42, 64],
      ft2: [42, 88],
      el: [58, 31],
      ha: [53, 30],
      el2: [42, 31],
      ha2: [47, 30],
    }),
    b: F({
      hip: [50, 60],
      kn: [58, 64],
      ft: [58, 88],
      kn2: [42, 64],
      ft2: [42, 88],
      el: [66, 30],
      ha: [80, 30],
      el2: [34, 30],
      ha2: [20, 30],
    }),
  },
  revfly: {
    gear: "cable",
    dualCable: true,
    cross: true,
    cableAt: [92, 30],
    // The hands travel straight out at shoulder height; the arms swing forward of the body. Soft
    // elbows sit a little above the hands, so the forearm turns smoothly as it points at the viewer.
    depth: ["el", "ha", "el2", "ha2"],
    work: ["upper"],
    labels: ["Händerna korsade framför", "Dra isär till T, armar raka"],
    a: F({ el: [56, 29], ha: [44, 34], el2: [44, 29], ha2: [56, 34] }),
    b: F({ el: [66, 27], ha: [80, 32], el2: [34, 27], ha2: [20, 32] }),
  },
  reardelt: {
    gear: "dumbbell",
    work: ["upper"],
    labels: ["Framåtlutad, armar hänger", "Lyft ut åt sidorna, armbågar mjuka"],
    a: F({
      head: [50, 36],
      sh: [50, 42],
      hip: [50, 56],
      kn: [55, 74],
      ft: [57, 91],
      kn2: [45, 74],
      ft2: [43, 91],
      el: [55, 52],
      ha: [55, 62],
      el2: [45, 52],
      ha2: [45, 62],
    }),
    b: F({
      head: [50, 36],
      sh: [50, 42],
      hip: [50, 56],
      kn: [55, 74],
      ft: [57, 91],
      kn2: [45, 74],
      ft2: [43, 91],
      el: [64, 42],
      ha: [78, 43],
      el2: [36, 42],
      ha2: [22, 43],
    }),
  },
  wallsit: {
    gear: "none",
    wall: 30,
    work: ["thigh"],
    labels: ["Ryggen mot väggen, 90° i knät", "Håll positionen"],
    a: full({
      head: [36, 30],
      sh: [36, 41],
      hip: [36, 66],
      kn: [58, 66],
      ft: [58, 91],
      el: [44, 52],
      ha: [52, 62],
    }),
    b: full({
      head: [36, 30],
      sh: [36, 41],
      hip: [36, 67],
      kn: [58, 66],
      ft: [58, 91],
      el: [44, 53],
      ha: [52, 63],
    }),
  },
  sidelunge: {
    gear: "none",
    work: ["thigh"],
    labels: ["Stå med bred fotställning", "Sitt ner åt ena sidan, andra benet rakt"],
    a: F({
      kn: [58, 73],
      ft: [64, 91],
      kn2: [42, 73],
      ft2: [36, 91],
      el: [55, 42],
      ha: [50, 50],
      el2: [45, 42],
      ha2: [50, 50],
    }),
    b: F({
      head: [40, 36],
      sh: [40, 47],
      hip: [40, 68],
      kn: [60, 78],
      ft: [76, 91],
      kn2: [26, 74],
      ft2: [32, 91],
      el: [45, 58],
      ha: [42, 66],
      el2: [35, 58],
      ha2: [40, 66],
    }),
  },
  benchdip: {
    gear: "none",
    bench: "low",
    work: ["upper"],
    labels: ["Händerna på bänken, armar raka", "Sänk rumpan, armbågar bakåt"],
    a: full({
      head: [36, 38],
      sh: [35, 49],
      hip: [39, 73],
      kn: [60, 72],
      ft: [78, 91],
      el: [32, 60],
      ha: [30, 70],
    }),
    b: full({
      head: [39, 50],
      sh: [38, 61],
      hip: [42, 84],
      kn: [62, 80],
      ft: [78, 91],
      el: [24, 62],
      ha: [30, 70],
    }),
  },
  skullcrusher: {
    chest: "up",
    gear: "barbell",
    bench: "high",
    work: ["upper"],
    labels: ["Armarna raka över bröstet", "Böj armbågarna, stången mot pannan"],
    a: full({ ...benchLie, el: [32, 45], ha: [32, 31] }),
    b: full({ ...benchLie, el: [32, 45], ha: [21, 50] }),
  },
  overheadtri: {
    gear: "dumbbell",
    cableAt: [86, 86],
    work: ["upper"],
    labels: ["Vikten bakom huvudet", "Sträck armarna rakt upp"],
    a: S({ el: [54, 13], ha: [44, 24], el2: [51, 13], ha2: [41, 24] }),
    b: S({ el: [53, 13], ha: [52, 0], el2: [50, 13], ha2: [49, 0] }),
  },
  pullover: {
    chest: "up",
    gear: "dumbbell",
    bench: "high",
    work: ["torso", "upper"],
    labels: ["Armarna bakom huvudet", "För vikten i båge över bröstet"],
    a: full({ ...benchLie, el: [18, 55], ha: [5, 55] }),
    b: full({ ...benchLie, el: [31, 45], ha: [32, 31] }),
  },
  twist: {
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Luta bakåt, händerna åt höger", "Rotera händerna till vänster"],
    a: F({
      head: [52, 52],
      sh: [51, 63],
      hip: [50, 86],
      kn: [60, 73],
      ft: [66, 82],
      kn2: [40, 73],
      ft2: [34, 82],
      el: [62, 70],
      ha: [66, 78],
      el2: [56, 72],
      ha2: [64, 78],
    }),
    b: F({
      head: [48, 52],
      sh: [49, 63],
      hip: [50, 86],
      kn: [60, 73],
      ft: [66, 82],
      kn2: [40, 73],
      ft2: [34, 82],
      el: [44, 72],
      ha: [36, 78],
      el2: [38, 70],
      ha2: [34, 78],
    }),
  },
  birddog: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["torso", "thigh"],
    labels: ["På alla fyra, rak rygg", "Sträck ut motsatt arm och ben"],
    a: full({
      head: [74, 66],
      sh: [66, 71],
      hip: [42, 71],
      kn: [44, 90],
      ft: [24, 91],
      el: [66, 81],
      ha: [66, 91],
      kn2: [40, 90],
      ft2: [21, 91],
      el2: [63, 81],
      ha2: [63, 91],
    }),
    b: full({
      head: [74, 66],
      sh: [66, 71],
      hip: [42, 71],
      kn: [44, 90],
      ft: [24, 91],
      el: [80, 69],
      ha: [93, 67],
      kn2: [24, 71],
      ft2: [7, 70],
      el2: [63, 81],
      ha2: [63, 91],
    }),
  },
  deadbug: {
    chest: "up",
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Rygg i golvet, armar och knän upp", "Sänk motsatt arm och ben"],
    a: full({
      head: [16, 84],
      sh: [26, 86],
      hip: [52, 88],
      kn: [56, 70],
      ft: [72, 70],
      kn2: [53, 70],
      ft2: [69, 70],
      el: [28, 74],
      ha: [29, 62],
      el2: [25, 74],
      ha2: [26, 62],
    }),
    b: full({
      head: [16, 84],
      sh: [26, 86],
      hip: [52, 88],
      kn: [68, 84],
      ft: [86, 86],
      kn2: [53, 70],
      ft2: [69, 70],
      el: [16, 80],
      ha: [5, 80],
      el2: [25, 74],
      ha2: [26, 62],
    }),
  },
  sidebend: {
    gear: "dumbbell",
    work: ["torso"],
    labels: ["Stå rakt, vikten vid sidan", "Böj åt sidan, vikten ner mot knät"],
    a: F({ el: [59, 41], ha: [60, 56], el2: [43, 38], ha2: [42, 28] }),
    b: F({
      head: [60, 18],
      sh: [57, 28],
      el: [64, 44],
      ha: [64, 62],
      el2: [48, 36],
      ha2: [48, 26],
    }),
  },
  // Kneeling an arm's length and more from the stack, so the curl ends clear of it.
  kneelcrunch: {
    chest: "down",
    gear: "cable",
    cableAt: [56, 4],
    work: ["torso"],
    labels: ["På knä, repet vid huvudet", "Rulla ner, armbågar mot knäna"],
    // The hips stay still and the torso curls forward and down; the hands stay at the head, so
    // the arms turn with the torso and the elbows come down towards the knees.
    a: full({
      head: [44, 30],
      sh: [42, 41],
      hip: [38, 66],
      kn: [36, 90],
      ft: [16, 91],
      el: [50, 40],
      ha: [47, 30],
    }),
    b: full({
      head: [68.7, 81.5],
      sh: [62.4, 72.5],
      hip: [38, 66],
      kn: [36, 90],
      ft: [16, 91],
      el: [62.6, 80.6],
      ha: [72.9, 78.6],
    }),
  },
  machinecrunch: {
    gear: "none",
    backrest: true,
    bench: "seat",
    work: ["torso"],
    labels: ["Sitt upprätt, händerna vid dynorna", "Rulla ihop bålen framåt"],
    a: full({ ...seatSide, el: [48, 30], ha: [50, 26] }),
    b: full({ ...seatSide, head: [58, 38], sh: [52, 44], el: [60, 46], ha: [62, 40] }),
  },
  march: {
    gear: "kettlebell",
    work: ["torso", "thigh"],
    labels: ["Vikten mot bröstet", "Lyft knät högt, bålen still"],
    a: S({ el: [55, 40], ha: [56, 33] }),
    b: S({ el: [55, 40], ha: [56, 33], kn: [66, 56], ft: [64, 74] }),
  },
  latstep: {
    gear: "band",
    work: ["thigh"],
    labels: ["Halvböjda knän, bandet spänt", "Kliv ut åt sidan"],
    a: F({ hip: [50, 58], kn: [56, 75], ft: [57, 91], kn2: [44, 75], ft2: [43, 91] }),
    b: F({ hip: [53, 58], kn: [64, 75], ft: [70, 91], kn2: [46, 75], ft2: [43, 91] }),
  },
  quadkick: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["thigh"],
    labels: ["På alla fyra", "Pressa foten mot taket"],
    a: full({
      head: [74, 66],
      sh: [66, 71],
      hip: [42, 71],
      kn: [44, 90],
      ft: [24, 91],
      el: [66, 81],
      ha: [66, 91],
    }),
    b: full({
      head: [74, 66],
      sh: [66, 71],
      hip: [42, 71],
      kn: [24, 66],
      ft: [22, 48],
      kn2: [41, 90],
      ft2: [21, 91],
      el: [66, 81],
      ha: [66, 91],
    }),
  },
  revhyper: {
    chest: "down",
    pointedFeet: true,
    gear: "none",
    bench: "high",
    work: ["thigh", "torso"],
    labels: ["Överkroppen på bänken, benen ner", "Lyft benen bakåt-upp"],
    a: full({
      head: [18, 56],
      sh: [27, 59],
      hip: [62, 60],
      kn: [65.5, 75.5],
      ft: [72, 91],
      el: [22.6, 69.5],
      ha: [14, 76],
    }),
    b: full({
      head: [18, 56],
      sh: [27, 59],
      hip: [62, 60],
      kn: [80, 58],
      ft: [96, 56],
      el: [22.6, 69.5],
      ha: [14, 76],
    }),
  },
  sidelie: {
    // Seen from the front, chest to the viewer like the side plank: the head rests on the bottom
    // arm, the top hand on the hip, and the top leg lifts straight up from the bottom one.
    view: "front",
    gear: "none",
    mat: true,
    work: ["thigh"],
    labels: ["Ligg på sidan", "Lyft övre benet"],
    a: {
      head: [80, 79],
      sh: [70, 83],
      hip: [46, 85],
      kn: [30, 84.5],
      ft: [14, 85.5],
      kn2: [30, 88],
      ft2: [14, 89.5],
      el: [76, 89.5],
      ha: [84, 84],
      el2: [56, 79],
      ha2: [47, 80],
    },
    b: {
      head: [80, 79],
      sh: [70, 83],
      hip: [46, 85],
      kn: [32.1, 77],
      ft: [18.3, 69],
      kn2: [30, 88],
      ft2: [14, 89.5],
      el: [76, 89.5],
      ha: [84, 84],
      el2: [56, 79],
      ha2: [47, 80],
    },
  },
  abduct: {
    gear: "none",
    backrest: true,
    bench: "seat",
    work: ["thigh"],
    labels: ["Knäna ihop", "Pressa isär knäna"],
    a: F({
      hip: [50, 60],
      kn: [55, 66],
      ft: [56, 88],
      kn2: [45, 66],
      ft2: [44, 88],
      el: [58, 46],
      ha: [60, 58],
      el2: [42, 46],
      ha2: [40, 58],
    }),
    b: F({
      hip: [50, 60],
      kn: [68, 64],
      ft: [64, 88],
      kn2: [32, 64],
      ft2: [36, 88],
      el: [58, 46],
      ha: [60, 58],
      el2: [42, 46],
      ha2: [40, 58],
    }),
  },
  cableabd: {
    gear: "cable",
    gearAt: "ft",
    cableAt: [86, 88],
    work: ["thigh"],
    labels: ["Stå på ett ben vid kabeln", "För benet ut åt sidan"],
    a: F({
      kn: [53, 73],
      ft: [53, 91],
      kn2: [47, 73],
      ft2: [46, 91],
      el2: [36, 30],
      ha2: [26, 26],
    }),
    b: F({
      kn: [62, 72],
      ft: [72, 86],
      kn2: [47, 73],
      ft2: [46, 91],
      el2: [36, 30],
      ha2: [26, 26],
    }),
  },
  burpee: {
    // From arms up to the floor the forearms come down in front of the body.
    turn: { ha: 1, ha2: 1 },
    chest: "down",
    gear: "none",
    work: ["thigh", "torso", "upper"],
    labels: ["Stå upp", "Ner i armhävningsläge"],
    a: S({ el: [54, 22], ha: [56, 10] }),
    b: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [31, 80],
      ft: [16, 88],
      el: [70, 78],
      ha: [70, 91],
    }),
  },
  jack: {
    gear: "none",
    work: ["thigh", "upper"],
    labels: ["Fötterna ihop, armar nere", "Hoppa isär, armar upp"],
    a: F({ kn: [53, 73], ft: [53, 91], kn2: [47, 73], ft2: [47, 91] }),
    b: F({
      kn: [60, 73],
      ft: [68, 91],
      kn2: [40, 73],
      ft2: [32, 91],
      el: [62, 17],
      ha: [64, 5],
      el2: [38, 17],
      ha2: [36, 5],
    }),
  },
  bike: {
    gear: "none",
    bike: true,
    work: ["thigh"],
    labels: ["Höger pedal ner", "Vänster pedal ner"],
    a: full({
      head: [62, 24],
      sh: [55, 33],
      hip: [36, 52],
      kn: [56, 58],
      ft: [56, 76],
      kn2: [50, 70],
      ft2: [44, 88],
      el: [64, 44],
      ha: [72, 48],
    }),
    b: full({
      head: [62, 24],
      sh: [55, 33],
      hip: [36, 52],
      kn: [50, 70],
      ft: [44, 88],
      kn2: [56, 58],
      ft2: [56, 76],
      el: [64, 44],
      ha: [72, 48],
    }),
  },
  jump: {
    gear: "none",
    work: ["thigh"],
    labels: ["Sitt ner och ladda", "Explodera upp"],
    a: full({
      head: [58, 41],
      sh: [55, 52],
      hip: [36, 68],
      kn: [58, 72],
      ft: [50, 91],
      el: [42, 62],
      ha: [32, 68],
    }),
    b: S({
      head: [50, 3],
      sh: [50, 14],
      hip: [50, 42],
      kn: [52, 60],
      ft: [48, 77],
      el: [56, 8],
      ha: [60, 0],
    }),
  },
  ropes: {
    gear: "none",
    rope: true,
    work: ["upper", "torso"],
    labels: ["Händerna upp", "Slå ner repen"],
    a: full({
      head: [58, 26],
      sh: [54, 37],
      hip: [42, 62],
      kn: [56, 74],
      ft: [50, 91],
      el: [64, 40],
      ha: [76, 34],
    }),
    b: full({
      head: [58, 28],
      sh: [54, 39],
      hip: [42, 63],
      kn: [56, 75],
      ft: [50, 91],
      el: [62, 52],
      ha: [76, 62],
    }),
  },
  punch: {
    gear: "none",
    work: ["upper", "torso"],
    labels: ["Garden uppe", "Slå rakt fram"],
    a: full({
      head: [52, 16],
      sh: [50, 28],
      hip: [48, 55],
      kn: [56, 73],
      ft: [60, 91],
      kn2: [42, 74],
      ft2: [36, 91],
      el: [56, 40],
      ha: [58, 26],
    }),
    b: full({
      head: [54, 16],
      sh: [53, 28],
      hip: [48, 55],
      kn: [56, 73],
      ft: [60, 91],
      kn2: [42, 74],
      ft2: [36, 91],
      el: [66, 27],
      ha: [80, 25],
    }),
  },
  invrow: {
    chest: "up",
    gear: "none",
    rings: true,
    work: ["torso", "upper"],
    labels: ["Häng under ringarna, rak kropp", "Dra bröstet upp mot händerna"],
    // The body stays straight (knees soft) and turns on the heels; at the top the chest reaches the rings and
    // the elbows point down behind the back.
    a: full({
      head: [16.2, 63.4],
      sh: [25.5, 67.1],
      hip: [53.4, 78.1],
      kn: [70.6, 83.6],
      ft: [86, 91],
      el: [36.2, 58],
      ha: [46, 48],
    }),
    b: full({
      head: [31.2, 39.8],
      sh: [38.5, 46.6],
      hip: [60.4, 67.1],
      kn: [74.4, 78.5],
      ft: [86, 91],
      el: [39.8, 60.5],
      ha: [46, 48],
    }),
  },
  uprightrow: {
    gear: "barbell",
    // In the cable version the pulley sits on the floor in front of the feet.
    cableAt: [50, 90],
    work: ["upper"],
    labels: ["Armarna nere framför låren", "Dra upp till hakan, armbågar högt"],
    a: F({ el: [55, 42], ha: [52, 56], el2: [45, 42], ha2: [48, 56] }),
    b: F({ el: [66, 26], ha: [54, 28], el2: [34, 26], ha2: [46, 28] }),
  },
  nordic: {
    chest: "down",
    gear: "none",
    mat: true,
    work: ["thigh"],
    labels: ["På knä, fötterna fixerade", "Fäll framåt så långsamt du kan"],
    a: full({
      head: [30, 25],
      sh: [29, 36],
      hip: [27, 64],
      kn: [24, 90],
      ft: [6, 91],
      el: [34, 48],
      ha: [36, 42],
    }),
    // Halfway the body has turned about the knees, so the knees stay on the pad.
    mid: full({
      head: [61.1, 36.3],
      sh: [54.9, 45.4],
      hip: [39.4, 68.8],
      kn: [24, 90],
      ft: [6, 91],
      el: [53.3, 58.3],
      ha: [58, 54.1],
    }),
    b: full({
      head: [84, 62],
      sh: [73, 67],
      hip: [48, 79],
      kn: [24, 90],
      ft: [6, 91],
      el: [78, 78],
      ha: [82, 88],
    }),
  },
  seatedlegcurl: {
    gear: "none",
    bench: "seat",
    backrest: true,
    work: ["thigh"],
    labels: ["Benen raka framåt", "Böj hälarna ner och bak"],
    a: full({
      head: [36, 22],
      sh: [37, 34],
      hip: [40, 60],
      kn: [60, 60],
      ft: [82, 58],
      el: [39, 48],
      ha: [44, 60],
    }),
    b: full({
      head: [36, 22],
      sh: [37, 34],
      hip: [40, 60],
      kn: [60, 60],
      ft: [54, 82],
      el: [39, 48],
      ha: [44, 60],
    }),
  },
  standlegcurl: {
    gear: "none",
    work: ["thigh"],
    labels: ["Stå stabilt, benet rakt", "Böj hälen mot rumpan"],
    a: S({ el: [60, 40], ha: [68, 46] }),
    b: S({ el: [60, 40], ha: [68, 46], kn: [53, 73], ft: [36, 62] }),
  },
  ballcurl: {
    chest: "up",
    gear: "none",
    mat: true,
    ball: true,
    work: ["thigh"],
    labels: ["Höften uppe, benen raka", "Dra hälarna mot rumpan"],
    a: full({
      head: [14, 86],
      sh: [24, 87],
      hip: [46, 80],
      kn: [64, 79],
      ft: [82, 80],
      el: [32, 90],
      ha: [40, 90],
    }),
    b: full({
      head: [14, 86],
      sh: [24, 86],
      hip: [46, 70],
      kn: [62, 64],
      ft: [70, 80],
      el: [32, 90],
      ha: [40, 90],
    }),
  },
  seatedcalf: {
    gear: "none",
    bench: "seat",
    work: ["shin"],
    labels: ["Hälarna ner", "Pressa upp på tå"],
    a: full({ ...seatSide, kn: [58, 60], ft: [60, 88], el: [50, 46], ha: [56, 58] }),
    b: full({ ...seatSide, kn: [58, 55], ft: [61, 84], el: [50, 44], ha: [56, 54] }),
  },
  handstand: {
    gear: "none",
    wall: 60,
    work: ["upper"],
    labels: ["Handstående, armar raka", "Sänk huvudet mot golvet"],
    a: full({
      head: [52, 72],
      sh: [52, 64],
      hip: [55, 38],
      kn: [56, 21],
      ft: [56, 5],
      el: [51, 78],
      ha: [50, 91],
    }),
    b: full({
      head: [52, 86],
      sh: [53, 76],
      hip: [55, 50],
      kn: [56, 33],
      ft: [56, 17],
      el: [40, 82],
      ha: [50, 91],
    }),
  },
  pike: {
    gear: "none",
    mat: true,
    work: ["upper"],
    labels: ["Höften högt, armar raka", "Sänk huvudet mellan händerna"],
    a: full({
      head: [66, 74],
      sh: [62, 67],
      hip: [44, 46],
      kn: [32, 68],
      ft: [20, 90],
      el: [63, 79],
      ha: [64, 91],
    }),
    b: full({
      head: [68, 86],
      sh: [62, 78],
      hip: [44, 52],
      kn: [32, 71],
      ft: [20, 90],
      el: [54, 82],
      ha: [64, 91],
    }),
  },
  floorpress: {
    chest: "up",
    gear: "dumbbell",
    mat: true,
    work: ["torso", "upper"],
    labels: ["Armbågarna i golvet", "Pressa upp"],
    a: full({
      head: [22, 85],
      sh: [31, 88],
      hip: [58, 89],
      kn: [72, 74],
      ft: [80, 91],
      el: [40, 89],
      ha: [37, 76],
    }),
    b: full({
      head: [22, 85],
      sh: [31, 88],
      hip: [58, 89],
      kn: [72, 74],
      ft: [80, 91],
      el: [33, 74],
      ha: [32, 60],
    }),
  },
  floorfly: {
    // The arms open out to the sides, towards and away from the viewer.
    depth: ["el", "ha", "el2", "ha2"],
    chest: "up",
    gear: "dumbbell",
    mat: true,
    work: ["torso", "upper"],
    labels: ["Armarna ihop ovanför bröstet", "Öppna tills armbågarna nuddar golvet"],
    a: full({
      head: [22, 85],
      sh: [31, 88],
      hip: [58, 89],
      kn: [72, 74],
      ft: [80, 91],
      el: [33, 74],
      ha: [32, 60],
    }),
    b: full({
      head: [22, 85],
      sh: [31, 88],
      hip: [58, 89],
      kn: [72, 74],
      ft: [80, 91],
      el: [38, 89],
      ha: [30, 90],
      el2: [34, 89],
      ha2: [27, 90],
    }),
  },
  sealrow: {
    chest: "down",
    gear: "dumbbell",
    bench: "high",
    work: ["torso", "upper"],
    labels: ["På magen på bänken, armar hänger", "Dra armbågarna mot taket"],
    a: full({
      head: [20, 54],
      sh: [29, 58],
      hip: [56, 59],
      kn: [72, 60],
      ft: [88, 61],
      el: [30, 72],
      ha: [30, 86],
    }),
    b: full({
      head: [20, 54],
      sh: [29, 58],
      hip: [56, 59],
      kn: [72, 60],
      ft: [88, 61],
      el: [42, 52],
      ha: [38, 64],
    }),
  },
  spidercurl: {
    chest: "down",
    gear: "dumbbell",
    bench: "high",
    work: ["upper", "fore"],
    labels: ["Bröstet mot bänken, armen hänger", "Böj upp, överarmen lodrät"],
    a: full({
      head: [20, 54],
      sh: [29, 58],
      hip: [56, 59],
      kn: [72, 60],
      ft: [88, 61],
      el: [29, 72],
      ha: [29, 86],
    }),
    b: full({
      head: [20, 54],
      sh: [29, 58],
      hip: [56, 59],
      kn: [72, 60],
      ft: [88, 61],
      el: [29, 72],
      ha: [18, 64],
    }),
  },
  renegade: {
    chest: "down",
    gear: "dumbbell",
    mat: true,
    work: ["torso", "upper"],
    labels: ["Armhävningsläge på hantlarna", "Ro upp ena hanteln"],
    a: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [31, 80],
      ft: [16, 88],
      el: [70, 78],
      ha: [70, 89],
      el2: [67, 78],
      ha2: [67, 89],
    }),
    b: full({
      head: [79, 60],
      sh: [70, 65],
      hip: [45, 72],
      kn: [31, 80],
      ft: [16, 88],
      el: [58, 64],
      ha: [64, 76],
      el2: [67, 78],
      ha2: [67, 89],
    }),
  },
  svend: {
    gear: "dumbbell",
    work: ["torso", "upper"],
    labels: ["Pressa ihop vikten mot bröstet", "Pressa rakt fram"],
    a: S({ el: [56, 44], ha: [60, 36] }),
    b: S({ el: [66, 36], ha: [80, 36] }),
  },
  pistol: {
    gear: "none",
    work: ["thigh"],
    labels: ["Stå på ett ben", "Sitt ner, andra benet rakt fram"],
    a: S({ el: [62, 36], ha: [74, 36], el2: [59, 36], ha2: [71, 36] }),
    b: full({
      head: [60, 44],
      sh: [56, 55],
      hip: [38, 72],
      kn: [58, 72],
      ft: [50, 91],
      kn2: [58, 71],
      ft2: [78, 72],
      el: [68, 56],
      ha: [80, 56],
      el2: [66, 56],
      ha2: [78, 56],
    }),
  },
  conccurl: {
    gear: "dumbbell",
    bench: "seat",
    work: ["upper", "fore"],
    labels: ["Armbågen mot låret, armen rak", "Böj upp mot axeln"],
    a: full({
      head: [55, 30],
      sh: [50, 40],
      hip: [40, 60],
      kn: [58, 60],
      ft: [60, 86],
      el: [54, 56],
      ha: [56, 72],
    }),
    b: full({
      head: [55, 30],
      sh: [50, 40],
      hip: [40, 60],
      kn: [58, 60],
      ft: [60, 86],
      el: [54, 56],
      ha: [60, 41],
    }),
  },
  hollow: {
    chest: "up",
    gear: "none",
    mat: true,
    work: ["torso"],
    labels: ["Ländryggen i golvet", "Lyft armar och ben, håll bananformen"],
    a: full({
      head: [18, 82],
      sh: [26, 85],
      hip: [52, 88],
      kn: [68, 85],
      ft: [84, 82],
      el: [16, 81],
      ha: [6, 78],
    }),
    b: full({
      head: [18, 79],
      sh: [26, 83],
      hip: [52, 88],
      kn: [68, 83],
      ft: [84, 78],
      el: [16, 77],
      ha: [6, 73],
    }),
  },
  lsit: {
    gear: "none",
    parallettes: true,
    work: ["torso", "upper"],
    labels: ["Tryck upp kroppen", "Håll benen raka framåt"],
    // Seated between the parallettes, then pressed up on straight arms with the legs held level.
    a: full({
      head: [51, 54],
      sh: [50, 65],
      hip: [48.5, 89.5],
      kn: [64.5, 89.8],
      ft: [80.5, 89.9],
      el: [43, 73.6],
      ha: [52, 80],
    }),
    b: full({
      head: [51, 47],
      sh: [50, 58],
      hip: [49, 82.5],
      kn: [65, 82],
      ft: [81, 81.5],
      el: [50.7, 69],
      ha: [52, 80],
    }),
  },
  extrot: {
    gear: "band",
    cableAt: [12, 44],
    work: ["upper"],
    labels: ["Armbågen mot sidan, 90°", "Rotera underarmen utåt"],
    a: F({ el: [58, 42], ha: [46, 45] }),
    b: F({ el: [58, 42], ha: [70, 40] }),
  },
  crab: {
    chest: "up",
    gear: "none",
    work: ["upper", "thigh"],
    labels: ["Händer och fötter i golvet", "Gå framåt, höften uppe"],
    a: full({
      head: [22, 58],
      sh: [27, 66],
      hip: [48, 72],
      kn: [62, 66],
      ft: [70, 91],
      el: [26, 78],
      ha: [25, 91],
    }),
    b: full({
      head: [28, 58],
      sh: [33, 66],
      hip: [54, 72],
      kn: [68, 66],
      ft: [74, 91],
      el: [32, 78],
      ha: [31, 91],
    }),
  },
  getup: {
    chest: "up",
    gear: "kettlebell",
    work: ["torso", "upper", "thigh"],
    labels: ["Ligg ner, vikten rakt upp", "Res dig med armen låst"],
    a: full({
      head: [16, 84],
      sh: [26, 86],
      hip: [52, 88],
      kn: [66, 74],
      ft: [78, 91],
      el: [28, 74],
      ha: [29, 62],
    }),
    b: S({ el: [51, 13], ha: [51, 1] }),
  },
  cardio: {
    gear: "none",
    work: ["thigh"],
    labels: ["Vänster fram", "Höger fram"],
    a: S({
      head: [53, 15],
      sh: [52, 27],
      kn: [62, 68],
      ft: [58, 85],
      kn2: [42, 75],
      ft2: [34, 88],
      el: [44, 38],
      ha: [50, 48],
      el2: [60, 36],
      ha2: [68, 28],
    }),
    b: S({
      head: [53, 15],
      sh: [52, 27],
      kn: [42, 75],
      ft: [34, 88],
      kn2: [62, 68],
      ft2: [58, 85],
      el: [60, 36],
      ha: [68, 28],
      el2: [44, 38],
      ha2: [50, 48],
    }),
  },
};

const RULES: [RegExp, Pattern][] = [
  [/raka armars pulldown|straight-?arm|pullover i kabel|kabelpullover/, "straightarm"],
  [/roddmaskin|roddintervall/, "ergrow"],
  [/superman|ryggresning på golvet/, "superman"],
  [/hyperext|ryggres i maskin/, "hyperext"],
  [/omvänd pec deck|reverse pec/, "revpecdeck"],
  [/omvänd flyes i kabel|reverse cable fly/, "revfly"],
  [/omvänd flyes|reverse fly|rear delt/, "reardelt"],
  [/wall sit/, "wallsit"],
  [/sidoutfall|kosack/, "sidelunge"],
  [/tricepsdips på bänk|tricepsdips med raka ben|bänkdips/, "benchdip"],
  [/fransk press|jm-press|skull ?crusher|liggande triceps/, "skullcrusher"],
  [/overhead triceps|triceps overhead|katana/, "overheadtri"],
  [/^pullovers?$/, "pullover"],
  [/ryska twist|russian twist|rotationsmaskin/, "twist"],
  [/bird dog/, "birddog"],
  [/dead bug/, "deadbug"],
  [/side bends|sidoböj/, "sidebend"],
  [/kabelcrunch/, "kneelcrunch"],
  [/magmaskin/, "machinecrunch"],
  [/goblet march/, "march"],
  [/bålrotation med band/, "chop"],
  [/sidosteg/, "latstep"],
  [/donkey|fire hydrant/, "quadkick"],
  [/reverse hyper/, "revhyper"],
  [/clamshell|sidoliggande benlyft/, "sidelie"],
  [/adduktormaskin|abduktormaskin/, "abduct"],
  [/kabelabduktion/, "cableabd"],
  [/^benspark i maskin/, "glute"],
  [/burpee/, "burpee"],
  [/jumping jacks|seal jacks/, "jack"],
  [/cykling|cykelinterv|spinning|assault bike/, "bike"],
  [/boxjump|box jump|tuck jump|broad jump|knäböjshopp|hopprep/, "jump"],
  [/battling ropes/, "ropes"],
  [/skuggboxning/, "punch"],
  [/ringrodd/, "invrow"],
  [/dragkedja|upright row/, "uprightrow"],
  [/nordic/, "nordic"],
  [/sittande bencurl/, "seatedlegcurl"],
  [/lårcurl stående/, "standlegcurl"],
  [/bencurl med boll|glidande bencurl/, "ballcurl"],
  [/sittande tåhäv|^tåhävning i maskin/, "seatedcalf"],
  [/handstående/, "handstand"],
  [/pike/, "pike"],
  [/golvpress/, "floorpress"],
  [/flyes på golvet/, "floorfly"],
  [/seal row|bröststöttad rodd/, "sealrow"],
  [/spidercurl/, "spidercurl"],
  [/renegade/, "renegade"],
  [/svend/, "svend"],
  [/pistol/, "pistol"],
  [/koncentrationscurl/, "conccurl"],
  [/hollow/, "hollow"],
  [/l-sitt/, "lsit"],
  [/utåtrotation/, "extrot"],
  [/krabbgång/, "crab"],
  [/turkish/, "getup"],
  [/flyes med band/, "crossover"],
  [/leg extension/, "legext"],
  [/y-lyft|y-raise/, "lateral"],
  [/farmers walk|suitcase carry|bondgång/, "shrug"],
  [/waiters walk/, "ohp"],
  [/wall balls/, "squat"],
  [/hang clean|kettlebell clean|power clean|sandsäckslyft|slam ball|kettlebell windmill/, "hinge"],
  [/snatch|devil press|man makers/, "ohp"],
  [/inchworm/, "pushup"],
  [/tåhäv|calf/, "calf"],
  [/face pull/, "facepull"],
  [/pec deck|butterfly|flyes i maskin/, "pecdeck"],
  [/crossover|kryssdrag|cable fly|kabelflyes|flyes i kabel/, "crossover"],
  [/sittande (kabel)?rodd|kabelrodd|seated (cable )?row|rodd i kabel/, "seatedrow"],
  [/benpress|leg press/, "legpress"],
  [/pallof/, "pallof"],
  [/vedhugg|woodchop|kabelrotation/, "chop"],
  [
    /bröstpress i maskin|lutande bröstpress i maskin|chest press machine|bröstpress maskin/,
    "machinepress",
  ],
  [/^kabelpress|kabelbröstpress|bröstpress i kabel|bröstpress med band/, "cablepress"],
  [/jm-press/, "triceps"],
  [/döda häng|dead hang/, "hang"],
  [/skulderbladsdrag/, "vpull"],
  [/kabelabduktion|fire hydrant|donkey|clamshell|sidoliggande benlyft/, "glute"],
  [/fladderspark|saxspark|omvända crunches|dragon flag/, "legraise"],
  [/maghjul|rollout/, "rollout"],
  [/mountain|bear crawl/, "climber"],
  [/planka|plank|hollow|l-sitt/, "plank"],
  [/hängande|captain|knälyft/, "hang"],
  [/benlyft|v-ups|dead bug/, "legraise"],
  [
    /crunch|sit-?up|magmaskin|ryska|twist|rotation|side bend|bird dog|pallof|bålrot|goblet march/,
    "core",
  ],
  [/tåhäv|calf/, "calf"],
  [/bencurl|lårcurl|leg curl|nordic/, "legcurl"],
  [/bensträck/, "legext"],
  [/höftlyft|hip thrust|hip raise/, "hipthrust"],
  [/bridge/, "bridge"],
  [/triceps kickback/, "kickback"],
  [/kickback|benspark|multihip|abduktor|adduktor|sidosteg/, "glute"],
  [/trappsteg|stairmaster/, "cardio"],
  [/utfall|bulgar|lunge|bänksteg|step-?up/, "lunge"],
  [/dips/, "dips"],
  [/triceps|pushdown|fransk|tricepspress/, "triceps"],
  [/curl/, "curl"],
  [/shrug|dragkedja/, "shrug"],
  [/sidolyft|omvänd flyes|omvänd pec|reverse/, "lateral"],
  [/framåtlyft/, "front"],
  [/flyes|pec deck|kryssdrag|crossover|pullover/, "fly"],
  [/släd|sled|prowler/, "sled"],
  [/chins|pull-?up|latsdrag|pulldown/, "vpull"],
  [/marklyft|deadlift|good morning|sving|swing|hyperext|ryggres|superman/, "hinge"],
  [/rodd|row|face pull/, "row"],
  [/armhäv|push-?up/, "pushup"],
  [/knäböj|squat|benpress|wall sit|bältes|pendel/, "squat"],
  [
    /axelpress|militär|push press|arnold|kneeling|landmine press|viking|frontpress|seated dumbbell|thruster|rensa och pressa/,
    "ohp",
  ],
  [/bänkpress|bröstpress|kabelpress|hantelpress|smith.*press|bench/, "bench"],
];

export interface Setup {
  gear: Gear;
  cable?: "high" | "low" | "mid" | undefined;
  incline?: boolean;
  decline?: boolean;
  machine?: boolean;
  primary: string;
}

const HIGH_CABLE: Pattern[] = ["vpull", "triceps", "fly"];
const LOW_CABLE: Pattern[] = [
  "curl",
  "lateral",
  "front",
  "shrug",
  "kickback",
  "glute",
  "uprightrow",
];

/** Övningsspecifik uppsättning: redskap, bänkvinkel, kabelhöjd och exakt muskeltext. */
export function setupFor(ex: Pick<ExercisePreset, "name" | "muscle"> & { eq?: string[] }): Setup {
  const n = ex.name.toLowerCase();
  const pat = patternFor(ex);
  const base = SCENES[pat].gear;
  let gear: Gear = base;
  const banded = /gummiband|med band|\bband/.test(n) && !/löpband/.test(n);
  const cable =
    (!banded &&
      /kabel|cable|crossover|kryssdrag|face pull|pushdown|latsdrag|pulldown|sittande rodd|med rep|pallof|vedhugg|woodchop|katana|bayesian|cuff/.test(
        n,
      )) ||
    ((
      [
        "crossover",
        "seatedrow",
        "facepull",
        "cablepress",
        "pallof",
        "chop",
        "straightarm",
      ] as Pattern[]
    ).includes(pat) &&
      !banded);
  const eq = ex.eq ?? [];
  if (cable) gear = "cable";
  else if (/kettlebell|sving|swing|goblet/.test(n) && !/hantel|hantlar/.test(n))
    gear = "kettlebell";
  else if (banded) gear = "band";
  else if (/wall ball|slam ball|medicinboll/.test(n)) gear = "medball";
  else if (/viktskiva/.test(n)) gear = "plate";
  else if (/skulderblad|sandsäck|bälte/.test(n)) gear = "none";
  else if (/hantel|dumbbell|hantlar|renegade/.test(n)) gear = "dumbbell";
  else if (/skivstång|stång|barbell|trap bar|ez|militär|smith/.test(n)) gear = "barbell";
  else if (/maskin|machine|pec deck|benpress|bensträck|bencurl|hack/.test(n)) gear = "none";
  else if (
    /armhäv|planka|dips|chins|pull-?up|kroppsvikt|utan vikt|ring|handstående|roddmaskin|roddintervall|löpband|hyperext|ryggres|superman|greppklämm|skulderblad/.test(
      n,
    )
  )
    gear = "none";
  else if (/push press|landmine|viking|bradford|z-press|rensa och pressa|dragcurl/.test(n))
    gear = "barbell";
  else if (eq[0] === "ingen" && gear !== "wheel") gear = "none";
  else if (eq[0] === "gummiband") gear = "band";
  else if (eq[0] === "hantlar" && gear !== "none") gear = "dumbbell";
  else if (eq[0] === "kettlebell" && gear !== "none") gear = "kettlebell";
  const machine =
    /maskin|machine|pec deck|benpress|hack|smith|bensträck|bencurl|multihip/.test(n) &&
    !(["legpress", "pecdeck", "machinepress", "ballcurl"] as Pattern[]).includes(pat) &&
    !SCENES[pat].bench;
  // "Nedåtlutande" contains "lutande", so the decline is ruled out before the incline is matched.
  const decline = /decline|nedåtlutande/.test(n);
  const incline =
    !decline &&
    /lutande|incline/.test(n) &&
    ["bench", "fly", "row", "curl", "lateral"].includes(pat);
  const c: Setup["cable"] = cable
    ? /nerifrån/.test(n)
      ? "low"
      : /uppifrån/.test(n)
        ? "high"
        : pat === "row" || /face pull|crossover|kryss/.test(n)
          ? "mid"
          : HIGH_CABLE.includes(pat)
            ? "high"
            : LOW_CABLE.includes(pat)
              ? "low"
              : "mid"
    : undefined;
  let primary = PRIMARY[pat];
  if (pat === "bench" || pat === "fly")
    primary = incline ? "Övre bröst (clavicular)" : decline ? "Nedre bröst" : primary;
  if (/hammer/.test(n)) primary = "Brachialis & underarm";
  if (/omvänd flyes|omvänd pec|reverse pec|reverse fly|face pull/.test(n))
    primary = "Bakre delta & övre rygg";
  if (/smal|close/.test(n) && pat === "bench") primary = "Triceps & inre bröst";
  if (/rumänsk|rdl|stela ben|good morning/.test(n)) primary = "Baksida lår (hamstrings)";
  if (/sumo/.test(n)) primary = "Insida lår & rumpa";
  if (/front ?squat|frontböj|goblet/.test(n)) primary = "Framsida lår (quads)";
  if (/hyperext|ryggres|superman/.test(n)) primary = "Ländrygg & rumpa";
  if (/sidoplanka|sneda|rysk|russian|vedhugg|woodchop/.test(n)) primary = "Sneda magmuskler";
  if (/sittande tå|seated calf/.test(n)) primary = "Djupa vadmuskeln (soleus)";
  if (/över huvudet|overhead|fransk/.test(n) && pat === "triceps")
    primary = "Triceps (långa huvudet)";
  if (/chins|underhand/.test(n) && (pat === "vpull" || pat === "row"))
    primary = "Latissimus & biceps";
  if (/bred|wide/.test(n) && pat === "vpull") primary = "Latissimus (bredd)";
  const cue = CUES.find(([re]) => re.test(n));
  if (cue?.[2]) primary = cue[2];
  return { gear, cable: c, incline, decline, machine, primary };
}

/** Where the cable leaves the pulley: the scene's own point, else the tower's high, low or middle pulley. */
export function cableAnchor(sc: Pick<Scene, "cableAt">, su: Pick<Setup, "cable">): P | null {
  if (!su.cable) return null;
  const y0 = su.cable === "high" ? 8 : su.cable === "low" ? 86 : 45;
  return sc.cableAt ?? [88, y0];
}

export function patternFor(ex: Pick<ExercisePreset, "name" | "muscle">): Pattern {
  const n = ex.name.toLowerCase();
  for (const [re, p] of RULES) if (re.test(n)) return p;
  const m: Record<string, Pattern> = {
    bröst: "bench",
    axlar: "ohp",
    rygg: "row",
    armar: "curl",
    ben: "squat",
    rumpa: "bridge",
    bål: "core",
  };
  return m[ex.muscle] ?? "cardio";
}

/** Primär muskel som visas under figuren. */
export const PRIMARY: Record<Pattern, string> = {
  squat: "Framsida lår & rumpa",
  lunge: "Framsida lår & rumpa",
  hinge: "Baksida lår, rumpa & ländrygg",
  bench: "Bröst & triceps",
  fly: "Bröst",
  pushup: "Bröst & triceps",
  ohp: "Axlar",
  lateral: "Sidodelta (axlar)",
  front: "Främre delta (axlar)",
  shrug: "Kappmuskel (trapezius)",
  vpull: "Latissimus & biceps",
  row: "Övre rygg & latissimus",
  curl: "Biceps",
  triceps: "Triceps",
  kickback: "Triceps",
  dips: "Triceps & bröst",
  core: "Raka magmuskeln",
  plank: "Hela bålen",
  rollout: "Raka magmuskeln",
  legraise: "Nedre mage & höftböjare",
  hang: "Nedre mage",
  climber: "Bål & höftböjare",
  bridge: "Rumpa",
  hipthrust: "Rumpa",
  glute: "Rumpa",
  calf: "Vader",
  legext: "Framsida lår",
  legcurl: "Baksida lår",
  sled: "Framsida lår & rumpa",
  cardio: "Ben & kondition",
  crossover: "Bröst (inre & nedre)",
  seatedrow: "Mellersta rygg & latissimus",
  facepull: "Bakre delta & rotatorkuff",
  legpress: "Framsida lår & rumpa",
  pecdeck: "Bröst",
  machinepress: "Bröst & triceps",
  cablepress: "Bröst & triceps",
  pallof: "Djupa bålen (antirotation)",
  chop: "Sneda magmuskler",
  straightarm: "Latissimus (raka armar)",
  ergrow: "Rygg, ben & kondition",
  superman: "Ländrygg & rumpa",
  hyperext: "Ländrygg & rumpa",
  revpecdeck: "Bakre delta & övre rygg",
  revfly: "Bakre delta & övre rygg",
  reardelt: "Bakre delta & övre rygg",
  wallsit: "Framsida lår",
  sidelunge: "Lår (insida) & rumpa",
  benchdip: "Triceps",
  skullcrusher: "Triceps (långa huvudet)",
  overheadtri: "Triceps (långa huvudet)",
  pullover: "Latissimus & bröst",
  twist: "Sneda magmuskler",
  birddog: "Djupa bålen & ländrygg",
  deadbug: "Djupa bålen",
  sidebend: "Sneda magmuskler",
  kneelcrunch: "Raka magmuskeln",
  machinecrunch: "Raka magmuskeln",
  march: "Bål & höftböjare",
  latstep: "Sätesmuskel (gluteus medius)",
  quadkick: "Rumpa",
  revhyper: "Rumpa & ländrygg",
  sidelie: "Sätesmuskel (gluteus medius)",
  abduct: "Höftens ut-/insida",
  cableabd: "Sätesmuskel (gluteus medius)",
  burpee: "Helkropp & kondition",
  jack: "Kondition",
  bike: "Framsida lår & kondition",
  jump: "Framsida lår & rumpa (explosivitet)",
  ropes: "Axlar, armar & kondition",
  punch: "Axlar & bål",
  invrow: "Övre rygg & biceps",
  uprightrow: "Sidodelta & trapezius",
  nordic: "Baksida lår (hamstrings)",
  seatedlegcurl: "Baksida lår",
  standlegcurl: "Baksida lår",
  ballcurl: "Baksida lår & rumpa",
  seatedcalf: "Djupa vadmuskeln (soleus)",
  handstand: "Axlar & triceps",
  pike: "Axlar & triceps",
  floorpress: "Bröst & triceps",
  floorfly: "Bröst",
  sealrow: "Övre rygg & latissimus",
  spidercurl: "Biceps (korta huvudet)",
  renegade: "Rygg & bål",
  svend: "Inre bröst",
  pistol: "Framsida lår & rumpa",
  conccurl: "Biceps",
  hollow: "Raka magmuskeln",
  lsit: "Bål & höftböjare",
  extrot: "Rotatorkuff (infraspinatus)",
  crab: "Triceps, axlar & bål",
  getup: "Helkropp & axelstabilitet",
};

/** Övningsspecifika kroppsställningar för varianter som rör sig annorlunda än sin grundrörelse. */
const seatedPull: Pick<Pose, "head" | "sh" | "hip" | "kn" | "ft"> = {
  head: [50, 26],
  sh: [50, 37],
  hip: [48, 62],
  kn: [66, 62],
  ft: [68, 86],
};
export const VARIANTS: [RegExp, string, Partial<Scene>][] = [
  [/multihip/, "multihip", { hipLever: true }],
  // ── Reverse flyes with dumbbells, from the side: bent over (or with the chest on the bench) the
  // arms hang, then lift out to the sides, towards the viewer, so they look short at the top. ──
  [
    /omvänd flyes på bänk/,
    "benchrevfly",
    {
      chest: "down",
      bench: "high",
      view: "side",
      work: ["upper"],
      depth: ["el", "ha", "el2", "ha2"],
      labels: ["Bröstet mot bänken, armarna hänger", "Lyft ut åt sidorna, armbågar mjuka"],
      a: full({
        head: [81, 52],
        sh: [73, 57],
        hip: [45, 60],
        kn: [37, 76],
        ft: [25, 91],
        el: [73.5, 70],
        ha: [73, 83],
      }),
      b: full({
        head: [81, 52],
        sh: [73, 57],
        hip: [45, 60],
        kn: [37, 76],
        ft: [25, 91],
        el: [74, 61.5],
        ha: [75, 66],
      }),
    },
  ],
  [
    /^omvänd flyes$/,
    "bentrevfly",
    {
      chest: "down",
      view: "side",
      work: ["upper"],
      depth: ["el", "ha", "el2", "ha2"],
      a: full({ ...bentOver, el: [64.5, 54], ha: [64, 67] }),
      b: full({ ...bentOver, el: [65, 45.5], ha: [66, 50] }),
    },
  ],
  // ── Sideways movements, seen from the front: the skater's bound from leg to leg, and the step
  // up onto a box beside the body. ──
  [
    /skridskohopp|skater/,
    "skater",
    {
      view: "front",
      work: ["thigh"],
      labels: ["Landa på ena benet, det andra bakom", "Hoppa i sidled till andra benet"],
      a: F({
        head: [33, 18],
        sh: [34, 30],
        hip: [36, 58],
        kn: [43, 72],
        ft: [45, 81],
        kn2: [33, 74],
        ft2: [30, 91],
        el: [39, 43],
        ha: [33, 52],
        el2: [26, 40],
        ha2: [20, 48],
      }),
      mid: F({
        head: [50, 10],
        sh: [50, 22],
        hip: [50, 50],
        kn: [54.5, 66],
        ft: [56, 82],
        kn2: [45.5, 66],
        ft2: [44, 82],
        el: [57, 36],
        ha: [60, 48],
        el2: [43, 36],
        ha2: [40, 48],
      }),
      b: F({
        head: [67, 18],
        sh: [66, 30],
        hip: [64, 58],
        kn: [67, 74],
        ft: [70, 91],
        kn2: [57, 72],
        ft2: [55, 81],
        el: [74, 40],
        ha: [80, 48],
        el2: [61, 43],
        ha2: [67, 52],
      }),
    },
  ],
  [
    /laterala step-?ups?/,
    "lateralstep",
    {
      view: "front",
      box: [56, 81, 26],
      labels: ["Stå bredvid lådan, ena foten uppe", "Kliv upp i sidled, sträck benet"],
      a: F({
        head: [50, 18],
        sh: [50, 30],
        hip: [50, 58],
        kn: [60, 67],
        ft: [62, 81],
        kn2: [44, 74.5],
        ft2: [43, 91],
        el: [57, 44],
        ha: [58, 58],
        el2: [43, 44],
        ha2: [42, 58],
      }),
      b: F({
        head: [57.4, 6],
        sh: [57.4, 18],
        hip: [57.4, 46],
        kn: [62, 63.5],
        ft: [62, 81],
        kn2: [51.5, 63],
        ft2: [50.5, 78],
        el: [64.4, 32],
        ha: [65.4, 46],
        el2: [50.4, 32],
        ha2: [49.4, 46],
      }),
    },
  ],
  // ── Rotationsmaskin: seated in the machine (from the front), the hands on the handles in front
  // of the chest turn from one side to the other. ──
  [
    /rotationsmaskin/,
    "rotarytorso",
    {
      view: "front",
      bench: "seat",
      mat: false,
      work: ["torso"],
      labels: ["Sitt rak, händerna på handtagen", "Vrid överkroppen åt sidan"],
      a: F({
        head: [42.5, 18],
        sh: [41, 30],
        hip: [41, 58],
        kn: [46, 64],
        ft: [47, 90],
        kn2: [36, 64],
        ft2: [35, 90],
        el: [49, 42],
        ha: [52, 44],
        el2: [37, 43],
        ha2: [46, 45],
      }),
      b: F({
        head: [39.5, 18],
        sh: [41, 30],
        hip: [41, 58],
        kn: [46, 64],
        ft: [47, 90],
        kn2: [36, 64],
        ft2: [35, 90],
        el: [45, 43],
        ha: [36, 45],
        el2: [33, 42],
        ha2: [30, 44],
      }),
    },
  ],
  // ── Planks that move: a hand to the opposite shoulder, a straight leg up, the feet hopping. ──
  [
    /planka med axeltryck/,
    "shouldertap",
    {
      chest: "down",
      labels: ["Rak planka på händerna", "Lyft handen till motsatt axel"],
      a: highPlank,
      b: { ...highPlank, el: [62.2, 75.4], ha: [74, 70] },
    },
  ],
  [
    /planka med benlyft/,
    "plankleg",
    {
      chest: "down",
      labels: ["Planka på underarmarna", "Lyft ena benet rakt bakåt"],
      a: forearmPlank,
      b: { ...forearmPlank, kn: [28.3, 74.9], ft: [10.5, 71.7] },
    },
  ],
  // Seen from the side the feet only hop: apart, the legs point partly towards the viewer and
  // look a little shorter.
  [
    /plankjack|plank jack/,
    "plankjack",
    {
      chest: "down",
      labels: ["Raka armar, fötterna ihop", "Hoppa isär med fötterna"],
      a: highPlank,
      mid: full({ ...highPlank, kn: [30.4, 77], ft: [15.1, 82.3] }),
      b: full({ ...highPlank, kn: [32.6, 79.8], ft: [19.5, 88] }),
    },
  ],
  // ── On the back: the whole V-up, the reverse crunch's curl and the full sit-up. ──
  [
    /v-ups?/,
    "vup",
    {
      chest: "up",
      mat: true,
      work: ["torso"],
      labels: ["Ligg raklång, armarna bakåt", "Lyft armar och ben till ett V"],
      // The arms swing up over the head, not down through the floor.
      turn: { el: 1, ha: 1, el2: 1, ha2: 1 },
      a: full({
        head: [20, 84],
        sh: [30, 86],
        hip: [56, 88],
        kn: [72, 88],
        ft: [88, 89],
        el: [17.5, 86.5],
        ha: [5, 87],
      }),
      b: full({
        head: [33.4, 57.7],
        sh: [39.3, 66.1],
        hip: [56, 86],
        kn: [66.3, 73.7],
        ft: [76.6, 61.5],
        el: [51.3, 69.5],
        ha: [63.4, 72.9],
      }),
    },
  ],
  [
    /omvända crunch|reverse crunch/,
    "revcrunch",
    {
      chest: "up",
      mat: true,
      work: ["torso"],
      labels: ["Knäna böjda över höften", "Rulla upp höften mot bröstet"],
      a: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [54, 72],
        ft: [70, 72],
        el: [36, 90],
        ha: [46, 90],
      }),
      b: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [51.3, 80.2],
        kn: [40, 68.9],
        ft: [51.3, 57.6],
        el: [36, 90],
        ha: [46, 90],
      }),
    },
  ],
  [
    /sit-?ups/,
    "situp",
    {
      chest: "up",
      mat: true,
      work: ["torso"],
      labels: ["Ligg ner, fötterna i golvet", "Rulla hela vägen upp till sittande"],
      a: full({
        head: [17, 83],
        sh: [27, 85],
        hip: [55, 87],
        kn: [70, 70],
        ft: [84, 90],
        el: [40, 86.5],
        ha: [53, 88],
      }),
      b: full({
        head: [62.5, 49.4],
        sh: [59.9, 59.3],
        hip: [55, 87],
        kn: [70, 70],
        ft: [84, 90],
        el: [72.1, 63.7],
        ha: [84.9, 66],
      }),
    },
  ],
  // ── Hanging: straight legs up to hip height (the knee raise is the hang pattern). Straight
  // legs do not fit hanging straight down above the floor, so they start a little forward. ──
  [
    /hängande benlyft/,
    "hanglegs",
    {
      labels: ["Häng still, raka ben", "Lyft raka ben till höfthöjd"],
      a: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [57.2, 72.4],
        ft: [64.4, 87.8],
        el: [51, 19],
        ha: [50, 7],
      }),
      b: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [66.9, 58.5],
        ft: [83.9, 60],
        el: [51, 19],
        ha: [50, 7],
      }),
    },
  ],
  // ── Fire hydrants: the bent knee lifts out to the side, towards the viewer, so the thigh looks
  // short and the knee and foot rise together. ──
  [
    /fire hydrant/,
    "hydrant",
    {
      chest: "down",
      labels: ["På alla fyra, knät böjt", "Lyft knät ut åt sidan"],
      depth: ["kn", "ft"],
      b: full({
        head: [74, 66],
        sh: [66, 71],
        hip: [42, 71],
        kn: [43, 78],
        ft: [23, 79],
        kn2: [41, 90],
        ft2: [21, 91],
        el: [66, 81],
        ha: [66, 91],
      }),
    },
  ],
  // ── Hopprep: seen from the front, small hops on the balls of the feet; the rope goes over the
  // head and under the feet (Scene.jumpRope). Double unders jump higher. ──
  [
    /dubbla hopprep/,
    "doubleunder",
    {
      view: "front",
      jumpRope: true,
      work: ["shin"],
      labels: ["Repet över huvudet", "Hoppa högt, repet passerar två gånger"],
      a: F({
        kn: [54.5, 73],
        ft: [54, 91],
        kn2: [45.5, 73],
        ft2: [46, 91],
        el: [57, 41],
        ha: [63, 54],
        el2: [43, 41],
        ha2: [37, 54],
      }),
      b: F({
        head: [50, 7.5],
        sh: [50, 19.5],
        hip: [50, 47.5],
        kn: [54.5, 65.5],
        ft: [54, 83.5],
        kn2: [45.5, 65.5],
        ft2: [46, 83.5],
        el: [57, 33.5],
        ha: [63, 46.5],
        el2: [43, 33.5],
        ha2: [37, 46.5],
      }),
    },
  ],
  [
    /hopprep/,
    "jumprope",
    {
      view: "front",
      jumpRope: true,
      work: ["shin"],
      labels: ["Repet över huvudet", "Hoppa lätt, repet under fötterna"],
      a: F({
        kn: [54.5, 73],
        ft: [54, 91],
        kn2: [45.5, 73],
        ft2: [46, 91],
        el: [57, 41],
        ha: [63, 54],
        el2: [43, 41],
        ha2: [37, 54],
      }),
      b: F({
        head: [50, 10],
        sh: [50, 22],
        hip: [50, 50],
        kn: [54.5, 68],
        ft: [54, 86],
        kn2: [45.5, 68],
        ft2: [46, 86],
        el: [57, 36],
        ha: [63, 49],
        el2: [43, 36],
        ha2: [37, 49],
      }),
    },
  ],
  // ── Stavgång: a walking stride, the arm opposite the front leg forward, a pole in each hand
  // planted behind it (Scene.poles). ──
  [
    /stavgång/,
    "nordicwalk",
    {
      view: "side",
      poles: true,
      a: {
        head: [53.7, 17.6],
        sh: [52, 29.5],
        hip: [50, 57.5],
        kn: [58.6, 73.3],
        ft: [62, 91],
        kn2: [46.6, 75.2],
        ft2: [38, 91],
        el: [43.2, 40.4],
        ha: [40, 54],
        el2: [55, 43.2],
        ha2: [65, 53],
      },
      b: {
        head: [53.7, 17.6],
        sh: [52, 29.5],
        hip: [50, 57.5],
        kn: [46.6, 75.2],
        ft: [38, 91],
        kn2: [58.6, 73.3],
        ft2: [62, 91],
        el: [55, 43.2],
        ha: [65, 53],
        el2: [43.2, 40.4],
        ha2: [40, 54],
      },
    },
  ],
  // ── Wall balls: a deep squat with the ball at the chest, then up and throw it high against the
  // wall in front. ──
  [
    /wall ball/,
    "wallball",
    {
      wall: 90,
      work: ["thigh", "upper"],
      labels: ["Djup böj, bollen vid bröstet", "Res dig och kasta bollen högt på väggen"],
      a: full({
        head: [57.7, 33.5],
        sh: [52.1, 44.1],
        hip: [36, 67],
        kn: [52.9, 73.2],
        ft: [50, 91],
        el: [52.3, 58.1],
        ha: [62.1, 48.1],
      }),
      b: S({ el: [57.2, 15], ha: [68.4, 6.6] }),
    },
  ],
  // ── Burpee box jump: down to the push-up position in front of the box, feet in, and jump up
  // onto it. ──
  [
    /burpee box jump/,
    "burpeebox",
    {
      chest: "down",
      box: [74, 80, 18],
      labels: ["Ner i armhävningsläge", "Hoppa upp på lådan"],
      a: full({
        head: [79, 60],
        sh: [70, 65],
        hip: [45, 72],
        kn: [31, 80],
        ft: [16, 88],
        el: [70, 78],
        ha: [70, 91],
      }),
      mid: full({
        head: [77.3, 42.8],
        sh: [67.8, 50.2],
        hip: [48, 70],
        kn: [65.7, 73.4],
        ft: [62, 91],
        el: [53.8, 50.9],
        ha: [49, 64],
      }),
      b: full({
        head: [84, 12],
        sh: [81.9, 23.8],
        hip: [78, 51.5],
        kn: [91, 63.9],
        ft: [83, 80],
        el: [78, 37.2],
        ha: [88, 47],
      }),
    },
  ],
  // ── Clamshells: sidoliggande med böjda knän; fötterna hålls ihop och övre knät öppnas uppåt.
  // The knees bend towards the viewer, drawn down towards the floor with the feet back behind. ──
  [
    /clamshell/,
    "clamshell",
    {
      view: "front",
      labels: ["Ligg på sidan, knäna böjda", "Öppna övre knät, fötterna ihop"],
      a: {
        head: [80, 79],
        sh: [70, 83],
        hip: [46, 85],
        kn: [37, 89.5],
        ft: [24, 84],
        kn2: [37, 91],
        ft2: [24, 85.5],
        el: [76, 89.5],
        ha: [84, 84],
        el2: [56, 79],
        ha2: [47, 80],
      },
      b: {
        head: [80, 79],
        sh: [70, 83],
        hip: [46, 85],
        kn: [36, 74],
        ft: [24, 84],
        kn2: [37, 91],
        ft2: [24, 85.5],
        el: [76, 89.5],
        ha: [84, 84],
        el2: [56, 79],
        ha2: [47, 80],
      },
    },
  ],
  // ── Step-ups: främre foten på lådan, kroppen kliver upp och står på den ──
  [
    /bänksteg|step-?up/,
    "stepup",
    {
      view: "side",
      box: [55, 81, 26],
      labels: ["Ena foten på lådan", "Kliv upp, sträck höften"],
      a: full({
        head: [52, 17],
        sh: [51, 29],
        hip: [48, 57],
        kn: [65, 63],
        ft: [64, 81],
        kn2: [51.6, 74.7],
        ft2: [44, 91],
        el: [53, 43],
        ha: [54, 57],
      }),
      b: full({
        head: [63, 5],
        sh: [63, 17],
        hip: [63, 45],
        kn: [64, 63],
        ft: [64, 81],
        kn2: [63.5, 63],
        ft2: [62, 81],
        el: [65, 31],
        ha: [66, 45],
      }),
    },
  ],
  // ── Boxjumps: från knäböj upp på lådan ──
  [
    /^box ?jumps?$/,
    "boxjump",
    {
      box: [62, 81, 24],
      labels: ["Sitt ner och ladda", "Hoppa upp, landa mjukt på lådan"],
      b: S({
        head: [68, 5],
        sh: [68, 17],
        hip: [68, 45],
        kn: [69, 63],
        ft: [68, 81],
        el: [70, 31],
        ha: [71, 45],
      }),
    },
  ],
  // ── Bulgariska utfall: bakre foten på bänken, fötterna står kvar och kroppen sänks rakt ner ──
  [
    /bulgar/,
    "bulgarian",
    {
      view: "side",
      box: [14, 70, 22],
      labels: ["Bakre foten på bänken", "Sänk rakt ner"],
      a: full({
        head: [52, 17],
        sh: [51, 29],
        hip: [50, 57],
        kn: [57, 73.6],
        ft: [61.5, 91],
        kn2: [45.5, 74.4],
        ft2: [28, 70],
        el: [53, 43],
        ha: [54, 57],
      }),
      b: full({
        head: [48, 30],
        sh: [47, 42],
        hip: [46, 70],
        kn: [63.7, 73.1],
        ft: [61.5, 91],
        kn2: [37, 85.6],
        ft2: [28, 70],
        el: [49, 56],
        ha: [50, 70],
      }),
    },
  ],
  // ── Statiska utfall: delad fotställning, fötterna står kvar och bakre knät sänks mot golvet ──
  [
    /statisk utfall|utfallssteg på stället/,
    "splitsquat",
    {
      view: "side",
      labels: ["Delad fotställning, fötterna kvar", "Sänk bakre knät mot golvet"],
      a: full({
        head: [47, 20],
        sh: [47, 32],
        hip: [47, 60],
        kn: [58.5, 73.9],
        ft: [64, 91],
        kn2: [41.5, 77.1],
        ft2: [30, 91],
        el: [48, 46],
        ha: [49, 60],
      }),
      b: full({
        head: [47, 30],
        sh: [47, 42],
        hip: [47, 70],
        kn: [64.8, 73],
        ft: [64, 91],
        kn2: [47.8, 88],
        ft2: [30, 91],
        el: [48, 56],
        ha: [49, 70],
      }),
    },
  ],
  // ── Bakåtutfall: främre foten står kvar, den bakre kliver bakåt ──
  [
    /bakåtutfall/,
    "revlunge",
    {
      view: "side",
      labels: ["Stå upp", "Kliv bakåt och sänk"],
      b: full({
        head: [34, 30],
        sh: [34, 42],
        hip: [32, 68],
        kn: [48, 72],
        ft: [50, 91],
        kn2: [22, 86],
        ft2: [10, 91],
        el: [34, 56],
        ha: [35, 70],
      }),
    },
  ],
  // ── Nedåtlutande armhävningar: fötterna på bänken, kroppen lutar ner mot händerna ──
  [
    /nedåtlutande armhävningar/,
    "declinepush",
    {
      chest: "down",
      box: [2, 72, 22],
      a: full({
        head: [79.6, 61.4],
        sh: [70, 65],
        hip: [44.2, 68.1],
        kn: [28.2, 70],
        ft: [11, 72],
        el: [70, 78],
        ha: [70, 91],
      }),
      b: full({
        head: [80.2, 79],
        sh: [70, 80],
        hip: [44.2, 76.5],
        kn: [28.3, 74.4],
        ft: [11, 72],
        el: [58.2, 85.5],
        ha: [70, 91],
      }),
    },
  ],
  // ── Lutande armhävningar: händerna på bänken, kroppen vrids kring fötterna ──
  [
    /lutande armhävningar/,
    "inclinepush",
    {
      chest: "down",
      box: [60, 72, 24],
      a: full({
        head: [74.4, 36.2],
        sh: [69.5, 45.2],
        hip: [52.1, 64.5],
        kn: [42, 77.2],
        ft: [30, 89],
        el: [70.8, 58.6],
        ha: [72, 72],
      }),
      b: full({
        head: [88.6, 52.4],
        sh: [81.1, 59.5],
        hip: [58.6, 72.5],
        kn: [45.1, 81.4],
        ft: [30, 89],
        el: [68.1, 59.6],
        ha: [72, 72],
      }),
    },
  ],
  // ── Ringrodd med fötterna upp: som ringrodd, vriden kring ringarna så att fötterna vilar på en låda ──
  [
    /ringrodd med fötterna upp/,
    "invrowfeetup",
    {
      chest: "up",
      box: [80, 74, 16],
      a: full({
        head: [12.3, 73.6],
        sh: [22.3, 73.5],
        hip: [52.3, 73],
        kn: [70.3, 71.5],
        ft: [87.4, 72.5],
        el: [28.8, 61],
        ha: [34, 48],
      }),
      b: full({
        head: [17.2, 46.1],
        sh: [26.5, 49.6],
        hip: [54.6, 60.2],
        kn: [71.9, 65.4],
        ft: [87.4, 72.5],
        el: [33, 61.9],
        ha: [34, 48],
      }),
    },
  ],
  // ── Negativa chins: börjar uppe och sänker kroppen, chins baklänges ──
  [/negativa chins/, "negchins", { a: SCENES.vpull.b, b: SCENES.vpull.a }],
  // ── Waiters walk: vikten rakt upp med låst arm medan benen går ──
  [
    /waiters walk/,
    "waiters",
    {
      view: "side",
      work: ["upper", "torso"],
      a: S({ kn: [58, 72], ft: [60, 91], kn2: [44, 73], ft2: [40, 91], el: [54, 13], ha: [52, 1] }),
      b: S({ kn: [44, 73], ft: [40, 91], kn2: [58, 72], ft2: [60, 91], el: [54, 13], ha: [52, 1] }),
    },
  ],
  // ── Good mornings: stången ligger på övre ryggen, händerna vid axlarna ──
  [
    /good morning/,
    "goodmorning",
    {
      chest: "down",
      labels: ["Stången på ryggen, fäll fram", "Res dig, höften fram"],
      a: full({
        head: [72, 40],
        sh: [65, 45],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [55.1, 47.8],
        ha: [63.5, 42.6],
      }),
      b: S({ el: [42, 32], ha: [49, 25], el2: [40, 32], ha2: [47, 25] }),
    },
  ],
  // ── Armhävningar på knä: kroppen vrids kring knäna, som ligger kvar i golvet ──
  [
    /armhävningar på knä/,
    "kneepush",
    {
      chest: "down",
      a: full({
        head: [74.7, 60],
        sh: [65.7, 65],
        hip: [47.8, 76.6],
        kn: [30, 89],
        ft: [20, 76],
        el: [66.9, 78],
        ha: [68, 91],
      }),
      b: full({
        head: [82.3, 78],
        sh: [72.3, 81],
        hip: [46.7, 85.8],
        kn: [30, 89],
        ft: [20, 76],
        el: [60, 82],
        ha: [68, 91],
      }),
    },
  ],
  // ── Kneeling press: på knä, överkroppen upprätt, pressen som stående ──
  [
    /kneeling press/,
    "kneelpress",
    {
      a: S({
        head: [50, 31],
        sh: [50, 43],
        hip: [50, 71],
        kn: [51, 89],
        ft: [33, 90],
        el: [60, 50],
        ha: [57, 38],
      }),
      b: S({
        head: [50, 31],
        sh: [50, 43],
        hip: [50, 71],
        kn: [51, 89],
        ft: [33, 90],
        el: [54, 29],
        ha: [52, 17],
      }),
    },
  ],
  // ── Sving: höften skjuter fram vikten till brösthöjd med raka armar, inget marklyft ──
  [
    /sving|swing/,
    "swing",
    {
      chest: "down",
      work: ["torso", "thigh"],
      labels: ["Vikten mellan benen, rak rygg", "Höften fram, vikten till brösthöjd"],
      a: full({
        head: [70, 38],
        sh: [63, 43],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [56, 56],
        ha: [48, 66],
      }),
      b: S({ el: [62, 33], ha: [74, 34] }),
    },
  ],
  // ── Omvända flyes med band: stående, bandet dras isär mellan händerna ──
  [
    /omvända? flyes med band/,
    "bandpullapart",
    {
      bandBetween: true,
      depth: ["el", "ha", "el2", "ha2"],
      work: ["upper"],
      labels: ["Armarna raka framför bröstet", "Dra isär till T, skulderbladen ihop"],
      a: F({ el: [57, 33], ha: [58, 32], el2: [43, 33], ha2: [42, 32] }),
      b: F({ el: [66, 29], ha: [80, 29], el2: [34, 29], ha2: [20, 29] }),
    },
  ],
  // ── Precisionsvarianter: övningar som rör sig annorlunda än sin grundrörelse ──
  // Moderna kabelövningar – framifrån eller från sidan med exakt trissposition.
  [
    /katana/,
    "katana",
    {
      cableAt: [10, 72],
      work: ["upper"],
      labels: ["Handen vid motsatt öra, armbågen högt", "Sträck armen diagonalt upp och ut"],
      a: F({ el: [59, 15], ha: [45, 21] }),
      b: F({ el: [63, 11], ha: [72, 0] }),
    },
  ],
  [
    /bayesian/,
    "bayesian",
    {
      cableAt: [10, 66],
      work: ["upper", "fore"],
      labels: ["Armen bakom kroppen, full stretch", "Curla upp, armbågen stannar bak"],
      a: S({
        kn2: [44, 74],
        ft2: [36, 91],
        el: [44, 42],
        ha: [37, 55],
        el2: [50, 41],
        ha2: [51, 55],
      }),
      b: S({
        kn2: [44, 74],
        ft2: [36, 91],
        el: [45, 42],
        ha: [53, 31],
        el2: [50, 41],
        ha2: [51, 55],
      }),
    },
  ],
  [
    /sidolyft i kabel bakom ryggen/,
    "btblateral",
    {
      cableAt: [10, 86],
      labels: ["Handtaget vid höften, vajern bakom ryggen", "Lyft ut till axelhöjd"],
      a: F({ el: [56, 42], ha: [55, 56] }),
      b: F({ el: [64, 30], ha: [76, 29] }),
    },
  ],
  [
    /y-lyft i kabel/,
    "cableylift",
    {
      dualCable: true,
      cross: true,
      cableAt: [92, 86],
      labels: ["Korsade handtag framför höften", "Lyft i ett Y snett uppåt"],
      a: F({ el: [53, 44], ha: [45, 58], el2: [47, 44], ha2: [55, 58] }),
      b: F({ el: [60, 22], ha: [68, 8], el2: [40, 22], ha2: [32, 8] }),
    },
  ],
  [
    /cuff fly/,
    "cuffly",
    {
      dualCable: true,
      cross: true,
      cableAt: [92, 30],
      depth: ["el", "ha", "el2", "ha2"],
      labels: [
        "Manschetter på handlederna, armarna korsade",
        "Dra isär till T, leda med armbågarna",
      ],
      a: F({ el: [56, 29], ha: [44, 34], el2: [44, 29], ha2: [56, 34] }),
      b: F({ el: [66, 27], ha: [80, 32], el2: [34, 27], ha2: [20, 32] }),
    },
  ],
  [
    /kryssdrag nerifrån/,
    "crossoverlow",
    {
      labels: ["Handtagen nere vid sidorna, lätt böj", "För upp och ihop framför bröstet"],
      a: F({ el: [61, 43], ha: [70, 58], el2: [39, 43], ha2: [30, 58] }),
      // Halfway the hands are still apart and rising, so they meet at the chest, not at the belly.
      mid: F({ el: [61, 38], ha: [61, 45], el2: [39, 38], ha2: [39, 45] }),
      b: F({ el: [58, 37], ha: [53, 30], el2: [42, 37], ha2: [47, 30] }),
    },
  ],
  [
    /vedhuggare nerifrån/,
    "choplow",
    {
      cableAt: [10, 86],
      // The arms sweep across the front of the body, towards the viewer and back.
      depth: ["el", "ha", "el2", "ha2"],
      labels: ["Händerna nere vid trissan, vrid i höften", "Dra diagonalt upp över motsatt axel"],
      a: F({
        head: [46, 17],
        sh: [48, 28],
        kn: [55, 72],
        kn2: [44, 72],
        el: [40, 46],
        ha: [30, 60],
        el2: [42, 48],
        ha2: [32, 62],
      }),
      mid: F({ el: [52, 38], ha: [54, 46], el2: [50, 39], ha2: [52, 47] }),
      b: F({
        head: [53, 15],
        sh: [51, 27],
        el: [62, 20],
        ha: [72, 10],
        el2: [60, 22],
        ha2: [70, 12],
      }),
    },
  ],
  [
    /omvända wrist curls|wrist curls/,
    "wrist",
    {
      bench: "seat",
      work: ["fore"],
      labels: ["Underarmen vilar på låret", "Rulla vikten upp med handleden"],
      a: full({ ...seatSide, el: [46, 58], ha: [58, 62] }),
      b: full({ ...seatSide, el: [46, 58], ha: [58, 54] }),
    },
  ],
  [
    /greppklämm/,
    "grip",
    {
      work: ["fore"],
      labels: ["Öppen hand", "Kläm ihop och håll"],
      a: S({ el: [54, 40], ha: [62, 41] }),
      b: S({ el: [54, 40], ha: [62, 39] }),
    },
  ],
  [
    /dragcurl/,
    "dragcurl",
    {
      labels: ["Stången mot låren", "Dra stången längs kroppen, armbågarna bak"],
      a: S({ el: [52, 42], ha: [55, 58] }),
      b: S({ el: [40, 40], ha: [54, 38] }),
    },
  ],
  [
    /sidolyft sittande/,
    "seatedlateral",
    {
      bench: "seat",
      labels: ["Sitt rakt, armarna längs sidan", "Lyft ut till axelhöjd"],
      a: F({
        head: [50, 26],
        sh: [50, 38],
        hip: [50, 62],
        kn: [56, 64],
        ft: [57, 88],
        kn2: [44, 64],
        ft2: [43, 88],
        el: [57, 52],
        ha: [58, 64],
        el2: [43, 52],
        ha2: [42, 64],
      }),
      b: F({
        head: [50, 26],
        sh: [50, 38],
        hip: [50, 62],
        kn: [56, 64],
        ft: [57, 88],
        kn2: [44, 64],
        ft2: [43, 88],
        el: [63, 40],
        ha: [75, 39],
        el2: [37, 40],
        ha2: [25, 39],
      }),
    },
  ],
  // Lying on the side along the incline bench, seen from the front: the top arm swings in an arc
  // from the hip to straight out from the body, in the picture's plane.
  [
    /lutande sidolyft/,
    "inclinelateral",
    {
      view: "front",
      bench: "high",
      labels: ["Ligg på sidan mot lutande bänk", "Lyft armen ut i en båge"],
      a: F({
        head: [29.8, 32.6],
        sh: [39.4, 39.8],
        hip: [61.8, 56.6],
        kn: [72, 70],
        ft: [78, 89],
        kn2: [69, 73],
        ft2: [72, 90],
        el: [55, 42.7],
        ha: [65.4, 50.5],
        el2: [30.2, 50.1],
        ha2: [28.2, 40.1],
      }),
      b: F({
        head: [29.8, 32.6],
        sh: [39.4, 39.8],
        hip: [61.8, 56.6],
        kn: [72, 70],
        ft: [78, 89],
        kn2: [69, 73],
        ft2: [72, 90],
        el: [52.4, 24.5],
        ha: [60.2, 14.1],
        el2: [30.2, 50.1],
        ha2: [28.2, 40.1],
      }),
    },
  ],
  [
    /y-lyft/,
    "ylift",
    {
      labels: ["Armarna nere framför låren", "Lyft i ett Y ovanför huvudet"],
      a: F({}),
      b: F({ el: [60, 22], ha: [68, 8], el2: [40, 22], ha2: [32, 8] }),
    },
  ],
  [
    /bradford/,
    "bradford",
    {
      // The elbows point out to the sides as the bar passes over the head.
      depth: ["el", "ha", "el2", "ha2"],
      labels: ["Stången precis ovanför huvudet", "Sänk bakom nacken, pressa upp och fram"],
      a: S({ el: [54, 13], ha: [52, 1] }),
      b: S({ el: [40, 30], ha: [44, 22] }),
    },
  ],
  [
    /kroksrodd/,
    "chestrow",
    {
      chest: "down",
      bench: "high",
      labels: ["Bröstet mot bänken, armarna raka", "Dra hantlarna mot höften"],
      a: full({
        head: [76, 52],
        sh: [68, 57],
        hip: [40, 60],
        kn: [32, 76],
        ft: [20, 91],
        el: [68, 70],
        ha: [68, 84],
      }),
      b: full({
        head: [76, 52],
        sh: [68, 57],
        hip: [40, 60],
        kn: [32, 76],
        ft: [20, 91],
        el: [54, 52],
        ha: [60, 62],
      }),
    },
  ],
  [
    /pendlay/,
    "pendlay",
    {
      chest: "down",
      labels: ["Stången vilar på golvet, ryggen vågrät", "Explosivt drag till nedre bröstet"],
      a: full({
        head: [74, 44],
        sh: [66, 47],
        hip: [42, 50],
        kn: [50, 72],
        ft: [47, 91],
        el: [66, 64],
        ha: [66, 82],
      }),
      b: full({
        head: [74, 44],
        sh: [66, 47],
        hip: [42, 50],
        kn: [50, 72],
        ft: [47, 91],
        el: [50, 44],
        ha: [57, 52],
      }),
    },
  ],
  [
    /döda häng|dead hang/,
    "deadhang",
    {
      bar: true,
      work: ["fore", "upper"],
      labels: ["Greppa stången, häng still", "Låt axlarna sjunka, andas lugnt"],
      // Knees a little bent with the feet back, so the hanging feet clear the floor.
      a: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [55.7, 73],
        ft: [47.7, 86],
        el: [51, 19],
        ha: [50, 7],
      }),
      b: full({
        head: [50, 22],
        sh: [50, 33],
        hip: [50, 59],
        kn: [55.7, 75],
        ft: [47.7, 88],
        el: [51, 20],
        ha: [50, 7],
      }),
    },
  ],
  [
    /skulderbladsdrag/,
    "scappull",
    {
      // Knees bent with the feet back, so the hanging feet clear the floor.
      bar: true,
      work: ["torso", "upper"],
      labels: ["Häng med raka armar", "Dra ner skulderbladen, armarna raka"],
      a: full({
        head: [50, 24],
        sh: [50, 35],
        hip: [50, 61],
        kn: [55, 77.5],
        ft: [44, 87.5],
        el: [51, 21],
        ha: [50, 7],
      }),
      b: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [51, 74],
        ft: [42, 86],
        el: [51, 19],
        ha: [50, 7],
      }),
    },
  ],
  [
    /armhävningar med klapp/,
    "clappush",
    {
      chest: "down",
      labels: ["Sänk bröstet mot golvet", "Explodera upp, klappa händerna"],
      a: full({
        head: [80, 78],
        sh: [70, 81],
        hip: [45, 84],
        kn: [31, 87],
        ft: [16, 89],
        el: [58, 80],
        ha: [70, 91],
      }),
      b: full({
        head: [79, 52],
        sh: [70, 57],
        hip: [45, 68],
        kn: [31, 79],
        ft: [16, 89],
        el: [72, 68],
        ha: [72, 80],
      }),
    },
  ],
  [
    /adduktormaskin/,
    "adduct",
    {
      labels: ["Benen isär mot dynorna", "Pressa ihop knäna"],
      a: SCENES.abduct.b,
      b: SCENES.abduct.a,
    },
  ],
  // ── Vänd benpress (pendulum squat): the pads swing on a lever round a pivot behind the back, so
  // the shoulders follow an arc and the back comes upright at the bottom (halfway on the arc). ──
  [
    /vänd benpress/,
    "pendulum",
    {
      depth: ["el", "ha", "el2", "ha2"],
      backrest: false,
      pendulum: [5, 40],
      labels: ["Ryggen mot dynan, axlarna under stöden", "Sitt ner djupt, pressa upp"],
      legpress: false,
      gearAt: "ha",
      a: full({
        head: [26.3, 23],
        sh: [31.4, 33.9],
        hip: [43.2, 59.3],
        kn: [54.4, 73.4],
        ft: [58, 91],
        el: [32.4, 38.9],
        ha: [35.4, 33.9],
      }),
      mid: full({
        head: [29.5, 28],
        sh: [32.1, 39.8],
        hip: [38.1, 67.1],
        kn: [55, 73.2],
        ft: [58, 91],
        el: [32, 44.9],
        ha: [36, 40.6],
      }),
      b: full({
        head: [31.5, 33.6],
        sh: [31.5, 45.6],
        hip: [31.5, 73.6],
        kn: [49.4, 75.2],
        ft: [58, 91],
        el: [30.3, 50.6],
        ha: [35.1, 47.3],
      }),
    },
  ],
  [
    /hack squat/,
    "hack",
    {
      // The feet stay planted: the same spot at both ends.
      // The hands hold handles out beside the shoulders: the arms point towards the viewer.
      // The body leans back 25° against the sled, which slides down its rail with the back on it.
      depth: ["el", "ha", "el2", "ha2"],
      backrest: false,
      hackSled: true,
      labels: ["Ryggen mot dynan, axlarna under stöden", "Sitt ner djupt, pressa upp"],
      legpress: false,
      gearAt: "ha",
      a: full({
        head: [26.3, 23],
        sh: [31.4, 33.9],
        hip: [43.2, 59.3],
        kn: [54.4, 73.4],
        ft: [58, 91],
        el: [32.4, 38.9],
        ha: [35.4, 33.9],
      }),
      b: full({
        head: [33.1, 37.5],
        sh: [38.2, 48.4],
        hip: [50, 73.8],
        kn: [67.9, 75.9],
        ft: [58, 91],
        el: [39.2, 53.4],
        ha: [42.2, 48.4],
      }),
    },
  ],
  [
    /tåhävningar i benpress/,
    "legpresscalf",
    {
      legpress: true,
      gearAt: "ft",
      work: ["shin"],
      labels: ["Benen raka, bara tårna på plattan", "Pressa plattan med tårna"],
      a: full({
        head: [17, 47],
        sh: [24, 56],
        hip: [38, 72],
        kn: [56, 57],
        ft: [72, 46],
        el: [30, 66],
        ha: [38, 76],
      }),
      b: full({
        head: [17, 47],
        sh: [24, 56],
        hip: [38, 72],
        kn: [56, 57],
        ft: [75, 43],
        el: [30, 66],
        ha: [38, 76],
      }),
    },
  ],
  [
    /sissy/,
    "sissy",
    {
      // The feet stay planted: the same spot at both ends.
      labels: ["Stå på tå, rak höft", "Knäna fram, luta bakåt i rak linje"],
      a: S({ el: [58, 40], ha: [66, 42] }),
      b: full({
        head: [40, 30],
        sh: [42, 42],
        hip: [46, 64],
        kn: [66, 76],
        ft: [50, 91],
        el: [50, 52],
        ha: [58, 56],
      }),
    },
  ],
  [
    /curtsy/,
    "curtsy",
    {
      labels: ["Stå höftbrett", "Kliv snett bakom, sänk i en nigning"],
      a: F({}),
      b: F({
        head: [50, 30],
        sh: [50, 42],
        hip: [50, 66],
        kn: [56, 76],
        ft: [57, 91],
        kn2: [56, 86],
        ft2: [66, 91],
        el: [57, 54],
        ha: [58, 66],
        el2: [43, 54],
        ha2: [42, 66],
      }),
    },
  ],
  [
    /copenhagen/,
    "copenhagen",
    {
      chest: "down",
      bench: "low",
      mat: false,
      work: ["thigh", "torso"],
      labels: ["Övre benet på bänken", "Lyft höften, spänn insida lår"],
      a: full({
        head: [78, 74],
        sh: [70, 80],
        hip: [46, 84],
        kn: [30, 77],
        ft: [18, 68],
        el: [70, 90],
        ha: [80, 90],
      }),
      b: full({
        head: [78, 72],
        sh: [70, 78],
        hip: [46, 76],
        kn: [30, 72],
        ft: [18, 68],
        el: [70, 90],
        ha: [80, 90],
      }),
    },
  ],
  [
    /sidoplanka/,
    "sideplank",
    {
      // Seen from the front: the body a straight line from the stacked feet to the shoulder, the
      // bottom forearm on the floor under the shoulder, the top hand on the hip.
      view: "front",
      labels: ["Underarmen under axeln", "Lyft höften i rak linje"],
      a: {
        head: [73.3, 66.4],
        sh: [64, 70],
        hip: [45, 81.4],
        kn: [28.7, 82.1],
        ft: [14.8, 86.6],
        kn2: [30.7, 87.5],
        ft2: [14, 89.6],
        el: [66.5, 89.4],
        ha: [76, 90],
        el2: [49, 63],
        ha2: [43.5, 74],
      },
      b: {
        head: [73.3, 66.4],
        sh: [64, 70],
        hip: [45, 77.4],
        kn: [29.1, 79.9],
        ft: [14.8, 86.6],
        kn2: [30.3, 85.7],
        ft2: [14, 89.6],
        el: [66.5, 89.4],
        ha: [76, 90],
        el2: [50, 61],
        ha2: [43.5, 70.5],
      },
    },
  ],
  [
    /sågplanka/,
    "sawplank",
    {
      // Toes and forearms stay put while the body rocks forward and back over them.
      chest: "down",
      labels: ["Underarmsplanka, rak kropp", "Skjut kroppen bakåt och tillbaka"],
      a: full({ ...plankBody, el: [71, 90], ha: [81, 90] }),
      b: full({
        head: [73, 70],
        sh: [64, 75],
        hip: [40, 78],
        kn: [26, 84.5],
        ft: [16, 88],
        el: [69, 90],
        ha: [81, 90],
      }),
    },
  ],
  [
    /dragon flag/,
    "dragonflag",
    {
      chest: "up",
      bench: "high",
      mat: false,
      labels: ["Rak kropp, sänk mot bänken", "Lyft hela kroppen från skuldrorna"],
      a: full({
        head: [16, 58],
        sh: [24, 59],
        hip: [48, 54],
        kn: [64, 51],
        ft: [80, 48],
        el: [18, 52],
        ha: [12, 58],
      }),
      // At the top the shoulders lift off the bench and the head stays on it, so the neck bends
      // less than the body rises.
      b: full({
        head: [18.3, 57.4],
        sh: [26, 55],
        hip: [41.8, 36.2],
        kn: [52.7, 23.2],
        ft: [63.7, 10.2],
        el: [18, 52],
        ha: [12, 58],
      }),
    },
  ],
  [
    /vindrutetorkare liggande/,
    "wiper",
    {
      chest: "up",
      labels: ["Benen rakt upp, armarna ut", "Fäll benen åt sidan, axlarna i golvet"],
      a: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [54, 72],
        ft: [56, 55],
        el: [36, 90],
        ha: [46, 90],
      }),
      b: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [62, 76],
        ft: [70, 64],
        el: [36, 90],
        ha: [46, 90],
      }),
    },
  ],
  [
    /hängande vindrutetorkare/,
    "hangwiper",
    {
      labels: ["Benen uppe i hängläge", "Pendla benen från sida till sida"],
      a: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [66, 46],
        ft: [74, 32],
        el: [51, 19],
        ha: [50, 7],
      }),
      b: full({
        head: [50, 20],
        sh: [50, 31],
        hip: [50, 57],
        kn: [60, 48],
        ft: [58, 32],
        el: [51, 19],
        ha: [50, 7],
      }),
    },
  ],
  [
    /suitcase carry|farmers walk|bondgång|waiters walk/,
    "carry",
    {
      // A stride has the knees either side of the hip, which would read as legs seen from the front.
      view: "side",
      work: ["fore", "torso"],
      labels: ["Vikten i handen, rak bål", "Gå med korta, kontrollerade steg"],
      a: S({
        kn: [58, 72],
        ft: [60, 91],
        kn2: [44, 73],
        ft2: [40, 91],
        el: [51, 42],
        ha: [52, 58],
        el2: [49, 42],
        ha2: [49, 58],
      }),
      b: S({
        kn: [44, 73],
        ft: [40, 91],
        kn2: [58, 72],
        ft2: [60, 91],
        el: [51, 42],
        ha: [52, 58],
        el2: [49, 42],
        ha2: [49, 58],
      }),
    },
  ],
  [
    /kettlebell windmill/,
    "windmill",
    {
      work: ["torso"],
      labels: ["Vikten rakt upp, blicken mot den", "Fäll höften åt sidan, armen låst"],
      a: F({ el: [57, 13], ha: [58, 1] }),
      b: F({
        head: [38, 34],
        sh: [42, 40],
        hip: [52, 56],
        el: [50, 24],
        ha: [56, 8],
        el2: [40, 58],
        ha2: [42, 74],
      }),
    },
  ],
  [
    /slam ball/,
    "slam",
    {
      chest: "down",
      ball: false,
      work: ["torso", "upper"],
      labels: ["Bollen högt över huvudet", "Slå ner bollen i golvet"],
      a: S({ el: [56.9, 14.9], ha: [47, 6.5] }),
      mid: full({
        head: [65.1, 28.2],
        sh: [59.1, 38.6],
        hip: [43, 61.5],
        kn: [55.9, 74],
        ft: [50, 91],
        el: [71.8, 44.5],
        ha: [85.3, 48.1],
      }),
      b: full({
        head: [72.5, 52],
        sh: [62.3, 58.4],
        hip: [36, 68],
        kn: [53.2, 73.3],
        ft: [50, 91],
        el: [60.2, 72.2],
        ha: [66, 85],
      }),
    },
  ],
  [
    /bear crawl/,
    "bear",
    {
      chest: "down",
      labels: ["Knäna strax över golvet", "Kryp fram, motsatt hand och fot"],
      a: full({
        head: [78, 62],
        sh: [70, 66],
        hip: [42, 66],
        kn: [50, 82],
        ft: [30, 90],
        kn2: [34, 84],
        ft2: [22, 90],
        el: [70, 78],
        ha: [72, 91],
        el2: [66, 78],
        ha2: [64, 91],
      }),
      b: full({
        head: [78, 62],
        sh: [70, 66],
        hip: [42, 66],
        kn: [34, 84],
        ft: [22, 90],
        kn2: [50, 82],
        ft2: [30, 90],
        el: [66, 78],
        ha: [64, 91],
        el2: [70, 78],
        ha2: [72, 91],
      }),
    },
  ],
  [
    /skidmaskin/,
    "skierg",
    {
      work: ["torso", "upper"],
      labels: ["Armarna högt, handtagen i händerna", "Dra ner med bål och armar"],
      a: S({ el: [60, 14], ha: [66, 6] }),
      b: full({
        head: [64, 30],
        sh: [58, 38],
        hip: [46, 60],
        kn: [56, 74],
        ft: [50, 91],
        el: [56, 58],
        ha: [50, 72],
      }),
    },
  ],
  [
    /simning/,
    "swim",
    {
      // The recovering arm comes forward over the back, not back under the body.
      turn: { el2: 1, ha2: 1 },
      chest: "down",
      pointedFeet: true,
      work: ["torso", "upper"],
      labels: ["Höger arm drar", "Vänster arm drar"],
      a: full({
        head: [78, 58],
        sh: [70, 60],
        hip: [44, 62],
        kn: [28, 62],
        ft: [14, 60],
        kn2: [28, 64],
        ft2: [14, 66],
        el: [82, 59.5],
        ha: [94, 58],
        el2: [64, 66],
        ha2: [62, 76],
      }),
      b: full({
        head: [78, 58],
        sh: [70, 60],
        hip: [44, 62],
        kn: [28, 64],
        ft: [14, 66],
        kn2: [28, 62],
        ft2: [14, 60],
        el: [64, 66],
        ha: [62, 76],
        el2: [82, 59.5],
        ha2: [94, 58],
      }),
    },
  ],
  [
    /crosstrainer/,
    "elliptical",
    {
      labels: ["Höger pedal fram", "Vänster pedal fram"],
      a: S({
        kn: [58, 66],
        ft: [60, 84],
        kn2: [46, 72],
        ft2: [38, 88],
        el: [58, 40],
        ha: [66, 34],
        el2: [46, 40],
        ha2: [56, 40],
      }),
      b: S({
        kn: [46, 72],
        ft: [38, 88],
        kn2: [58, 66],
        ft2: [60, 84],
        el: [46, 40],
        ha: [56, 40],
        el2: [58, 40],
        ha2: [66, 34],
      }),
    },
  ],
  [
    /trappsteg|stairmaster/,
    "stairs",
    {
      labels: ["Kliv upp med höger", "Kliv upp med vänster"],
      a: S({ kn: [62, 62], ft: [62, 78], kn2: [50, 73], ft2: [48, 91] }),
      b: S({ kn: [50, 73], ft: [48, 91], kn2: [62, 62], ft2: [62, 78] }),
    },
  ],
  [
    /jacob/,
    "jacob",
    {
      work: ["thigh", "upper"],
      labels: ["Greppa stegen, kliv upp", "Klättra i jämn takt"],
      a: S({
        head: [56, 17],
        sh: [54, 29],
        el: [62, 22],
        ha: [68, 14],
        el2: [60, 34],
        ha2: [66, 30],
        kn: [62, 64],
        ft: [64, 78],
        kn2: [50, 74],
        ft2: [48, 91],
      }),
      b: S({
        head: [56, 17],
        sh: [54, 29],
        el: [60, 34],
        ha: [66, 30],
        el2: [62, 22],
        ha2: [68, 14],
        kn: [50, 74],
        ft: [48, 91],
        kn2: [62, 64],
        ft2: [64, 78],
      }),
    },
  ],
  [
    /thruster/,
    "thruster",
    {
      work: ["thigh", "upper"],
      labels: ["Djup böj, vikten vid axlarna", "Res dig explosivt och pressa upp"],
      a: full({
        head: [58, 39],
        sh: [55, 50],
        hip: [35, 66],
        kn: [58, 70],
        ft: [50, 91],
        el: [64, 56],
        ha: [60, 46],
      }),
      b: S({ el: [54, 13], ha: [52, 1] }),
    },
  ],
  [
    /rensa och pressa/,
    "cleanpress",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      chest: "down",
      work: ["torso", "thigh", "upper"],
      labels: ["Stången vid smalbenen", "Vänd upp till axlarna och pressa"],
      a: full({
        head: [72, 40],
        sh: [65, 45],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [63, 62],
        ha: [61, 80],
      }),
      // Halfway the bar rests on the shoulders (rack), so the arm turns up in front, not behind.
      mid: S({ el: [60, 38], ha: [58, 26], el2: [59, 38], ha2: [57, 26] }),
      b: S({ el: [54, 13], ha: [52, 1] }),
    },
  ],
  [
    /kettlebell clean/,
    "kbclean",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      chest: "down",
      work: ["torso", "thigh"],
      labels: ["Vikten mellan benen", "Dra upp till rackläge vid bröstet"],
      a: full({
        head: [70, 38],
        sh: [63, 43],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [56, 58],
        ha: [48, 70],
      }),
      b: S({ el: [58, 38], ha: [56, 30] }),
    },
  ],
  [
    /hang clean|power clean/,
    "hangclean",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      work: ["torso", "thigh"],
      labels: ["Stången strax ovanför knäna", "Explodera upp och fånga på axlarna"],
      a: full({
        head: [68, 30],
        sh: [62, 36],
        hip: [44, 54],
        kn: [54, 72],
        ft: [50, 91],
        el: [60, 52],
        ha: [60, 64],
      }),
      b: S({ el: [62, 32], ha: [56, 26] }),
    },
  ],
  [
    /snatch/,
    "snatch",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      chest: "down",
      work: ["torso", "thigh", "upper"],
      labels: ["Vikten mellan fötterna", "Dra upp i en båge till rak arm"],
      a: full({
        head: [72, 40],
        sh: [65, 45],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [63, 62],
        ha: [61, 80],
        el2: [60, 60],
        ha2: [58, 74],
      }),
      b: S({ el: [53, 13], ha: [52, 1] }),
    },
  ],
  [
    /devil press|man makers/,
    "devil",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      chest: "down",
      work: ["torso", "thigh", "upper"],
      labels: ["Bröstet ner, händerna på hantlarna", "Hoppa in och svinga upp över huvudet"],
      a: full({
        head: [79, 62],
        sh: [70, 66],
        hip: [45, 72],
        kn: [31, 80],
        ft: [16, 88],
        el: [70, 78],
        ha: [70, 90],
      }),
      b: S({ el: [54, 13], ha: [52, 1] }),
    },
  ],
  [
    /inchworm/,
    "inchworm",
    {
      // The feet stay put while the hands walk out.
      chest: "down",
      work: ["torso", "upper"],
      labels: ["Fäll fram, händerna i golvet", "Gå ut med händerna till planka"],
      a: full({
        head: [50, 80],
        sh: [48, 72],
        hip: [40, 52],
        kn: [41, 72],
        ft: [40, 91],
        el: [48, 82],
        ha: [50, 91],
      }),
      b: full({
        head: [94, 72],
        sh: [86, 76],
        hip: [64, 82],
        kn: [52, 86],
        ft: [40, 91],
        el: [86, 84],
        ha: [86, 91],
      }),
    },
  ],
  [
    /zercher/,
    "zercher",
    {
      gearAt: "el",
      labels: ["Stången i armbågsvecken", "Sitt ner med upprätt bål"],
      a: S({ el: [58, 42], ha: [56, 34], el2: [56, 42], ha2: [54, 34] }),
      b: full({
        head: [56, 39],
        sh: [54, 50],
        hip: [35, 66],
        kn: [58, 70],
        ft: [50, 91],
        el: [62, 62],
        ha: [60, 54],
        el2: [60, 62],
        ha2: [58, 54],
      }),
    },
  ],
  [
    /boxknäböj/,
    "boxsquat",
    {
      chest: "down",
      bench: "low",
      labels: ["Stå upp", "Sitt kort på boxen, res dig"],
      b: full({
        head: [58, 39],
        sh: [55, 50],
        hip: [32, 66],
        kn: [58, 70],
        ft: [50, 91],
        el: [46, 55],
        ha: [53, 48],
        el2: [44, 55],
        ha2: [51, 48],
      }),
    },
  ],
  [
    /z-press/,
    "zpress",
    {
      labels: ["Sitt på golvet, benen raka", "Pressa rakt upp utan stöd"],
      a: full({
        head: [30, 57],
        sh: [30, 69],
        hip: [30, 90],
        kn: [50, 90],
        ft: [70, 90],
        el: [38, 74],
        ha: [36, 62],
      }),
      b: full({
        head: [30, 57],
        sh: [30, 69],
        hip: [30, 90],
        kn: [50, 90],
        ft: [70, 90],
        el: [32, 54],
        ha: [31, 42],
      }),
    },
  ],
  [
    /landmine press/,
    "landminepress",
    {
      labels: ["Stångänden vid axeln", "Pressa upp och fram"],
      a: S({ el: [58, 38], ha: [58, 28] }),
      b: S({ el: [64, 22], ha: [74, 12] }),
    },
  ],
  [
    /landmine rodd|t-bar/,
    "tbar",
    {
      chest: "down",
      labels: ["Stången mellan benen, rak rygg", "Dra handtaget mot bröstet"],
      a: full({ ...bentOver, el: [60, 58], ha: [58, 72] }),
      b: full({ ...bentOver, el: [48, 46], ha: [56, 58] }),
    },
  ],
  [
    /arnold/,
    "arnold",
    {
      labels: ["Handflatorna mot dig vid hakan", "Vrid ut och pressa upp"],
      a: S({ el: [58, 38], ha: [56, 24] }),
      b: S({ el: [54, 13], ha: [52, 1] }),
    },
  ],
  [
    /captain/,
    "captain",
    {
      bar: false,
      armrests: true,
      labels: ["Underarmarna på stöden, ryggen mot dynan", "Lyft knäna till höfthöjd"],
      a: full({
        head: [50, 17],
        sh: [50, 28],
        hip: [50, 53],
        kn: [51, 69],
        ft: [50, 85],
        el: [52, 39],
        ha: [62, 39],
      }),
      b: full({
        head: [50, 17],
        sh: [50, 28],
        hip: [50, 53],
        kn: [66, 49],
        ft: [64, 67],
        el: [52, 39],
        ha: [62, 39],
      }),
    },
  ],
  [
    /toe touches/,
    "toetouch",
    {
      chest: "up",
      labels: ["Benen rakt upp", "Nå fingrarna mot tårna"],
      a: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [54, 72],
        ft: [56, 55],
        el: [30, 74],
        ha: [36, 64],
      }),
      b: full({
        head: [24, 74],
        sh: [32, 80],
        hip: [52, 88],
        kn: [54, 72],
        ft: [56, 55],
        el: [42, 66],
        ha: [52, 56],
      }),
    },
  ],
  [
    /släddrag/,
    "sledpull",
    {
      labels: ["Luta bakåt, armarna raka", "Gå bakåt med korta, kraftiga steg"],
      a: full({
        head: [38, 22],
        sh: [40, 34],
        hip: [46, 58],
        kn: [56, 72],
        ft: [52, 91],
        kn2: [42.5, 74],
        ft2: [36, 91],
        el: [54, 44],
        ha: [66, 52],
      }),
      b: full({
        head: [38, 22],
        sh: [40, 34],
        hip: [46, 58],
        kn: [42.5, 74],
        ft: [36, 91],
        kn2: [56, 72],
        ft2: [52, 91],
        el: [54, 44],
        ha: [66, 52],
      }),
    },
  ],
  [
    /fladderspark|saxspark/,
    "flutter",
    {
      chest: "up",
      labels: ["Höger ben upp", "Vänster ben upp"],
      a: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [68, 82],
        ft: [84, 76],
        kn2: [68, 87],
        ft2: [84, 85],
        el: [36, 90],
        ha: [46, 90],
      }),
      b: full({
        head: [16, 84],
        sh: [26, 86],
        hip: [52, 88],
        kn: [68, 87],
        ft: [84, 85],
        kn2: [68, 82],
        ft2: [84, 76],
        el: [36, 90],
        ha: [46, 90],
      }),
    },
  ],
  [
    /spanish squat/,
    "spanish",
    {
      // The feet stay planted: the same spot at both ends.
      labels: ["Bandet bakom knäna, luta bakåt", "Sitt ner med lodräta smalben"],
      a: S({ el: [58, 40], ha: [66, 42] }),
      b: full({
        head: [52, 36],
        sh: [51, 48],
        hip: [32, 66],
        kn: [54, 68],
        ft: [50, 91],
        el: [60, 52],
        ha: [68, 52],
      }),
    },
  ],
  [
    /tuck jump/,
    "tuck",
    {
      labels: ["Ladda kort", "Hoppa och dra knäna mot bröstet"],
      b: full({
        head: [50, 4],
        sh: [50, 15],
        hip: [48, 40],
        kn: [62, 30],
        ft: [56, 48],
        el: [58, 24],
        ha: [64, 30],
      }),
    },
  ],
  [
    /broad jump/,
    "broad",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { el: -1, el2: -1, ha: -1, ha2: -1 },
      labels: ["Sitt ner, armarna bak", "Hoppa långt framåt"],
      a: full({
        head: [58, 41],
        sh: [55, 52],
        hip: [36, 68],
        kn: [58, 72],
        ft: [50, 91],
        el: [42, 62],
        ha: [32, 68],
      }),
      b: full({
        head: [76, 18],
        sh: [72, 28],
        hip: [58, 48],
        kn: [72, 58],
        ft: [66, 74],
        el: [80, 22],
        ha: [88, 16],
      }),
    },
  ],
  [
    /sandsäck/,
    "sandbag",
    {
      // The forearms swing forward and up in front of the body, not back through it.
      turn: { ha: -1, ha2: -1 },
      chest: "down",
      labels: ["Säcken mellan fötterna", "Lyft upp till axeln"],
      a: full({
        head: [72, 40],
        sh: [65, 45],
        hip: [42, 56],
        kn: [54, 72],
        ft: [50, 91],
        el: [63, 62],
        ha: [61, 80],
      }),
      b: S({ el: [58, 30], ha: [54, 22] }),
    },
  ],
  [
    /ettbens marklyft/,
    "slrdl",
    {
      chest: "down",
      labels: ["Stå på ett ben", "Fäll fram, bakre benet i linje med ryggen"],
      a: S({ el: [51, 42], ha: [53, 58], kn2: [47, 73], ft2: [46, 88] }),
      b: full({
        head: [78, 44],
        sh: [70, 47],
        hip: [44, 54],
        kn: [48, 72],
        ft: [50, 91],
        el: [70, 62],
        ha: [70, 76],
        kn2: [26, 56],
        ft2: [10, 58],
      }),
    },
  ],
  [
    /frontböj|front ?squat/,
    "frontsquat",
    {
      labels: ["Stången på främre axlarna", "Sitt ner, armbågarna högt"],
      a: S({ el: [60, 30], ha: [54, 27], el2: [58, 30], ha2: [52, 27] }),
      b: full({
        head: [54, 40],
        sh: [52, 51],
        hip: [36, 69],
        kn: [60, 72],
        ft: [50, 91],
        el: [62, 52],
        ha: [56, 49],
        el2: [60, 52],
        ha2: [54, 49],
      }),
    },
  ],
  [
    /goblet squat/,
    "goblet",
    {
      gearAt: "ha",
      labels: ["Vikten mot bröstet", "Sitt ner mellan knäna"],
      a: S({ el: [55, 40], ha: [56, 33], el2: [53, 40], ha2: [54, 33] }),
      b: full({
        head: [55, 41],
        sh: [53, 52],
        hip: [36, 69],
        kn: [60, 72],
        ft: [50, 91],
        el: [58, 62],
        ha: [60, 54],
        el2: [56, 62],
        ha2: [58, 54],
      }),
    },
  ],
  [
    /rumänsk|rdl|stela ben/,
    "rdl",
    {
      chest: "down",
      labels: ["Stå rakt, stången vid låren", "Fäll höften bakåt, mjuka knän"],
      a: S({ el: [51, 42], ha: [53, 58] }),
      b: full({
        head: [75, 43],
        sh: [67, 47],
        hip: [42, 53],
        kn: [47, 72],
        ft: [50, 91],
        el: [65, 61],
        ha: [63, 75],
      }),
    },
  ],
  [
    /sumo/,
    "sumo",
    {
      // The feet stay planted: the same spot at both ends.
      labels: ["Bred fotställning, knäna ut", "Res dig, rumpan fram"],
      a: F({
        head: [50, 32],
        sh: [50, 44],
        hip: [50, 64],
        kn: [66, 74],
        kn2: [34, 74],
        ft: [72, 91],
        ft2: [28, 91],
        el: [53, 58],
        ha: [52, 74],
        el2: [47, 58],
        ha2: [48, 74],
      }),
      b: F({
        kn: [60, 73],
        kn2: [40, 73],
        ft: [72, 91],
        ft2: [28, 91],
        el: [53, 42],
        ha: [52, 57],
        el2: [47, 42],
        ha2: [48, 57],
      }),
    },
  ],
  [
    /axelpress i maskin|frontpress i maskin|seated dumbbell|sittande axelpress|sittande hantelpress/,
    "seatedpress",
    {
      bench: "seat",
      backrest: true,
      labels: ["Sitt, händerna vid axlarna", "Pressa rakt upp"],
      a: full({ ...seatSide, el: [50, 40], ha: [48, 27] }),
      b: full({ ...seatSide, el: [46, 18], ha: [45, 5] }),
    },
  ],
  [/hammer/, "hammer", { labels: ["Armen rak, tummen upp", "Böj upp, neutralt grepp"] }],
  [
    /preacher|scott|bicepscurl i maskin/,
    "preacher",
    {
      bench: "seat",
      labels: ["Armen sträckt mot dynan", "Böj upp, överarmen på dynan"],
      a: full({
        head: [40, 22],
        sh: [41, 34],
        hip: [40, 60],
        kn: [58, 60],
        ft: [60, 86],
        el: [58, 46],
        ha: [72, 58],
      }),
      b: full({
        head: [40, 22],
        sh: [41, 34],
        hip: [40, 60],
        kn: [58, 60],
        ft: [60, 86],
        el: [58, 46],
        ha: [56, 30],
      }),
    },
  ],
  [
    /latsdrag|^(?!.*raka armar).*pulldown/,
    "pulldown",
    {
      // The elbows come down out at the sides, towards the viewer, not round behind the head.
      depth: ["el", "el2"],
      bar: false,
      bench: "seat",
      cableAt: [52, 3],
      labels: ["Sitt, armarna raka uppåt", "Dra stången till bröstet"],
      a: full({ ...seatedPull, el: [54, 22], ha: [52, 8] }),
      // Halfway the elbows are out at shoulder height, a little behind, the bar before the face.
      mid: full({ ...seatedPull, head: [49, 26], el: [45, 36], ha: [55, 26] }),
      b: full({ ...seatedPull, head: [48, 26], el: [44, 49], ha: [55, 38] }),
    },
  ],
  [
    /^dips|dips i maskin/,
    "dips",
    {
      // Leaning forward with the feet crossed behind: the legs face the same way as the chest.
      a: full({
        head: [57, 19],
        sh: [53, 30],
        hip: [47, 55],
        kn: [50, 72],
        ft: [38, 80],
        el: [50, 43],
        ha: [50, 56],
      }),
      b: full({
        head: [60, 32],
        sh: [55, 43],
        hip: [47, 66],
        kn: [50, 82],
        ft: [38, 89],
        el: [40, 49],
        ha: [50, 56],
      }),
    },
  ],
];

/** Övningsspecifika instruktioner och primär muskel där grundrörelsen är rätt men greppet/fokuset skiljer. */
const CUES: [RegExp, [string, string] | null, string?][] = [
  // A band has no pulley: the chop pattern's text names the cable's.
  [/bålrotation med band/, ["Händerna högt vid fästet", "Dra diagonalt ner över kroppen"]],
  [
    /omvända wrist curls/,
    ["Underarmen på låret, handflatan ner", "Lyft handryggen uppåt"],
    "Underarmens sträckare",
  ],
  [
    /wrist curls/,
    ["Underarmen på låret, handflatan upp", "Rulla vikten upp med handleden"],
    "Underarmens böjare",
  ],
  [/greppklämm/, null, "Grepp & underarm"],
  [/dragcurl/, null, "Biceps (långa huvudet)"],
  [
    /zottman/,
    ["Böj upp med handflatan uppåt", "Vrid och sänk med handflatan nedåt"],
    "Biceps & brachioradialis",
  ],
  [
    /omvänd curl/,
    ["Överhandsgrepp, armen rak", "Böj upp, handryggen uppåt"],
    "Brachioradialis & underarm",
  ],
  [
    /pushdown med underhand/,
    ["Underhandsgrepp, armbågarna i sidan", "Sträck ner armarna helt"],
    "Triceps (mediala huvudet)",
  ],
  [/y-lyft/, null, "Nedre trapezius & bakre delta"],
  [/bradford/, null, "Axlar (främre & sido-delta)"],
  [
    /skivstångsrodd med underhand/,
    ["Underhandsgrepp, armarna raka", "Dra mot naveln, armbågarna nära"],
  ],
  [/döda häng|dead hang/, null, "Grepp, axlar & latissimus"],
  [/skulderbladsdrag/, null, "Nedre trapezius & latissimus"],
  [
    /archer/,
    ["Brett grepp, armarna raka", "Sänk mot ena handen, andra armen rak"],
    "Bröst & triceps (en sida i taget)",
  ],
  [
    /diamant|armhävningar med smalt/,
    ["Händerna nära varandra under bröstet", "Sänk bröstet, armbågarna nära kroppen"],
    "Triceps & inre bröst",
  ],
  [/breda armhävningar/, ["Händerna brett isär", "Sänk bröstet mellan händerna"], "Bröst (yttre)"],
  // The first match wins, and "nedåtlutande" contains "lutande": the decline goes first.
  [
    /nedåtlutande armhävningar/,
    ["Fötterna på bänken, rak kropp", "Sänk bröstet mot golvet"],
    "Övre bröst & axlar",
  ],
  [
    /lutande armhävningar/,
    ["Händerna på bänken, rak kropp", "Sänk bröstet mot bänkkanten"],
    "Nedre bröst & triceps",
  ],
  [/adduktormaskin/, null, "Insida lår (adduktorer)"],
  [/abduktormaskin/, null, "Utsida höft (gluteus medius)"],
  [/hack squat|vänd benpress/, null, "Framsida lår (quads)"],
  [/tåhävningar i benpress/, null, "Vader"],
  [/sissy/, null, "Framsida lår (rectus femoris)"],
  [/curtsy/, null, "Rumpa (gluteus medius) & lår"],
  [/frog pumps/, ["Fotsulorna ihop, knäna utåt", "Pressa upp höften, kläm rumpan"], "Rumpa"],
  [/copenhagen/, null, "Insida lår & sneda magmuskler"],
  [/sidoplanka med höftlyft/, ["Sänk höften mot golvet", "Lyft höften i rak linje"]],
  [/sågplanka|planka med axeltryck|plankjack|planka med benlyft/, null, "Hela bålen"],
  [/dragon flag/, null, "Hela magen (rak kropp)"],
  [/goblet march/, null, "Bål & höftböjare"],
  [/vindrutetorkare/, null, "Sneda magmuskler"],
  [
    /suitcase carry/,
    ["Vikten i ena handen, rak bål", "Gå utan att luta åt sidan"],
    "Sneda magmuskler & grepp",
  ],
  [
    /farmers walk|bondgång/,
    ["Tunga vikter i båda händerna", "Gå med korta, raka steg"],
    "Grepp, trapezius & bål",
  ],
  [
    /waiters walk/,
    ["Vikten rakt upp, armen låst", "Gå med stabil axel och bål"],
    "Axelstabilitet & bål",
  ],
  [/kettlebell windmill/, null, "Sneda magmuskler & axelstabilitet"],
  [/slam ball/, null, "Bål, latissimus & helkropp"],
  [/bear crawl/, null, "Bål & axlar"],
  [/skidmaskin/, null, "Latissimus, triceps & kondition"],
  [/simning/, null, "Rygg, axlar & kondition"],
  [
    /stavgång/,
    ["Staven i marken, skjut ifrån", "Långa steg, motsatt arm fram"],
    "Helkropp & kondition",
  ],
  [/jacob/, null, "Helkropp & kondition"],
  [/thruster/, null, "Ben, rumpa & axlar"],
  [/rensa och pressa/, null, "Helkropp (bakre kedja & axlar)"],
  [/kettlebell clean|hang clean|power clean/, null, "Bakre kedjan & trapezius (explosivitet)"],
  [/snatch/, null, "Helkropp & axlar (explosivitet)"],
  [/devil press/, null, "Helkropp & kondition"],
  [
    /man makers/,
    ["Plankläge på hantlarna", "Ro, hoppa in, vänd upp och pressa"],
    "Helkropp & kondition",
  ],
  [/inchworm/, null, "Baksida lår, bål & axlar"],
  [/zercher/, null, "Framsida lår, övre rygg & bål"],
  [/pausknäböj/, ["Stå upp", "Sitt djupt, pausa 1–2 s, res dig"]],
  [/z-press/, null, "Axlar & bål"],
  [/landmine press/, null, "Övre bröst & främre delta"],
  [/viking/, ["Handtagen vid axlarna", "Pressa upp längs armens bana"], "Axlar & triceps"],
  [/captain/, null, "Nedre mage & höftböjare"],
  [/toe touches/, null, "Raka magmuskeln (övre)"],
  [/släddrag/, null, "Framsida lår & rygg"],
  [/spanish squat/, null, "Framsida lår (quads)"],
  [/sandsäck/, null, "Bakre kedjan & helkropp"],
  [/latsdrag med brett/, ["Brett grepp, armarna raka", "Dra stången till övre bröstet"]],
  [
    /latsdrag med smalt/,
    ["Smalt grepp, armarna raka", "Dra handtaget till bröstet"],
    "Latissimus (nedre)",
  ],
  [
    /latsdrag med underhand|chins med underhand/,
    ["Underhandsgrepp, armarna raka", "Dra till bröstet, armbågarna ner"],
  ],
  [
    /chins med neutralt/,
    ["Neutralt grepp, häng rakt", "Dra bröstet mot stången"],
    "Latissimus & brachialis",
  ],
  [/negativa chins/, ["Börja i toppläget, hakan över stången", "Sänk långsamt, 3–5 s"]],
  [
    /hantelpress med neutralt/,
    ["Handflatorna mot varandra vid bröstet", "Pressa upp, neutralt grepp"],
    "Bröst & triceps",
  ],
  [
    /kettlebell-sving med en arm/,
    ["Vikten mellan benen, en hand", "Driv höften fram, vikten till brösthöjd"],
  ],
];

export function variantFor(ex: Pick<ExercisePreset, "name">): string | null {
  const n = ex.name.toLowerCase();
  return VARIANTS.find(([re]) => re.test(n))?.[1] ?? null;
}

/** Steg-för-steg teknikguide: Startläge och Toppläge med skuggad 3D-känsla; arbetande muskler markeras. */
/**
 * Where the band runs in the band exercises that do not stand on it (see Scene.band). The band pulls
 * against the work: a pull-down is anchored above, a press and a fly behind or beside the body, a
 * hip thrust to the floor, a leg curl beyond the feet; a band round the knees is pulled apart.
 */
const BANDS: [RegExp, NonNullable<Scene["band"]>][] = [
  [/latsdrag med band/, [{ from: [54, 0], to: "ha" }]],
  [/raka armars pulldown med band/, [{ from: [84, 4], to: "ha" }]],
  [/bröstpress med band/, [{ from: [10, 37], to: "ha" }]],
  [
    /^flyes med band/,
    [
      { from: [96, 26], to: "ha" },
      { from: [4, 26], to: "ha2" },
    ],
  ],
  [/utåtrotation med band/, [{ from: [6, 44], to: "ha" }]],
  [/bålrotation med band/, [{ from: [6, 6], to: "ha" }]],
  [/höftlyft med band/, [{ from: [44, 91], to: "hip" }]],
  [/bencurl med band/, [{ from: [97, 66], to: "ft" }]],
  [/kickbacks med band/, [{ from: [62, 89], to: "ft" }]],
  [/sidosteg med band|glute bridge med band/, [{ from: "kn2", to: "kn" }]],
  [/spanish squat/, [{ from: [90, 74], to: "kn" }]],
  // Over the back, held under the hands; looped over the bar under the feet.
  [/armhävningar med band/, [{ from: "sh", to: "ha" }]],
  [/chins med band/, [{ from: "ha", to: "ft" }]],
];

/** The band's strands in pose `p`, each from its anchor to the joint it pulls; none without a band. */
export function bandLines(
  sc: Pick<Scene, "band" | "bandBetween">,
  su: Pick<Setup, "gear">,
  p: Pose,
): [P, P][] {
  if (su.gear !== "band") return [];
  if (sc.band)
    return sc.band.map(({ from, to }) => [typeof from === "string" ? p[from] : from, p[to]]);
  if (sc.bandBetween) return [[p.ha2, p.ha]];
  return [[[p.ft[0], 91], p.ha]];
}

const LABEL_SIZE = 6.5;
/** The widest a step label may be, in the figure's units: the 100-wide view less a margin. */
const LABEL_WIDTH = 92;

/** The step text under the figure, shrunk to fit the figure's width when it would run off the
 * edges. Measured in the browser, since the width depends on the font's letters: once, at full
 * size, when it mounts. Key it by its text so each text is measured afresh. */
function StepLabel({ text }: { text: string }) {
  const ref = useRef<SVGTextElement>(null);
  const [size, setSize] = useState(LABEL_SIZE);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || typeof el.getComputedTextLength !== "function") return;
    const full = el.getComputedTextLength();
    if (full > LABEL_WIDTH) setSize((LABEL_SIZE * LABEL_WIDTH) / full);
  }, []);
  return (
    <text
      ref={ref}
      x="50"
      y="105"
      fontSize={size}
      fontWeight="600"
      textAnchor="middle"
      className="fill-foreground"
    >
      {text}
    </text>
  );
}

/** The scene for an exercise with its two end poses, after variant, incline and one-sided limbs. */

export function sceneFor(ex: Pick<ExercisePreset, "name" | "muscle">) {
  const n = ex.name.toLowerCase();
  const v = VARIANTS.find(([re]) => re.test(n))?.[2];
  const pat = patternFor(ex);
  const cue = CUES.find(([re]) => re.test(n));
  const band = BANDS.find(([re]) => re.test(n))?.[1];
  const base: Scene = {
    ...SCENES[pat],
    ...v,
    ...(cue?.[1] ? { labels: cue[1] } : {}),
    ...(band ? { band } : {}),
  };
  const su = setupFor(ex);
  const tilt = (p: Pose): Pose => {
    if (
      !(su.incline || su.decline) ||
      !base.bench ||
      base.bench === "seat" ||
      base.view === "front"
    )
      return p;
    // An incline lifts the head end of the bench; a decline lowers it, half as steep.
    const s = su.incline ? 1 : -0.5;
    const lift = (q: P, k: number): P => [q[0] + 4 * k * s, q[1] - 16 * k * s];
    return {
      ...p,
      head: lift(p.head, 1.2),
      sh: lift(p.sh, 1),
      el: lift(p.el, 0.9),
      el2: lift(p.el2, 0.9),
      ha: lift(p.ha, 0.8),
      ha2: lift(p.ha2, 0.8),
    };
  };
  // Enarms-/enbensövningar: den passiva lemmen hålls still relativt kroppen så bara den aktiva arbetar.
  const uniArm = /enarms|en arm|alternerande|hantelsnatch|suitcase/.test(n);
  const uniLeg = /ettbens|enbens/.test(n) && !/marklyft/.test(n);
  const pin = (p: Pose): Pose => {
    const rel = (j: J, root: J): P => [
      p[root][0] + base.a[j][0] - base.a[root][0],
      p[root][1] + base.a[j][1] - base.a[root][1],
    ];
    return {
      ...p,
      ...(uniArm ? { el2: rel("el2", "sh"), ha2: rel("ha2", "sh") } : {}),
      ...(uniLeg ? { kn2: rel("kn2", "hip"), ft2: rel("ft2", "hip") } : {}),
    };
  };
  // A squat without weight: arms straight forward for balance instead of holding a bar on the back.
  const armsForward = (p: Pose): Pose => {
    const reach = (sh: P, k: number): P => [sh[0] + k, sh[1] + 1];
    return {
      ...p,
      el: reach(p.sh, 12),
      ha: reach(p.sh, 24),
      el2: reach(p.sh, 10),
      ha2: reach(p.sh, 22),
    };
  };
  // A barbell in a lunge or a step-up rests on the upper back, held as in the back squat.
  const onBack = pat === "lunge" && su.gear === "barbell";
  const backFace = faceOf(base.a, base.b, base.chest, base.mid);
  const barOnBack = (p: Pose): Pose => {
    const off = (dx: number, dy: number): P => [p.sh[0] + dx * backFace, p.sh[1] + dy];
    return { ...p, el: off(-8, 5), ha: off(-1, -2), el2: off(-10, 5), ha2: off(-3, -2) };
  };
  // A variant with its own poses (hack squat in the machine) keeps its own arms.
  const bare = pat === "squat" && su.gear === "none" && !(v && (v.a || v.b));
  const arms = (p: Pose) => (bare ? armsForward(p) : onBack ? barOnBack(p) : p);
  const sa = arms(base.a);
  const sb = arms(base.b);
  // A variant with its own end poses keeps its own path: the pattern's halfway pose would not fit.
  const ownMid = v && (v.a || v.b) && !v.mid ? undefined : base.mid;
  const sm = ownMid ? arms(ownMid) : undefined;
  const sc = {
    ...base,
    gear: su.gear,
    a: pin(tilt(sa)),
    b: pin(tilt(sb)),
    mid: sm ? pin(tilt(sm)) : undefined,
  };
  // The pattern's text says "stången"; with dumbbells or a kettlebell it names that weight instead.
  // With a band and no bar to hang from (a pulldown, not chins) the band is what is pulled.
  const held =
    su.gear === "band" && !sc.bar
      ? "bandet"
      : su.gear === "dumbbell"
        ? uniArm
          ? "hanteln"
          : "hantlarna"
        : su.gear === "kettlebell"
          ? "kettlebellen"
          : "";
  if (held) {
    const Held = held[0]!.toUpperCase() + held.slice(1);
    sc.labels = sc.labels.map((l) => l.replace(/Stången/g, Held).replace(/stången/g, held)) as [
      string,
      string,
    ];
  }
  return { sc, su, pat, base, n, cue, uniArm, uniLeg };
}

export function ExerciseDemo({
  ex,
  className = "",
  still,
  body = "human",
}: {
  ex: Pick<ExercisePreset, "name" | "muscle" | "track">;
  className?: string;
  /** Show one moment without playing (0 = start, 1 = top), e.g. in a still preview. */
  still?: number;
  /** The anatomical human figure (default), or the earlier stylised figure for comparison. */
  body?: "classic" | "human";
}) {
  const [playing, setPlaying] = useState(still === undefined);
  const gid = useId().replace(/:/g, "");
  const [t, setT] = useState<number>(still ?? 0);
  useEffect(() => {
    if (!playing) return;
    let raf = 0;
    const start = performance.now();
    const loop = (now: number) => {
      // Classic figure: 3.2 s per rep, sine. Human figure: 2.4 s, a firm cubic move with short holds.
      const human = body === "human";
      const c = ((now - start) / (human ? 2400 : 3200)) % 1;
      const [h0, h1, h2, h3] = human ? [0.08, 0.42, 0.58, 0.92] : [0.1, 0.45, 0.55, 0.9];
      const k =
        c < h0
          ? 0
          : c < h1
            ? (c - h0) / (h1 - h0)
            : c < h2
              ? 1
              : c < h3
                ? 1 - (c - h2) / (h3 - h2)
                : 0;
      setT(
        human
          ? k < 0.5
            ? 4 * k * k * k
            : 1 - Math.pow(-2 * k + 2, 3) / 2
          : 0.5 - Math.cos(k * Math.PI) / 2,
      );
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [playing, body]);
  const phase: 0 | 1 = t > 0.5 ? 1 : 0;
  const setPhase = (p: 0 | 1) => {
    setPlaying(false);
    setT(p);
  };
  const { sc, su, pat, base, n, cue, uniArm, uniLeg } = sceneFor(ex);
  // Joints turn around their parents and keep their length, like a skeleton.
  const a = poseAt(sc, t) as Pose;
  const other = sc.b;
  const gearAt = sc.gearAt ?? "ha";
  const benchY = sc.bench === "low" ? 70 : sc.bench === "seat" ? 62 : 63;
  // A decline bench: the back of the bench slopes down to the head, the flat part is only the seat.
  const declined = su.decline && !!base.bench && base.bench !== "seat";

  // Skulpterad silhuett: avsmalnande lemmar med muskelbuk, arbetande muskel tonas in i accentfärg
  const limbPath = (p: P, q: P, w1: number, w2: number, bulge: number, at = 0.4) => {
    const dx = q[0] - p[0],
      dy = q[1] - p[1],
      L = Math.hypot(dx, dy) || 1;
    const nx = -dy / L,
      ny = dx / L;
    const c: P = [p[0] + dx * at, p[1] + dy * at];
    const o = (b: P, w: number, s: 1 | -1) =>
      `${(b[0] + (nx * w * s) / 2).toFixed(2)} ${(b[1] + (ny * w * s) / 2).toFixed(2)}`;
    // kontrollpunkt förskjuts så kurvan når "bulge"-bredden
    const k = (w: number) => 2 * w - (w1 + w2) / 2;
    return `M${o(p, w1, 1)} Q${o(c, k(bulge), 1)} ${o(q, w2, 1)} L${o(q, w2, -1)} Q${o(c, k(bulge), -1)} ${o(p, w1, -1)}Z`;
  };
  const SHAPE: Record<Seg, [number, number, number, number?]> = {
    thigh: [10, 6.5, 11.5],
    shin: [6.2, 3.6, 7.2, 0.3],
    upper: [6.4, 4.4, 7],
    fore: [5, 3.2, 5.6, 0.3],
    torso: [15, 11, 15.5, 0.25],
  };
  const seg = (p: J, q: J, _w: number, s: Seg, far = false) => {
    const hot = sc.work.includes(s);
    const [w1, w2, b, at] = SHAPE[s];
    const d = limbPath(a[p], a[q], w1, w2, b, at);
    return (
      <g opacity={far ? 0.5 : 1}>
        <path d={d} className={far ? "fill-muted-foreground" : "fill-foreground"} />
        <circle
          cx={a[q][0]}
          cy={a[q][1]}
          r={w2 / 2}
          className={far ? "fill-muted-foreground" : "fill-foreground"}
        />
        <circle
          cx={a[p][0]}
          cy={a[p][1]}
          r={w1 / 2}
          className={far ? "fill-muted-foreground" : "fill-foreground"}
        />
        {hot && <path d={d} className="fill-coral" opacity={0.25 + 0.75 * t} />}
        {hot && !far && <path d={d} className="fill-coral" filter="url(#glow)" opacity={0.5 * t} />}
      </g>
    );
  };
  const at = (p: J, child: ReactNode) => (
    <g transform={`translate(${a[p][0]} ${a[p][1]})`}>{child}</g>
  );
  const ha = a[gearAt],
    hb = other[gearAt];
  // An arrow only for a point that really travels between the two end poses.
  const travels =
    Math.hypot(sc.a[gearAt][0] - sc.b[gearAt][0], sc.a[gearAt][1] - sc.b[gearAt][1]) > 4;
  const moved = travels && Math.hypot(ha[0] - hb[0], ha[1] - hb[1]) > 4;
  /** A low handle on the floor (L-sit), its grip just under the hand; the near one in graphite. */
  const parallette = (h: P, near: boolean) => {
    const d = `M${h[0] - 7} 91 L${h[0] - 5} ${h[1] + 1.4} L${h[0] + 5} ${h[1] + 1.4} L${h[0] + 7} 91`;
    const line = { d, fill: "none", strokeLinecap: "round", strokeLinejoin: "round" } as const;
    return near ? (
      <g>
        <path {...line} stroke={IRON_EDGE} strokeWidth="2.6" />
        <path {...line} stroke={IRON} strokeWidth="1.5" />
      </g>
    ) : (
      <path {...line} className="stroke-foreground/30" strokeWidth="1.6" />
    );
  };
  /** The squat sled (Scene.hackSled): a fixed rail behind the back on two posts, the back pad on
   * the current back and a pad over the shoulders, all at the back's angle. */
  const hackSled = (p: Pose) => {
    const [dx, dy] = [sc.a.sh[0] - sc.a.hip[0], sc.a.sh[1] - sc.a.hip[1]];
    const L = Math.hypot(dx, dy) || 1;
    const u: P = [dx / L, dy / L];
    // The normal pointing away from the knees, behind the back.
    const behind = Math.sign(sc.b.hip[0] - sc.b.kn[0]) || -1;
    const n: P = Math.sign(-u[1]) === behind ? [-u[1], u[0]] : [u[1], -u[0]];
    const at = (q: P, back: number, up: number): P => [
      q[0] + n[0] * back + u[0] * up,
      q[1] + n[1] * back + u[1] * up,
    ];
    const lo = at(sc.b.hip, 8, -6);
    const hi = at(sc.a.sh, 8, 6);
    const [h, s] = [at(p.hip, 4, -2), at(p.sh, 4, 2)];
    const top = at(p.sh, 0.5, 3.5);
    return (
      <g className="fill-foreground/30 stroke-foreground/30" strokeLinecap="round">
        <line x1={hi[0]} y1={hi[1]} x2={hi[0]} y2={91} strokeWidth="3" />
        <line x1={lo[0]} y1={lo[1]} x2={lo[0]} y2={91} strokeWidth="3" />
        <line x1={lo[0]} y1={lo[1]} x2={hi[0]} y2={hi[1]} strokeWidth="2.4" />
        <line
          x1={h[0]}
          y1={h[1]}
          x2={s[0]}
          y2={s[1]}
          strokeWidth="4.5"
          className="stroke-foreground/40"
        />
        <line
          x1={s[0]}
          y1={s[1]}
          x2={top[0]}
          y2={top[1]}
          strokeWidth="4"
          className="stroke-foreground/40"
        />
      </g>
    );
  };
  /** A walking pole (Scene.poles) from the hand to the floor behind it, the near one in front. */
  const pole = (h: P, near: boolean) => {
    const behind = -faceOf(sc.a, sc.b, sc.chest, sc.mid);
    const drop = 91 - h[1];
    const tip = h[0] + behind * Math.sqrt(Math.max(0, 40 * 40 - drop * drop));
    return (
      <line
        data-gear="pole"
        x1={h[0]}
        y1={h[1]}
        x2={tip}
        y2={91}
        strokeWidth={near ? 1.2 : 1}
        strokeLinecap="round"
        className={near ? "stroke-foreground/70" : "stroke-foreground/35"}
      />
    );
  };
  /** The jump rope (Scene.jumpRope), from hand to hand: over the head with the feet on the floor,
   * down in front of the body and under the feet at the top of the jump. */
  const jumpRope = () => {
    const top = a.head[1] - 9;
    const under = Math.max(a.ft[1], a.ft2[1]) + 3;
    const apex = top + (under - top) * t;
    const [x0, y0] = a.ha;
    const [x3, y3] = a.ha2;
    // A cubic with both control points at height c reaches 1/8 (y0 + y3) + 3/4 c at its middle.
    const c = (apex - 0.125 * (y0 + y3)) / 0.75;
    const out = Math.sign(x0 - x3) * 6;
    const f = (v: number) => v.toFixed(2);
    return (
      <path
        data-gear="jumprope"
        d={`M${f(x0)} ${f(y0)} C${f(x0 + out)} ${f(c)} ${f(x3 - out)} ${f(c)} ${f(x3)} ${f(y3)}`}
        fill="none"
        strokeWidth="0.8"
        strokeLinecap="round"
        className="stroke-foreground/70"
      />
    );
  };
  /** The pendulum squat's rig (Scene.pendulum): a post with the pivot, the lever out to the pads,
   * the back pad on the current back and a pad over the shoulders. */
  const pendulumRig = (p: Pose, pivot: P) => {
    const [dx, dy] = [p.sh[0] - p.hip[0], p.sh[1] - p.hip[1]];
    const L = Math.hypot(dx, dy) || 1;
    const u: P = [dx / L, dy / L];
    // The normal pointing away from the knees, behind the back.
    const behind = Math.sign(sc.b.hip[0] - sc.b.kn[0]) || -1;
    const nb: P = Math.sign(-u[1]) === behind ? [-u[1], u[0]] : [u[1], -u[0]];
    const at = (q: P, back: number, up: number): P => [
      q[0] + nb[0] * back + u[0] * up,
      q[1] + nb[1] * back + u[1] * up,
    ];
    const [h, s] = [at(p.hip, 4, -2), at(p.sh, 4, 2)];
    const top = at(p.sh, 0.5, 3.5);
    return (
      <g className="fill-foreground/30 stroke-foreground/30" strokeLinecap="round">
        <line x1={pivot[0]} y1={pivot[1]} x2={pivot[0]} y2={91} strokeWidth="3" />
        <line x1={pivot[0]} y1={pivot[1]} x2={s[0]} y2={s[1]} strokeWidth="2.4" />
        <circle cx={pivot[0]} cy={pivot[1]} r="2.2" stroke="none" />
        <line
          x1={h[0]}
          y1={h[1]}
          x2={s[0]}
          y2={s[1]}
          strokeWidth="4.5"
          className="stroke-foreground/40"
        />
        <line
          x1={s[0]}
          y1={s[1]}
          x2={top[0]}
          y2={top[1]}
          strokeWidth="4"
          className="stroke-foreground/40"
        />
      </g>
    );
  };
  // A kettlebell hangs below the hand; as the forearm turns up (a press, an overhead hold) the bell
  // comes to rest on the back of the forearm, just below and behind the wrist.
  const forearm: Record<string, J> = { ha: "el", ha2: "el2" };
  const elbow = forearm[gearAt];
  const up = elbow
    ? Math.max(
        0,
        (a[elbow][1] - a[gearAt][1]) /
          (Math.hypot(a[gearAt][0] - a[elbow][0], a[gearAt][1] - a[elbow][1]) || 1),
      )
    : 0;
  const isHuman = body === "human";
  const view = sc.view ?? viewOf(sc.a, sc.b);
  const face = faceOf(sc.a, sc.b, sc.chest, sc.mid);
  // From the side the bell lies behind the forearm; from the front it is behind the arm itself.
  const bellX = view === "side" ? -2.6 * face * up : 0;
  const bellY = 3 + 1.6 * up;
  const handleTop = -4 + 3.2 * up;
  const handleLow = -0.5 + 2 * up;
  // A band from under the foot runs up the near side of the body, in front of it, unless the hands
  // start behind the head (an overhead triceps extension): then it runs up the back.
  const bandFront = !sc.band && (sc.a.ha[0] - sc.a.sh[0]) * face > -2;
  /** The multihip column and the arm to the pivot (Scene.hipLever), drawn behind the body. */
  const hipMachine = (p: Pose) => {
    const col = sc.a.ha[0] + 2.5 * face;
    const top = sc.a.ha[1] - 16;
    return (
      <g data-machine="multihip" className="fill-foreground/30">
        <rect x={col - 2.5} y={top} width="5" height={91 - top} rx="2" />
        <rect
          x={Math.min(col, p.hip[0])}
          y={p.hip[1] - 1.5}
          width={Math.abs(col - p.hip[0])}
          height="3"
          rx="1.5"
        />
      </g>
    );
  };
  /** The multihip lever, in front of the body: from the pivot at the hip along the working thigh to
   * a roller pad on the back of the thigh, above the knee. */
  const hipLever = (p: Pose) => {
    const [dx, dy] = [p.kn[0] - p.hip[0], p.kn[1] - p.hip[1]];
    const L = Math.hypot(dx, dy) || 1;
    // The back of the thigh: towards the figure's rear when the thigh hangs straight down.
    const back: P = [(-dy / L) * face, (dx / L) * face];
    const pad: P = [p.hip[0] + dx * 0.85 + back[0] * 5.5, p.hip[1] + dy * 0.85 + back[1] * 5.5];
    return (
      <g data-gear="hiplever">
        <line
          x1={p.hip[0]}
          y1={p.hip[1]}
          x2={pad[0]}
          y2={pad[1]}
          strokeWidth="2.2"
          strokeLinecap="round"
          className="stroke-foreground/45"
        />
        <circle cx={p.hip[0]} cy={p.hip[1]} r="2" className="fill-foreground/55" />
        <circle data-pad="" cx={pad[0]} cy={pad[1]} r="2.8" className="fill-foreground/45" />
      </g>
    );
  };
  const regions = regionsFor(ex, pat);
  // A closed hand round any handle; flat when the hands are on the floor; relaxed otherwise.
  const grip: Grip =
    sc.poles || sc.jumpRope || sc.hipLever
      ? "fist"
      : sc.gear === "medball"
        ? "open"
        : sc.gear !== "none"
          ? "fist"
          : sc.mat || sc.a.ha[1] > 86 || sc.b.ha[1] > 86
            ? "flat"
            : "open";

  // The fist closes round what it holds at the hand: drawn again over the handle, which passes
  // behind its fingers.
  const gripHand =
    isHuman && grip === "fist" && gearAt === "ha" ? (
      <GripHand
        el={a.el}
        ha={a.ha}
        face={view === "front" ? (sc.a.el[0] >= sc.a.sh[0] ? 1 : -1) : face}
        grip={grip}
        floor={view === "front" ? 91 : (sc.floorAt ?? 91)}
      />
    ) : null;
  // A dumbbell lies across the fist that grips it, square to the forearm.
  const bellTurn =
    isHuman && grip === "fist" && gearAt === "ha"
      ? (Math.atan2(a.ha[1] - a.el[1], a.ha[0] - a.el[0]) * 180) / Math.PI - 90
      : 0;
  // From the side a barbell runs into the picture: its far end behind the body, its near end in front.
  const deepBar = isHuman && view === "side" && sc.gear === "barbell";
  // A cable's handle: a rope, a lat bar, or a single handle.
  const rope = /rep|rope|face pull/.test(n) || pat === "facepull";
  const latBar = !rope && (pat === "vpull" || /latsdrag|pulldown/.test(n));
  // ... and from the side a lat bar runs into the picture as a barbell does.
  const deepLat = isHuman && view === "side" && sc.gear === "cable" && latBar;

  return (
    <div className={`overflow-hidden rounded-2xl bg-card ${className}`}>
      <svg
        viewBox="0 0 100 112"
        role="img"
        aria-label={`Teknikguide: ${ex.name}, ${phase === 0 ? "startläge" : "toppläge"}`}
        className="block w-full"
      >
        <defs>
          <GearDefs id={gid} />
          <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
            <feGaussianBlur stdDeviation="2.2" />
          </filter>
          <marker
            id="arrow"
            viewBox="0 0 10 10"
            refX="6"
            refY="5"
            markerWidth="5"
            markerHeight="5"
            orient="auto-start-reverse"
          >
            <path d="M0 0 L10 5 L0 10 z" className="fill-coral" />
          </marker>
        </defs>
        <ellipse cx="50" cy="94" rx="36" ry="3.2" className="fill-foreground" opacity="0.08" />
        <line
          x1="6"
          y1="93"
          x2="94"
          y2="93"
          className="stroke-border"
          strokeWidth="2"
          strokeLinecap="round"
        />
        {sc.mat && <rect x="8" y="91" width="84" height="3" rx="1.5" className="fill-accent" />}
        {sc.bar && (
          <g className="stroke-foreground/60" strokeWidth="2.5" strokeLinecap="round">
            <line x1="28" y1="7" x2="72" y2="7" />
            <line x1="30" y1="7" x2="30" y2="2" />
            <line x1="70" y1="7" x2="70" y2="2" />
          </g>
        )}
        {sc.dipbars && (
          <g className="stroke-foreground/60" strokeWidth="2.5" strokeLinecap="round">
            <line x1="40" y1="57" x2="62" y2="57" />
            <line x1="60" y1="57" x2="60" y2="93" />
          </g>
        )}
        {sc.sled && (
          <g className="fill-foreground/60">
            <rect x="82" y="40" width="4" height="40" rx="1.5" />
            <rect x="78" y="78" width="16" height="13" rx="2" />
          </g>
        )}
        {sc.bench &&
          (isHuman ? (
            <Bench
              id={gid}
              pad={{
                x: sc.bench === "seat" ? 26 : declined ? 50 : 12,
                y: benchY,
                w: sc.bench === "seat" ? 30 : sc.bench === "low" ? 24 : declined ? 22 : 60,
              }}
              legs={[
                {
                  x: sc.bench === "seat" ? 30 : declined ? 27 : 18,
                  y: declined ? 73 : benchY + 5,
                  h: declined ? 20 : 93 - benchY - 5,
                },
                {
                  x: sc.bench === "seat" ? 50 : sc.bench === "low" ? 30 : 64,
                  y: benchY + 5,
                  h: 93 - benchY - 5,
                },
              ]}
            />
          ) : (
            <g className="fill-foreground/35">
              <rect
                x={sc.bench === "seat" ? 26 : declined ? 50 : 12}
                y={benchY}
                width={sc.bench === "seat" ? 30 : sc.bench === "low" ? 24 : declined ? 22 : 60}
                height="5"
                rx="2.5"
              />
              <rect
                x={sc.bench === "seat" ? 30 : declined ? 27 : 18}
                y={declined ? 73 : benchY + 5}
                width="3"
                height={declined ? 20 : 93 - benchY - 5}
              />
              <rect
                x={sc.bench === "seat" ? 50 : sc.bench === "low" ? 30 : 64}
                y={benchY + 5}
                width="3"
                height={93 - benchY - 5}
              />
            </g>
          ))}
        {sc.box && (
          <rect
            x={sc.box[0]}
            y={sc.box[1]}
            width={sc.box[2]}
            height={91 - sc.box[1]}
            rx="1.5"
            className="fill-foreground/35"
          />
        )}
        {su.cable &&
          (() => {
            // Kabelstation: torn med viktmagasin som lyfts när vajern dras ut, trissa vid utgången.
            const anchor = cableAnchor(sc, su)!;
            const left = anchor[0] < 30;
            const tx = left ? 4 : sc.cableBehind ? anchor[0] - 4 : 88;
            // A low pulley away from the tower is fed along the floor, a high one along the top.
            const low = anchor[1] > 60;
            const lift = 9 * t;
            const plates = [0, 1, 2, 3, 4, 5];
            const tower = (x: number, k: string) =>
              isHuman ? <CableTower key={k} id={gid} x={x} lift={lift} /> : classicTower(x, k);
            const classicTower = (x: number, k: string) => (
              <g key={k}>
                <rect
                  x={x}
                  y="3"
                  width="8"
                  height="90"
                  rx="1.5"
                  className="fill-foreground/10 stroke-foreground/40"
                  strokeWidth="0.6"
                />
                <line
                  x1={x + 4}
                  y1="5"
                  x2={x + 4}
                  y2={78 - lift}
                  strokeWidth="0.5"
                  className="stroke-foreground/60"
                />
                {plates.map((i) => {
                  const moving = i >= 3;
                  return (
                    <rect
                      key={i}
                      x={x + 1.2}
                      y={89 - i * 3.2 - (moving ? lift : 0)}
                      width="5.6"
                      height="2.6"
                      rx="0.6"
                      className={moving ? "fill-coral/80" : "fill-foreground/45"}
                    />
                  );
                })}
                <circle
                  cx={x + 4}
                  cy="5"
                  r="1.6"
                  className="fill-card stroke-foreground/70"
                  strokeWidth="0.7"
                />
              </g>
            );
            const hand: P = deepLat ? add(a[gearAt], LAT_MIDDLE) : a[gearAt];
            return (
              <g>
                {tower(tx, "t1")}
                {sc.dualCable && tower(4, "t2")}
                {Math.abs(anchor[0] - (tx + 4)) > 6 && (
                  <path
                    d={
                      low
                        ? `M${tx + 4} ${anchor[1]} L${anchor[0]} ${anchor[1]}`
                        : `M${tx + 4} 5 L${anchor[0]} 5 L${anchor[0]} ${anchor[1]}`
                    }
                    fill="none"
                    strokeWidth="0.6"
                    className="stroke-foreground/50"
                  />
                )}
                {isHuman ? (
                  <Pulley at={anchor} r={2} />
                ) : (
                  <circle
                    cx={anchor[0]}
                    cy={anchor[1]}
                    r="2"
                    className="fill-card stroke-foreground/80"
                    strokeWidth="0.8"
                  />
                )}
                <line
                  x1={anchor[0]}
                  y1={anchor[1]}
                  x2={sc.dualCable && sc.cross ? a.ha2[0] : hand[0]}
                  y2={sc.dualCable && sc.cross ? a.ha2[1] : hand[1]}
                  strokeWidth="0.7"
                  className="stroke-foreground/80"
                />
                {sc.dualCable && (
                  <>
                    {isHuman ? (
                      <Pulley at={[8, anchor[1]]} r={2} />
                    ) : (
                      <circle
                        cx="8"
                        cy={anchor[1]}
                        r="2"
                        className="fill-card stroke-foreground/80"
                        strokeWidth="0.8"
                      />
                    )}
                    <line
                      x1="8"
                      y1={anchor[1]}
                      x2={sc.cross ? a.ha[0] : a.ha2[0]}
                      y2={sc.cross ? a.ha[1] : a.ha2[1]}
                      strokeWidth="0.7"
                      className="stroke-foreground/80"
                    />
                  </>
                )}
              </g>
            );
          })()}
        {sc.legpress &&
          (() => {
            // Benpress 45°: sits/ryggstöd och fotplatta som glider på skenan.
            const f = a.ft;
            return (
              <g>
                <line
                  x1="30"
                  y1="86"
                  x2="92"
                  y2="36"
                  strokeWidth="2"
                  strokeLinecap="round"
                  className="stroke-foreground/25"
                />
                <path
                  d="M10 44 L30 76 L46 78"
                  fill="none"
                  strokeWidth="5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="stroke-foreground/35"
                />
                <rect x="34" y="78" width="6" height="15" className="fill-foreground/30" />
                <g transform={`translate(${f[0] + 3} ${f[1] + 1}) rotate(-51)`}>
                  <rect
                    x="-12"
                    y="-1.6"
                    width="24"
                    height="3.2"
                    rx="1"
                    className="fill-foreground/60"
                  />
                </g>
              </g>
            );
          })()}
        {sc.ergo && (
          <g>
            <line
              x1="14"
              y1="85"
              x2="92"
              y2="85"
              strokeWidth="2"
              strokeLinecap="round"
              className="stroke-foreground/35"
            />
            <circle
              cx="86"
              cy="72"
              r="7"
              className="fill-foreground/15 stroke-foreground/40"
              strokeWidth="0.8"
            />
            <rect
              x={a.hip[0] - 7}
              y="81"
              width="14"
              height="3"
              rx="1.5"
              className="fill-foreground/45"
            />
            <line
              x1={a.ha[0]}
              y1={a.ha[1]}
              x2="80"
              y2="70"
              strokeWidth="0.6"
              className="stroke-foreground/60"
            />
          </g>
        )}
        {sc.hyper && (
          <g className="fill-foreground/35">
            <rect x="40" y="48" width="16" height="5" rx="2.5" transform="rotate(-40 48 50)" />
            <line
              x1="44"
              y1="54"
              x2="32"
              y2="93"
              strokeWidth="3"
              className="stroke-foreground/35"
            />
            <rect x="22" y="76" width="8" height="4" rx="2" />
          </g>
        )}
        {sc.wall !== undefined && (
          <line
            x1={sc.wall}
            y1="2"
            x2={sc.wall}
            y2="93"
            strokeWidth="2.5"
            strokeLinecap="round"
            className="stroke-foreground/35"
          />
        )}
        {sc.bike && (
          <g className="stroke-foreground/40" fill="none" strokeWidth="2" strokeLinecap="round">
            <line x1="34" y1="54" x2="50" y2="82" />
            <line x1="50" y1="82" x2="72" y2="50" />
            <line x1="34" y1="54" x2="74" y2="48" />
            <line x1="50" y1="82" x2="40" y2="93" />
            <line x1="50" y1="82" x2="64" y2="93" />
            <circle cx="50" cy="82" r="8" strokeWidth="0.8" />
            <rect
              x="28"
              y="51"
              width="12"
              height="3"
              rx="1.5"
              className="fill-foreground/50"
              stroke="none"
            />
          </g>
        )}
        {sc.rope && (
          <path
            d={`M${a.ha[0]} ${a.ha[1]} Q${(a.ha[0] + 96) / 2} ${a.ha[1] < 50 ? 92 : 60} 96 84`}
            fill="none"
            strokeWidth="1.4"
            className="stroke-foreground/70"
          />
        )}
        {sc.rings && (
          <g className="stroke-foreground/60" fill="none">
            <line x1={a.ha[0]} y1="0" x2={a.ha[0]} y2={a.ha[1] - 2} strokeWidth="0.7" />
            <circle cx={a.ha[0]} cy={a.ha[1]} r="2.4" strokeWidth="1" />
          </g>
        )}
        {sc.ball && (
          <circle
            cx="84"
            cy="85"
            r="7"
            className="fill-coral/30 stroke-coral/60"
            strokeWidth="0.8"
          />
        )}
        {sc.backrest && (
          <rect x="22" y="22" width="5" height="44" rx="2" className="fill-foreground/35" />
        )}
        {sc.hackSled && hackSled(a)}
        {sc.pendulum && pendulumRig(a, sc.pendulum)}
        {sc.parallettes && parallette(sc.a.ha2, false)}
        {sc.armrests && (
          <g className="fill-foreground/35">
            <rect x="37" y="16" width="3.5" height="77" rx="1.5" />
            <rect x="40.5" y="22" width="3.5" height="36" rx="1.5" />
            <rect x="37" y={a.el[1] + 1.6} width={a.ha[0] - 35} height="3" rx="1.5" />
          </g>
        )}
        {pat === "pecdeck" && (
          <>
            <rect
              x={a.ha[0] - 2}
              y={a.ha[1] - 2}
              width="4"
              height="18"
              rx="1.5"
              className="fill-foreground/50"
            />
            <rect
              x={a.ha2[0] - 2}
              y={a.ha2[1] - 2}
              width="4"
              height="18"
              rx="1.5"
              className="fill-foreground/50"
            />
          </>
        )}
        {pat === "machinepress" && (
          <rect
            x={a.ha[0] - 1}
            y={a.ha[1] - 6}
            width="2.4"
            height="12"
            rx="1"
            className="fill-foreground/60"
          />
        )}
        {!sc.bandBetween &&
          !bandFront &&
          bandLines(sc, su, a).map(([p, q], i) => (
            <g key={`band${i}`} data-band="">
              <line
                x1={p[0]}
                y1={p[1]}
                x2={q[0]}
                y2={q[1]}
                strokeWidth="1.4"
                className="stroke-coral/70"
              />
              {sc.band && typeof sc.band[i]?.from !== "string" && (
                <circle cx={p[0]} cy={p[1]} r="1.3" className="fill-foreground/60" />
              )}
            </g>
          ))}
        {sc.hipLever && hipMachine(a)}
        {su.machine && !base.bench && !sc.hackSled && !sc.hipLever && (
          <g className="fill-foreground/30">
            <rect x="8" y="10" width="5" height="83" rx="2" />
            <rect x="8" y="66" width="22" height="5" rx="2" />
          </g>
        )}
        {declined &&
          (isHuman ? (
            <BenchPad from={[54, 63]} to={[26, 72]} />
          ) : (
            <line
              x1="54"
              y1="63"
              x2="26"
              y2="72"
              strokeWidth="5"
              strokeLinecap="round"
              className="stroke-foreground/35"
            />
          ))}
        {su.incline &&
          base.bench &&
          base.bench !== "seat" &&
          (isHuman ? (
            <BenchPad from={[54, 62]} to={[30, 44]} />
          ) : (
            <line
              x1="54"
              y1="62"
              x2="30"
              y2="44"
              strokeWidth="5"
              strokeLinecap="round"
              className="stroke-foreground/35"
            />
          ))}
        {sc.poles && pole(a.ha2, false)}
        {sc.gear === "medball" &&
          at(
            gearAt,
            <g data-gear="medball">
              <circle
                r="6"
                className={isHuman ? undefined : "fill-foreground"}
                fill={isHuman ? IRON : undefined}
                stroke={isHuman ? IRON_EDGE : undefined}
                strokeWidth={isHuman ? 0.6 : undefined}
              />
              <path
                d="M-6 0 Q0 2.6 6 0"
                fill="none"
                strokeWidth="0.5"
                stroke={isHuman ? IRON_EDGE : undefined}
                className={isHuman ? undefined : "stroke-card"}
              />
            </g>,
          )}
        {deepBar && at(gearAt, <Barbell id={gid} layer="far" />)}
        {deepLat && at(gearAt, <LatBar layer="far" />)}
        <g data-figure="">
          {body === "human" ? (
            view === "front" ? (
              <FrontBody
                a={a}
                regions={regions}
                t={t}
                grip={grip}
                armSide={sc.a.el[0] >= sc.a.sh[0] ? 1 : -1}
                legSide={sc.a.kn[0] >= sc.a.hip[0] ? 1 : -1}
              />
            ) : (
              <HumanBody
                a={a}
                face={faceOf(sc.a, sc.b, sc.chest, sc.mid)}
                regions={regions}
                t={t}
                grip={grip}
                floor={sc.floorAt ?? 91}
                pointedFeet={sc.pointedFeet}
              />
            )
          ) : (
            <>
              {seg("hip", "kn2", 9, "thigh", true)}
              {seg("kn2", "ft2", 6.5, "shin", true)}
              {seg("sh", "el2", 6.5, "upper", true)}
              {seg("el2", "ha2", 5, "fore", true)}
              {(["ft2"] as J[]).map((f) => (
                <path
                  key={f}
                  d={`M${a[f][0] - 2.4} ${a[f][1] + 1.4} Q${a[f][0] - 2.6} ${a[f][1] - 2.4} ${a[f][0] + 0.5} ${a[f][1] - 2} L${a[f][0] + 5.2} ${a[f][1] - 0.2} Q${a[f][0] + 6.4} ${a[f][1] + 1.4} ${a[f][0] + 5} ${a[f][1] + 1.6} Z`}
                  className="fill-muted-foreground"
                />
              ))}
              <path d={limbPath(a.sh, a.head, 5.5, 4.6, 5, 0.5)} className="fill-foreground" />
              {seg("sh", "hip", 15, "torso")}
              {seg("hip", "kn", 10, "thigh")}
              {seg("kn", "ft", 7, "shin")}
              <path
                d={`M${a.ft[0] - 2.4} ${a.ft[1] + 1.4} Q${a.ft[0] - 2.6} ${a.ft[1] - 2.4} ${a.ft[0] + 0.5} ${a.ft[1] - 2} L${a.ft[0] + 5.2} ${a.ft[1] - 0.2} Q${a.ft[0] + 6.4} ${a.ft[1] + 1.4} ${a.ft[0] + 5} ${a.ft[1] + 1.6} Z`}
                className="fill-foreground"
              />
              {seg("sh", "el", 7, "upper")}
              {seg("el", "ha", 5.5, "fore")}
              <circle
                cx={a.sh[0]}
                cy={a.sh[1] + 1.2}
                r="4.4"
                className={sc.work.includes("upper") ? "fill-foreground" : "fill-foreground"}
              />
              {sc.work.includes("upper") && (
                <circle
                  cx={a.sh[0]}
                  cy={a.sh[1] + 1.2}
                  r="4.4"
                  className="fill-coral"
                  opacity={0.25 + 0.75 * t}
                />
              )}
              <circle cx={a.ha[0]} cy={a.ha[1]} r="2.3" className="fill-foreground" />
              <ellipse rx="5" ry="6" cx={a.head[0]} cy={a.head[1]} className="fill-foreground" />
            </>
          )}
        </g>
        {/* A band from under the foot runs up the near side of the body, in front of it. */}
        {!sc.bandBetween &&
          bandFront &&
          bandLines(sc, su, a).map(([p, q], i) => (
            <line
              key={`band${i}`}
              data-band=""
              x1={p[0]}
              y1={p[1]}
              x2={q[0]}
              y2={q[1]}
              strokeWidth="1.4"
              className="stroke-coral/70"
            />
          ))}
        {sc.hipLever && hipLever(a)}
        {sc.poles && pole(a.ha, true)}
        {sc.gear === "plate" && isHuman && at(gearAt, <Plate id={gid} />)}
        {sc.gear === "plate" &&
          !isHuman &&
          at(
            gearAt,
            <g data-gear="plate">
              <ellipse
                rx="2.4"
                ry="6.8"
                className={isHuman ? undefined : "fill-foreground"}
                fill={isHuman ? IRON : undefined}
                stroke={isHuman ? IRON_EDGE : undefined}
                strokeWidth={isHuman ? 0.8 : undefined}
              />
              <ellipse rx="0.7" ry="1.8" className="fill-card" />
            </g>,
          )}
        {sc.jumpRope && jumpRope()}
        {deepBar && (
          <>
            {at(gearAt, <Barbell id={gid} layer="bar" />)}
            {gripHand}
            {at(gearAt, <Barbell id={gid} layer="near" />)}
          </>
        )}
        {sc.gear === "barbell" &&
          !deepBar &&
          at(
            gearAt,
            body === "human" ? (
              <g>
                <ellipse cx="-2.2" cy="-1.4" rx="2.4" ry="7.2" fill={IRON} opacity="0.7" />
                <path
                  d="M-2.2 -1.4 L2.2 1.4"
                  stroke={IRON_EDGE}
                  strokeWidth="1.3"
                  strokeLinecap="round"
                />
                <ellipse
                  cx="2.2"
                  cy="1.4"
                  rx="2.7"
                  ry="7.6"
                  fill={IRON}
                  stroke={IRON_EDGE}
                  strokeWidth="0.8"
                />
                <ellipse cx="2.2" cy="1.4" rx="0.8" ry="2.0" className="fill-card" />
              </g>
            ) : (
              <g>
                <circle r="8" className="fill-foreground" />
                <circle r="2.2" className="fill-card" />
              </g>
            ),
          )}
        {sc.gear === "dumbbell" && isHuman && at(gearAt, <Dumbbell id={gid} angle={bellTurn} />)}
        {sc.gear === "dumbbell" &&
          !isHuman &&
          at(
            gearAt,
            <g data-gear="dumbbell" className="fill-foreground">
              <rect x="-6" y="-2" width="12" height="4" rx="1" />
              <rect x="-7" y="-4.5" width="4" height="9" rx="1.5" />
              <rect x="3" y="-4.5" width="4" height="9" rx="1.5" />
            </g>,
          )}
        {sc.gear === "kettlebell" &&
          isHuman &&
          at(
            gearAt,
            <Kettlebell
              id={gid}
              bellX={bellX}
              bellY={bellY}
              handleTop={handleTop}
              handleLow={handleLow}
            />,
          )}
        {sc.gear === "kettlebell" &&
          !isHuman &&
          at(
            gearAt,
            <g data-gear="kettlebell">
              <circle cx={bellX} cy={bellY} r="4.5" className="fill-foreground" />
              <path
                d={`M-2.5 ${handleLow.toFixed(2)} V${handleTop.toFixed(2)} H2.5 V${handleLow.toFixed(2)}`}
                fill="none"
                strokeWidth="1.4"
                className="stroke-foreground"
              />
            </g>,
          )}
        {/* The fist closes round a dumbbell's or kettlebell's handle: drawn again over it. */}
        {/^(dumbbell|kettlebell)$/.test(sc.gear) && gripHand}
        {deepLat && (
          <>
            {at(gearAt, <LatBar layer="near" />)}
            {gripHand}
          </>
        )}
        {sc.gear === "cable" &&
          isHuman &&
          !latBar &&
          at(gearAt, <CableHandle kind={rope ? "rope" : "handle"} />)}
        {sc.gear === "cable" &&
          !deepLat &&
          !(isHuman && !latBar) &&
          at(
            gearAt,
            rope ? (
              <g className="stroke-foreground" strokeWidth="1.2" strokeLinecap="round" fill="none">
                <path d="M0 -2 L-2.5 3" />
                <path d="M0 -2 L2.5 3" />
              </g>
            ) : latBar ? (
              <rect x="-9" y="-0.9" width="18" height="1.8" rx="0.9" className="fill-foreground" />
            ) : (
              <path
                d="M-2.5 -2.5 L2.5 -2.5 L1.5 2 L-1.5 2 Z"
                fill="none"
                strokeWidth="1.1"
                className="stroke-foreground"
              />
            ),
          )}
        {sc.gear === "cable" && sc.dualCable && isHuman && (
          <g transform={`translate(${a.ha2[0]} ${a.ha2[1]})`}>
            <CableHandle kind="handle" />
          </g>
        )}
        {sc.gear === "cable" && sc.dualCable && !isHuman && (
          <path
            transform={`translate(${a.ha2[0]} ${a.ha2[1]})`}
            d="M-2.5 -2.5 L2.5 -2.5 L1.5 2 L-1.5 2 Z"
            fill="none"
            strokeWidth="1.1"
            className="stroke-foreground"
          />
        )}
        {sc.gear === "wheel" &&
          at(
            gearAt,
            <g>
              <circle
                r="5"
                className={isHuman ? undefined : "fill-foreground"}
                fill={isHuman ? IRON : undefined}
                stroke={isHuman ? IRON_EDGE : undefined}
                strokeWidth={isHuman ? 0.6 : undefined}
              />
              <circle r="1.6" className="fill-card" />
            </g>,
          )}
        {sc.parallettes && parallette(sc.a.ha, true)}
        {su.gear === "band" && sc.bandBetween && (
          <line
            x1={a.ha2[0]}
            y1={a.ha2[1]}
            x2={a.ha[0]}
            y2={a.ha[1]}
            strokeWidth="1.4"
            strokeLinecap="round"
            className="stroke-coral/80"
          />
        )}
        {moved &&
          (() => {
            // Pilen ritas vid sidan av rörelsebanan, på den sida som är längst från kroppen, så den aldrig skär genom figuren.
            const s0 = sc.a[gearAt],
              s1 = sc.b[gearAt];
            const dx = s1[0] - s0[0],
              dy = s1[1] - s0[1],
              len = Math.hypot(dx, dy) || 1;
            let nx = -dy / len,
              ny = dx / len;
            const mx = (s0[0] + s1[0]) / 2,
              my = (s0[1] + s1[1]) / 2;
            const body = [sc.a.sh, sc.a.hip, sc.b.sh, sc.b.hip, sc.a.head, sc.b.head];
            const cx = body.reduce((s, p) => s + p[0], 0) / body.length,
              cy = body.reduce((s, p) => s + p[1], 0) / body.length;
            if (nx * (mx - cx) + ny * (my - cy) < 0) {
              nx = -nx;
              ny = -ny;
            }
            // The human figure is fuller, so its arrow sits further out and stays above the floor.
            const off = isHuman ? 16 : 10,
              cl = (v: number) => Math.min(96, Math.max(4, v)),
              cy2 = (v: number) => (isHuman ? Math.min(84, cl(v)) : cl(v));
            const x1 = cl(s0[0] + dx * 0.15 + nx * off),
              y1 = cy2(s0[1] + dy * 0.15 + ny * off);
            const x2 = cl(s0[0] + dx * 0.85 + nx * off),
              y2 = cy2(s0[1] + dy * 0.85 + ny * off);
            return (
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                strokeWidth="1"
                strokeDasharray="1.5 1.5"
                className="stroke-coral"
                opacity="0.8"
                markerEnd="url(#arrow)"
              />
            );
          })()}
        <StepLabel key={sc.labels[phase]} text={sc.labels[phase]} />
      </svg>
      <div className="grid grid-cols-3 gap-1.5 px-2 pb-2">
        <button
          type="button"
          onClick={() => setPlaying((p) => !p)}
          aria-pressed={playing}
          className={`flex h-11 items-center justify-center gap-1.5 rounded-xl text-sm font-semibold transition-colors ${playing ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}
        >
          {playing ? (
            <Pause className="h-4 w-4" aria-hidden />
          ) : (
            <Play className="h-4 w-4" aria-hidden />
          )}
          {playing ? "Paus" : "Spela"}
        </button>
        {(["Start", "Topp"] as const).map((l, i) => (
          <button
            key={l}
            type="button"
            onClick={() => setPhase(i as 0 | 1)}
            className={`h-11 rounded-xl text-sm font-semibold transition-colors ${!playing && phase === i ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}
          >
            {l}
          </button>
        ))}
      </div>
      <p className="px-3 pb-3 text-xs text-muted-foreground">
        Primär muskel: <span className="font-semibold text-foreground">{su.primary}</span>
        {" · Muskeln lyser när den arbetar"}
      </p>
    </div>
  );
}
