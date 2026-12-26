# Apple Watch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Sköt ett pass som startats på iPhone från klockan, med telefonen låst, utan förlorade eller dubbla set.

**Architecture:** Webbappen äger passet. Klockan har en kopia och skickar absoluta ändringar med stigande nummer. iPhones Swift-del lägger dem i en kö på disk tills webbappen har sparat dem och bekräftat numret.

**Tech Stack:** TypeScript/React, Capacitor 8, Swift 5, SwiftUI, WatchConnectivity, HealthKit, UserNotifications.

**Spec:** `docs/superpowers/specs/2026-12-26-apple-watch-design.md`

## Global Constraints

- iOS 15.0 är lägsta version för appen, watchOS 10.0 för klockan. Inga nya npm-paket.
- Bundle-id för klockan: `com.aequiv.app.watchkitapp`. Pluginet heter `WatchBridge`, aldrig `Health`.
- Puls skickas aldrig till telefonens webbvy eller molnet.
- Gratis: set, vila, spara i Hälsa. PRO: puls och kalorier under passet samt sammanfattning.
- All text på svenska. Webben och Android ska fungera som i dag.
- `CapApp-SPM` ändras inte för hand.

## Kontraktet (JSON-strängar över bryggan)

```ts
type WatchEvent =
  | { seq: number; workoutId: string; type: "set"; exercise: number; name: string; set: number;
      reps?: number; timeSec?: number; kg?: number; done: boolean }
  | { seq: number; workoutId: string; type: "rest"; exercise: number; endsAt: number | null }
  | { seq: number; workoutId: string; type: "finish"; minutes: number }
  | { seq: number; workoutId: string; type: "stop" };

interface WatchSnapshot {
  rev: number; ack: number; workoutId: string; title: string; kind: WorkoutKind;
  status: "planerat" | "klart"; pro: boolean;
  rest: { exercise: number; endsAt: number } | null;
  exercises: { name: string; restSec: number; timed: boolean; showKg: boolean; perHand: boolean;
    rows: { label: string; reps?: number; timeSec?: number; kg?: number; done: boolean }[] }[];
}
```

`seq` och `rev` är `max(nu i ms, föregående + 1)`, så att de stiger även efter ominstallation. `endsAt` är ms sedan 1970. `ios/App/AequivWatch/Fixtures/snapshot.json` är facit som både vitest och Swift-testet läser.

## Review Focus

- En sen dubblett efter att setet bockats ur på telefonen: setet förblir urbockat (Task 2).
- Kallstart med äldre molnkopia: klockans set finns kvar (Task 1).
- Full lagring: ändringen bekräftas inte och ligger kvar i kön (Task 2).
- Direktmeddelande med ändring 4 och 5 kommer före den köade 4: båda tillämpas en gång (Task 2 och 4).
- Ögonblicksbild från telefonen som saknar klockans senaste set: setet syns kvar på klockan (Task 5).

---

### Task 1: Nyaste passet vinner i molnsynken

**Files:** Modify `src/lib/balans.ts`, `src/lib/cloudmerge.ts`, `src/routes/traning.tsx` · Test `src/test/cloudmerge.test.ts`

**Interfaces — Produces:** `Workout.updatedAt?: number`, `Workout.watchSeq?: number`, `touch(w: Workout, now?: number): Workout` och `update(fn): boolean` (sant när skrivningen till `localStorage` lyckades) i `balans.ts`. `mergeWorkouts(remote, local): Workout[]` i `cloudmerge.ts`.

- [ ] Test: lokal `updatedAt: 2` slår moln `1`, moln `2` slår lokal `1`, lokal med tid slår moln utan tid, båda utan tid ger molnet, lika tid ger molnet.
- [ ] Kör `npx vitest run src/test/cloudmerge.test.ts`, ska falla.
- [ ] Implementera. `patch` i `traning.tsx` går via `touch`.
- [ ] Kör testet, ska passera. Commit.

### Task 2: Klockans ändringar läggs på passet

**Files:** Create `src/lib/watchEvents.ts` (ren logik) · Test `src/test/watch-events.test.ts` · Create `ios/App/AequivWatch/Fixtures/snapshot.json`

**Interfaces — Produces:** `parseEvents(raw: string[]): WatchEvent[]` (kastar ogiltiga tal och okända typer, sorterar på `seq`), `applyWatchEvents(workouts: Workout[], events: WatchEvent[], now: number): Workout[]`, `buildSnapshot(w: Workout, o: { rev: number; ack: number; pro: boolean; rest: WatchSnapshot["rest"] }): WatchSnapshot`.

- [ ] Tester: set markeras med reps och kg · samma händelse två gånger ger samma resultat · `seq` ≤ `watchSeq` hoppas över efter urbockning · omkastad ordning sorteras · fel plats men rätt namn hittar övningen · saknad övning läggs till · borttaget set fylls på (högst 50 rader) · `finish` sätter `status: "klart"` och `durationMin` men rör inte ett redan klart pass · okänt pass lämnar listan orörd · `NaN`, negativa tal och trasig JSON kastas · `buildSnapshot` är lika med fixturen.
- [ ] Kör, ska falla. Implementera med `setRows`, `withRows`, `setLabels`, `isDumbbell` och `touch`. Kör, ska passera. Commit.

### Task 3: Vila mot sluttid, och bryggan i webbappen

**Files:** Modify `src/lib/rest.ts`, `src/routes/traning.tsx`, `src/routes/__root.tsx` · Create `src/lib/watch.ts` · Test `src/test/rest.test.ts`, `src/test/watch.test.ts`

**Interfaces — Produces:**
- `rest.ts`: `ActiveRest { workoutId: string; exercise: number; endsAt: number }`, `setActiveRest(r: ActiveRest | null, from?: "watch"): void`, `getActiveRest(now?)` (null när tiden gått ut), `subscribeRest(cb)`, `restLeft(r, now): number`. Sparas i `localStorage` `aequiv:rest`.
- `watch.ts`: `startWatch(): void`, `startOnWatch(w: Workout): Promise<void>`, `watchAvailable(): Promise<boolean>`, `drainWatch(): Promise<void>`.
- Pluginet: `status(): { available }`, `start({ json, kind, pro })`, `send({ json })`, `pending(): { events: string[] }`, `ack({ seq })`, `scheduleRest({ endsAt })`, `cancelRest()`, händelsen `events`.

- [ ] Tester för `rest`: 90 s vila visar 30 efter 60 s även utan tick · utgången vila är null.
- [ ] Tester för `watch` med låtsasplugin: `ack` anropas efter lyckad skrivning · `ack` anropas inte när `localStorage.setItem` kastar · ändring av passet skickar ny ögonblicksbild med högre `rev` · klart pass skickas en sista gång · vila från klockan schemalägger ingen notis.
- [ ] Implementera. `RestTimer` läser den delade vilan. Toasten visas bara om vilan tog slut medan vyn var framme.
- [ ] Knappen "Starta på klockan" i `ActiveWorkout`, bara när `watchAvailable()` och passet inte är klart eller tomt. Utan PRO visas en rad under: "Puls och sammanfattning ingår i PRO", som öppnar `Paywall`.
- [ ] Kör alla vitest, `tsc` och `eslint`. Commit.

### Task 4: iPhone-delen

**Files:** Create `ios/App/App/EventQueue.swift`, `ios/App/App/WatchLink.swift`, `ios/App/App/WatchBridgePlugin.swift`, `ios/App/WatchTests/main.swift` · Modify `AppDelegate.swift`, `AppViewController.swift`, `SceneDelegate.swift`, `Info.plist`, `App.entitlements`, `project.pbxproj`, `package.json`

**Interfaces — Produces:** `EventQueue(file: URL)` med `add([String])`, `pending: [String]`, `ack(Int64)`. Den tar bort dubbletter på `seq`, sorterar och minns senaste bekräftade nummer på disk. `WatchLink.shared` är `WCSessionDelegate` och aktiveras i `didFinishLaunching`.

- [ ] Swift-test (körs med `npm run test:watch-swift`, som kompilerar med `swiftc` på Mac): `[4,5]` följt av `4` och `5` ger `4,5` · efter `ack(5)` tas `4` inte emot · kön finns kvar när filen öppnas igen.
- [ ] Implementera kön, mottagaren och pluginet. Kön skrivs atomiskt till Application Support, läsbar efter första upplåsningen.
- [ ] `scheduleRest` gör inget när `WCSession.default.isReachable`.
- [ ] `SceneDelegate` skapar `AppViewController()`, som registrerar pluginet.
- [ ] Bygg för simulatorn. I appen: pluginet svarar, svep bakåt fungerar, sidan studsar inte. Commit.

### Task 5: Klockappen

**Files:** Create i `ios/App/AequivWatch/`: `AequivWatchApp.swift`, `WorkoutModel.swift` (bara Foundation), `WorkoutStore.swift`, `HealthSession.swift`, `Views.swift`, `Info.plist`, `AequivWatch.entitlements`, `Assets.xcassets` · Modify `project.pbxproj`, `ios/App/WatchTests/main.swift`

**Interfaces — Produces:** `WorkoutModel` (Codable) med `receive(_ s: Snapshot)`, `complete(exercise:set:)`, `undo(exercise:set:)`, `edit(exercise:set:reps:timeSec:kg:)`, `setRest(exercise:endsAt:)`, `finish(minutes:)`, `stop()` och `current: (exercise: Int, set: Int)?`.

- [ ] Swift-tester: fixturen avkodas · obekräftade ändringar ligger kvar ovanpå en äldre ögonblicksbild · `ack` rensar kön · lägre `rev` ignoreras · markerat set startar vila med övningens `restSec` · sista setet ger `current == nil` · modellen överlever att sparas och läsas.
- [ ] Implementera modellen, lagringen, WatchConnectivity (`transferUserInfo` per ändring och `sendMessage` med alla obekräftade), HealthKit och vyerna enligt skisserna i specen.
- [ ] Mål i Xcode-projektet, inbäddat i `Watch/`. Bygg för `generic/platform=iOS` utan signering, ska passera. Commit.

### Task 6: Texter och dokument

**Files:** Modify `src/routes/integritet.tsx`, `marketing/integritet.html`, `store/privacy-answers-sv.md`, `docs/release.md`, `STATUS.md`, `DECISIONS.md`, `CHANGELOG.md`

- [ ] Hälsodata-avsnittet: klockan sparar passet i Hälsa, PRO visar puls och kalorier, och inget av det skickas till oss.
- [ ] `docs/release.md`: provlistan från specen, klockans skärmbilder, kontroll av Apples riktlinje 3.2.2. Commit.

### Task 7: Slutkontroll

- [ ] Vitest, `tsc`, `eslint`, Swift-testerna, `npm run build:native`, bygge för iPhone. Granska diffen. Ägaren provar på riktig telefon och klocka.
