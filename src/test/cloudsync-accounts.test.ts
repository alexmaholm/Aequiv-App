import { beforeEach, describe, expect, it, vi } from "vitest";
import type { State, Workout } from "@/lib/balans";

/** A small `user_state` table with the same conditional writes as the real one. */
const cloud = vi.hoisted(() => ({
  rows: new Map<string, { data: unknown; updated_at: string }>(),
  offline: false,
  n: 0,
  auth: null as null | ((e: string, s: unknown) => void),
}));

/** Postgres jsonb returns keys in its own order. */
const jsonb = (v: unknown): unknown =>
  Array.isArray(v)
    ? v.map(jsonb)
    : v && typeof v === "object"
      ? Object.fromEntries(
          Object.entries(v)
            .sort(([a], [b]) => (a < b ? 1 : -1))
            .map(([k, x]) => [k, jsonb(x)]),
        )
      : v;

vi.mock("@/integrations/supabase/client", () => ({
  supabaseConfigured: true,
  supabase: {
    from: () => {
      let op = "";
      let body: { data?: unknown; user_id?: string } = {};
      const where: Record<string, string> = {};
      const run = () => {
        if (cloud.offline) return { data: null, error: { message: "offline" } };
        const id = body.user_id ?? where["user_id"]!;
        const row = cloud.rows.get(id);
        if (op === "read") return { data: row ?? null, error: null };
        if (op === "insert" ? row : !row || row.updated_at !== where["updated_at"])
          return { data: [], error: op === "insert" ? { message: "duplicate" } : null };
        const next = {
          data: jsonb(JSON.parse(JSON.stringify(body.data))),
          updated_at: `v${++cloud.n}`,
        };
        cloud.rows.set(id, next);
        return { data: [next], error: null };
      };
      const q = {
        select: () => ((op ||= "read"), q),
        insert: (b: typeof body) => ((op = "insert"), (body = b), q),
        update: (b: typeof body) => ((op = "update"), (body = b), q),
        eq: (k: string, v: string) => ((where[k] = v), q),
        maybeSingle: () => Promise.resolve(run()),
        then: (ok: (v: unknown) => unknown) => Promise.resolve(run()).then(ok),
      };
      return q;
    },
    auth: {
      onAuthStateChange: (cb: (e: string, s: unknown) => void) => {
        cloud.auth = cb;
        return { data: { subscription: { unsubscribe() {} } } };
      },
    },
  },
}));

const settle = () => new Promise((r) => setTimeout(r, 10));

/** Starts the app again: memory is gone, the device storage is kept. */
async function launch() {
  vi.resetModules();
  const balans = await import("@/lib/balans");
  const sync = await import("@/lib/cloudsync");
  sync.startCloudSync();
  return { ...balans, ...sync };
}
async function signIn(id: string, event = "SIGNED_IN") {
  cloud.auth!(event, { user: { id } });
  await settle();
}
const inCloud = (id: string) => cloud.rows.get(id)!.data as State;

const profile = (name: string) => ({ name }) as State["profile"];
const workout = (over: Partial<Workout> = {}): Workout => ({
  id: "w1",
  date: "2026-12-20",
  title: "Ben",
  kind: "styrka",
  durationMin: 30,
  exercises: [],
  status: "planerat",
  ...over,
});

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(console, "warn").mockImplementation(() => {});
  localStorage.clear();
  cloud.rows.clear();
  cloud.offline = false;
});

describe("switching accounts on one device", () => {
  it("never puts one person's data in another person's account", async () => {
    const app = await launch();
    app.update((s) => ({
      ...s,
      profile: profile("Anna"),
      body: [{ date: "2026-12-20", weight: 61 }],
    }));
    await signIn("anna");
    expect(inCloud("anna").body).toHaveLength(1);

    // The session ends without the sign-out button, so the log is still on the device.
    cloud.auth!("SIGNED_OUT", null);
    await signIn("bo");
    expect(app.getState().profile).toBeNull();
    expect(JSON.stringify(inCloud("bo"))).not.toContain("Anna");
    expect(inCloud("bo").body).toEqual([]);
    expect(inCloud("anna").profile?.name).toBe("Anna");
  });

  it("also holds when the app was restarted in between", async () => {
    let app = await launch();
    app.update((s) => ({ ...s, profile: profile("Anna") }));
    await signIn("anna");
    app = await launch();
    await signIn("bo", "INITIAL_SESSION");
    expect(app.getState().profile).toBeNull();
    expect(inCloud("bo").profile).toBeNull();
  });

  it("keeps a log made before the first sign-in", async () => {
    const app = await launch();
    app.update((s) => ({ ...s, workouts: [workout()] }));
    await signIn("anna");
    expect(inCloud("anna").workouts).toHaveLength(1);
  });

  it("does not store the sync notes in the cloud or in the state", async () => {
    const app = await launch();
    app.update((s) => ({ ...s, profile: profile("Anna") }));
    await signIn("anna");
    expect(inCloud("anna")).not.toHaveProperty("_sync");
    expect((await launch()).getState()).not.toHaveProperty("_sync");
  });
});

describe("changes made offline", () => {
  async function offlineSession(change: (s: State) => State) {
    let app = await launch();
    app.update((s) => ({
      ...s,
      profile: profile("Anna"),
      workouts: [workout()],
      habits: { "2026-12-20": { water: 1 } },
      favorites: [{ id: "f1", name: "Gröt", amount: "1", type: "frukost" }],
    }));
    await signIn("anna");
    cloud.offline = true;
    app = await launch();
    await signIn("anna", "INITIAL_SESSION");
    app.update(change);
  }

  it("survive a restart and reach the cloud", async () => {
    await offlineSession((s) => ({
      ...s,
      profile: { ...s.profile!, name: "Anna B" },
      workouts: [workout({ status: "klart" })],
      habits: { "2026-12-20": { water: 6 } },
      favorites: [],
    }));
    cloud.offline = false;
    const app = await launch();
    await signIn("anna", "INITIAL_SESSION");
    for (const s of [app.getState(), inCloud("anna")]) {
      expect(s.workouts[0]?.status).toBe("klart");
      expect(s.habits["2026-12-20"]?.water).toBe(6);
      expect(s.profile?.name).toBe("Anna B");
      expect(s.favorites).toEqual([]);
    }
  });

  it("do not undo newer changes from another phone", async () => {
    await offlineSession((s) => ({ ...s, habits: { "2026-12-20": { water: 2 } } }));
    const row = cloud.rows.get("anna")!;
    cloud.rows.set("anna", {
      data: { ...(row.data as State), workouts: [workout({ status: "klart" })], favorites: [] },
      updated_at: "other-phone",
    });
    cloud.offline = false;
    const app = await launch();
    await signIn("anna", "INITIAL_SESSION");
    expect(app.getState().workouts[0]?.status).toBe("klart");
    expect(app.getState().favorites).toEqual([]);
    expect(app.getState().habits["2026-12-20"]?.water).toBe(2);
  });

  it("are not signed away: saving before sign-out reports that the cloud is unreachable", async () => {
    const app = await launch();
    app.update((s) => ({ ...s, profile: profile("Anna") }));
    await signIn("anna");
    app.update((s) => ({ ...s, habits: { "2026-12-20": { water: 4 } } }));
    cloud.offline = true;
    expect(await app.saveBeforeSignOut()).toBe(false);
    cloud.offline = false;
    expect(await app.saveBeforeSignOut()).toBe(true);
    expect(inCloud("anna").habits["2026-12-20"]?.water).toBe(4);
  });
});

describe("full storage", () => {
  it("reports a change that could not be saved, and does not lose cloud data after a restart", async () => {
    let app = await launch();
    app.update((s) => ({ ...s, profile: profile("Anna") }));
    await signIn("anna");
    const full = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("full", "QuotaExceededError");
    });
    expect(app.update((s) => ({ ...s, workouts: [workout()] }))).toBe(false);
    expect(await app.saveBeforeSignOut()).toBe(true);
    full.mockRestore();
    // The device never stored the workout, but the cloud has it.
    app = await launch();
    expect(app.getState().workouts).toEqual([]);
    await signIn("anna", "INITIAL_SESSION");
    expect(app.getState().workouts).toHaveLength(1);
    expect(inCloud("anna").workouts).toHaveLength(1);
  });
});
