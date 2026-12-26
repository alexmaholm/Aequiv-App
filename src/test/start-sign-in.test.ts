import { beforeEach, describe, expect, it, vi } from "vitest";

// Signing in from the start screen must lead into the app, also for a new account with no cloud data.
const h = vi.hoisted(() => {
  const h = {
    read: { data: null, error: null } as { data: unknown; error: unknown },
    state: { meals: [], workouts: [] } as { profile?: unknown; [key: string]: unknown },
    authCallback: null as null | ((e: string, s: unknown) => void),
    completeOnboarding: vi.fn(),
  };
  h.completeOnboarding.mockImplementation((profile: unknown) => {
    h.state = { ...h.state, profile };
  });
  return h;
});

vi.mock("@/integrations/supabase/client", () => {
  const chain: Record<string, unknown> = {};
  const self = () => chain;
  Object.assign(chain, {
    select: vi.fn(self),
    eq: vi.fn(self),
    update: vi.fn(self),
    insert: vi.fn(self),
    maybeSingle: vi.fn(() => Promise.resolve(h.read)),
    // Inserts and updates end with `.select(...)` and are awaited: they succeed.
    then: (resolve: (v: unknown) => void) =>
      resolve({ data: [{ updated_at: "2026-12-03T12:00:00Z" }], error: null }),
  });
  return {
    supabaseConfigured: true,
    supabase: {
      from: vi.fn(() => chain),
      auth: {
        onAuthStateChange: vi.fn((cb: (e: string, s: unknown) => void) => {
          h.authCallback = cb;
          return { data: { subscription: { unsubscribe() {} } } };
        }),
      },
    },
  };
});

vi.mock("@/lib/balans", () => ({
  getState: vi.fn(() => h.state),
  replaceState: vi.fn((next: Record<string, unknown>) => {
    h.state = next;
  }),
  subscribeState: vi.fn(() => () => {}),
  getSyncBase: vi.fn(() => null),
  setSyncBase: vi.fn(),
  resetAll: vi.fn(),
  normalizeState: vi.fn((s: unknown) => s),
  completeOnboarding: h.completeOnboarding,
  quickStartProfile: vi.fn((name = "") => ({ name, goal: "styrka" })),
}));

async function signIn() {
  const sync = await import("@/lib/cloudsync");
  const start = await import("@/lib/startSignIn");
  sync.startCloudSync();
  h.authCallback!("SIGNED_IN", { user: { id: "user-1" } });
  return start;
}

describe("sign-in from the start screen", () => {
  beforeEach(() => {
    vi.resetModules();
    h.completeOnboarding.mockClear();
    h.state = { meals: [], workouts: [] };
  });

  it("starts the app with the quick-start profile when the account has no cloud data", async () => {
    h.read = { data: null, error: null };
    const { enterAfterSignIn } = await signIn();

    expect(await enterAfterSignIn("", 1000)).toBe(true);
    expect(h.completeOnboarding).toHaveBeenCalledTimes(1);
    expect(h.state.profile).toEqual({ name: "", goal: "styrka" });
  });

  it("keeps the profile from the cloud for an existing account", async () => {
    h.read = {
      data: { data: { profile: { name: "Alex", goal: "hypertrofi" } }, updated_at: "t0" },
      error: null,
    };
    const { enterAfterSignIn } = await signIn();

    expect(await enterAfterSignIn("", 1000)).toBe(true);
    expect(h.completeOnboarding).not.toHaveBeenCalled();
    expect(h.state.profile).toEqual({ name: "Alex", goal: "hypertrofi" });
  });

  it("does not create a profile when the cloud copy cannot be read", async () => {
    h.read = { data: null, error: { message: "network down" } };
    const { enterAfterSignIn } = await signIn();

    expect(await enterAfterSignIn("", 50)).toBe(false);
    expect(h.completeOnboarding).not.toHaveBeenCalled();
  });
});
