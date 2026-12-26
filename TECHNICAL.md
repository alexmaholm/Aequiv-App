# TECHNICAL

AEQUIV är en lokal-först svensk mobilapp för träning, nutrition och återhämtning.

## Stack
TanStack Start, React, Tailwind, Drizzle, Supabase (auth och `user_state`), Capacitor (iOS och Android), RevenueCat (butikskop), Google Gemini (AI). Tester med Vitest, lint med ESLint, formatering med Prettier.

## Kommandon (`package.json`)
`dev`, `build`, `build:native` (bygger `native-dist/` och kör `cap sync`), `test`, `lint`, `format`, `figure3d:test` (kräver Blender). Lockfilen är `bun.lock`.

## Struktur
- `src/lib/`: affärsregler (`balans.ts`, `habits.ts`, `tiers.ts`, `cloudsync.ts`, `gemini.server.ts`, `purchases.ts`)
- `src/routes/`, `src/components/`: gränssnitt och sidor
- `src/test/`: tester. Ändrar du regler i `src/lib/` ska ett test läggas till eller uppdateras
- `drizzle/`: schema och migreringar. `supabase/`: konfiguration
- `ios/`, `android/`: native projekt. `tools/figure3d/`: Blender-verktyg för övningsklippen, guide i dess `README.md`
- `src/assets/clips/`: en film och en stillbild per klipp. `src/lib/exerciseClips.ts` avgör vilken övning som visar vilket
- `docs/release.md`: publicering i App Store och Google Play

## Miljövariabler
`GEMINI_API_KEY` och Supabase-variabler. Värden hör inte hemma i repot. Appen kör lokalt utan Supabase-variabler (`REVIEW.md`).

## Krav
Node enligt `.nvmrc` om filen finns i grenen. Okänt annars.
