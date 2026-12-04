# Övningsfiguren: utseendet — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The exercise figure's working muscles, body, hands, feet and equipment look crafted ("wow") without changing a single pose.

**Architecture:** The skeleton, scenes and `poseAt` stay as they are. Only the rendering changes:

- `figureKit.tsx` gains the muscle, definition and shoe drawing.
- `HumanFigure.tsx` (side view) and `FrontFigure.tsx` (front view) use the new drawing.
- The equipment moves from `ExerciseDemo.tsx` into a new `figureGear.tsx`.

**Tech Stack:** React 19 SVG, Vitest + Testing Library (jsdom), TypeScript strict.

**Spec:** `docs/superpowers/specs/2026-12-03-figure-look-design.md`

## Global Constraints

- Filters per figure with every muscle lit: at most 30 (side view) and 36 (front view). Elements: at most 432 (side view) and 448 (front view).
- These stay as they are:
  - the outline group `stroke="rgba(0,0,0,0.32)"` with the nine near parts in order (`figure-hip.test.tsx`)
  - every `data-gear`
  - `data-figure`, `data-band`, `data-machine` and `data-pad`
  - the kettlebell `circle` and its handle `path` with `V` commands
- Body colours come from `SKIN`, `SKIN_FAR`, `HAIR` and `IRON`, plus `#000` and `#fff` overlays. Muscles keep their class (`fill-coral` or the body map's `paint` class).
- Poses, scenes and `poseAt` do not change. `npm run test`, `npm run lint` and `npx tsc --noEmit -p .` pass before every commit.
- Commit and push only on `feat/figure-look`. Never commit `src/routes/dev-ovningar.tsx` or `src/routeTree.gen.ts`. No merge.

## Review Focus

1. Frame rate on iPhone: filter and element counts within the budget. Covered by Task 1, test "håller sig inom budgeten".
2. The body map (`BodyFigure`) keeps a separate colour per muscle. Covered by Task 1, test "kroppskartan behåller sina färger".
3. Lying, upside-down and seated figures: fibres and the lines between muscles stay inside the body in every pose. Covered by the Task 1 and Task 2 sweeps over all exercises.
4. The far side stays darker than the near side: a far muscle glows weaker than a near one. Covered by Task 1.
5. Light theme: no hard-coded light colours on the body. Covered by Task 2, test "figuren använder temats färger".

---

### Task 1: Arbetande muskler

**Files:**

- Modify: `src/components/figureKit.tsx`: `renderMuscle` and new `muscleShape`; the `mshade` gradient goes in `figureFilters`.
- Modify: `src/components/HumanFigure.tsx`: `muscle()`.
- Modify: `src/components/FrontFigure.tsx`: `limbMuscle`, and the torso muscles as anatomical shapes. The abs become 6 blocks and the chest 2 pectorals.
- Create: `src/test/svgShapes.ts`. Move `outlines`, `inside` and the path parser out of `figure-hip.test.tsx` into it.
- Test: `src/test/figure-muscles.test.tsx`

**Interfaces:**

- Produces:
  - `export type MuscleShape = { region: string; host: string; fibers: string }`
  - `export function muscleShape(p: P, q: P, face: number, prof: Profile, host: Profile, opts?: PartOpts): MuscleShape`
  - `export function renderMuscle(uid: string, key: string, m: MuscleShape, opacity: number, cls: string | undefined, region: Region): ReactNode`, which renders `<g data-muscle={region}>`. It contains:
    - a blurred glow
    - a crisp `path` with the class
    - a `path` filled with `url(#…mshade)`
    - a `path data-fibers` that is clipped to the muscle
- Produces from `svgShapes.ts`:
  - `pathPoints(d: string): P[]`
  - `outlines(html: string): P[][]`
  - `inside(q: P, poly: P[]): boolean`

- [ ] **Step 1: Write the tests** in `figure-muscles.test.tsx`:
  - "en arbetande muskel är en skarp form": `[data-muscle="quads"]` has a `path.fill-coral` without `filter`.
  - "muskeln har ljus, skugga och fibrer": a path with `fill^="url(#"` ending in `mshade)`, plus `[data-fibers]` with at least 2 `M`.
  - "fibrerna ligger inne i muskeln": sweep over all side views at t ∈ {0, 0.5, 1}, quads and biceps. Every fibre point lies inside the crisp path's polygon, with a tolerance of 0.35.
  - "muskeln lyser starkare i slutet av repetitionen": the crisp opacity at t=1 is greater than at t=0.
  - "bortre sidans muskel lyser svagare än den nära": far quads opacity is less than near.
  - "framifrån är magen sex rutor och bröstet två muskler": `[data-muscle="abs"] [data-block]` has 6 elements, and `[data-muscle="chest"]` has 2 crisp paths.
  - "kroppskartan behåller sina färger": `FrontBody` with `paint` gives the paint class inside `[data-muscle="chest"]` and `[data-muscle="quads"]`.
  - "håller sig inom budgeten": every region lit, `filter=` and element counts within the budget (Global Constraints).
- [ ] **Step 2: Run** `npx vitest run src/test/figure-muscles.test.tsx`. Expected: FAIL, because `data-muscle` is missing. The budget test passes already; it is a guard.
- [ ] **Step 3: Implement.**
  - Fibres run at 1/3 and 2/3 across the profile (offset `f − s·(f + b)`), through the muscle's rows, as open Catmull-Rom curves.
  - `mshade` is a shared `objectBoundingBox` gradient from top left (white 0.32) to bottom right (black 0.28).
  - The glow takes 0.45 of the opacity. One blur per muscle, as before.
- [ ] **Step 4: Run the test file, then the whole suite.** Expected: PASS. The `figure-hip.test.tsx` tests still pass with the moved helpers.
- [ ] **Step 5: Review in screenshots** (squat, bench press, biceps curls, side raise from the front). Then commit `Exercise figure: crisp anatomical muscles that light up with the rep`.

### Task 2: Skulpterad kropp

**Files:**

- Modify: `src/components/figureKit.tsx`: `renderMass` takes `defs` (definition curves inside the existing blur group, so there are no new filters), plus a stronger rim stop.
- Modify: `src/components/HumanFigure.tsx`: the profiles (TORSO, UPPER, FORE, THIGH, SHIN) and the definition curves.
- Modify: `src/components/FrontFigure.tsx`: the same.
- Test: `src/test/figure-sculpt.test.tsx`

**Interfaces:**

- Consumes `svgShapes.ts`.
- Produces:
  - `export type DefCurve = { pts: [number, number][]; tone: "groove" | "high" }`. Each point is `[u, offset]` along a bone.
  - `export function defPath(p: P, q: P, face: number, pts: [number, number][]): string`
  - `renderMass(uid, key, pieces, { …, defs?: string[] })`. Each def is rendered as `path[data-def]`.

- [ ] **Step 1: Write the tests:**
  - "kroppen har muskelgränser i ljuset": at least 8 `[data-def]` from the side and 8 from the front.
  - "muskelgränserna håller sig inne i kroppen": sweep over all side views at t ∈ {0, 0.5, 1}. Every def point lies inside some near-side outline polygon (tolerance 0.3).
  - "figuren använder temats färger": every `fill`/`stroke` in the figure is a `var(…)`, `color-mix(…)`, `url(#…)`, `none`, `#000`, `#fff` or `rgba(0,0,0,…)`.
  - The budget from Task 1 still holds.
- [ ] **Step 2: Run.** Expected: FAIL, because `data-def` is missing.
- [ ] **Step 3: Implement.**
  - Grooves: under the pectoral, the deltoid against the biceps and triceps, the quads against the hamstrings, the lower edge of the calf, the glute fold, the shoulder blade.
  - Highlights: the deltoid, the pectoral, the quads and the calf.
  - The profile changes are checked against screenshots, and the hip tests must keep passing.
- [ ] **Step 4: Run the whole suite.** Expected: PASS.
- [ ] **Step 5: Screenshots, then commit** `Exercise figure: a sculpted body, defined by light`.

### Task 3: Skor och händer som greppar

**Files:**

- Modify: `src/components/figureKit.tsx`:
  - `hand()`: with grip `fist`, the hand is centred on `ha` and the wrist sits 1.8 back along the forearm.
  - the shoe outline replaces `FOOT`
  - `shoe()`
- Modify: `src/components/HumanFigure.tsx`. The forearm ends at the wrist when the grip is `fist`.
- Modify: `src/components/FrontFigure.tsx`. The front-view shoe gets a sole.
- Test: `src/test/figure-hands-feet.test.tsx`

**Interfaces:**

- Produces:
  - `export function shoe(kn: P, ft: P, face: number, floor: number, pointed?: boolean): { d: string; sole: string; collar: string }`
  - `footPoints` keeps its signature and returns the shoe outline.
  - `export const WRIST = 1.8`

- [ ] **Step 1: Write the tests:**
  - "stången går genom näven": for bench press, deadlift, lat pulldown and biceps curls at t ∈ {0, 0.5, 1}, `ha` lies inside the near hand's outline (the ninth part), at least 1.2 from its edge.
  - "skon har en sula som står på golvet": for a standing figure, there are 2 `[data-sole]`. The lowest point is within `floor + SOLE ± 0.1`.
  - "framifrån har skorna sulor": 2 `[data-sole]`.
- [ ] **Step 2: Run.** Expected: FAIL. The bar sits at the wrist today (0.6 from the edge), and there are no soles.
- [ ] **Step 3: Implement.** The existing foot tests in `figure-quality.test.ts` are the floor guard and must pass unchanged.
- [ ] **Step 4: Run the whole suite.** Expected: PASS.
- [ ] **Step 5: Screenshots, then commit** `Exercise figure: hands that grip and shoes`.

### Task 4: Utrustning

**Files:**

- Create: `src/components/figureGear.tsx`, with `GearDefs`, `Barbell`, `Dumbbell`, `Kettlebell`, `Bench` and `CableTower`, plus the lat-pulldown bar.
- Modify: `src/components/ExerciseDemo.tsx`, which uses them in the human figure. The classic figure (`body !== "human"`) keeps its old look.
- Test: `src/test/figure-gear.test.tsx`

**Interfaces:**

- Produces the components above. The markers are:
  - `data-gear="barbell" | "dumbbell" | "bench" | "tower"`
  - `[data-head]`, `[data-leg]` and `[data-pulley]` inside them
  - the existing markers are kept

- [ ] **Step 1: Write the tests:**
  - "skivstångens vikt har kant och nav": bench press, `[data-gear="barbell"]` has at least 3 `ellipse`.
  - "hanteln har två huvuden": shoulder press with dumbbells, 2 `[data-head]`.
  - "bänkens ben står på golvet": bench press, every `[data-leg]` ends at y 93 ± 0.5.
  - "kabeltornet har trissa och viktmagasin": lat pulldown, `[data-pulley]` and 6 plates.
- [ ] **Step 2: Run.** Expected: FAIL, because the markers are missing.
- [ ] **Step 3: Implement**, with graphite and a metallic sheen from `GearDefs`. The coral weight plates in the tower that lift keep their colour.
- [ ] **Step 4: Run the whole suite.** Expected: PASS. The kettlebell tests are unchanged.
- [ ] **Step 5: Screenshots, then commit** `Exercise figure: equipment with weight and shine`.

### Task 5 (if there is time): Tempo

Lowering is slower than lifting. It needs, per scene, a statement of which half lowers the weight. Leave it out if time runs short; that is a ruling in the ledger.

### Task 6: Granskning och testversion

- [ ] Take after-screenshots of the showcase sets with the same `hshot` parameters, build a before/after page in the scratchpad, and open it in Safari.
- [ ] Build review build 1.0 (7) in a clean worktree of `feat/figure-look` with PR #49 (`4b6b327`) merged, then `npm run build:native`. Archive with `CURRENT_PROJECT_VERSION=7` and install on the iPhone.
- [ ] Write a short Swedish summary for the owner.
