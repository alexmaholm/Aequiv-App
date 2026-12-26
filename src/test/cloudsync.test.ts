import { beforeEach, describe, expect, it, vi } from "vitest";

// K2 (REVIEW.md): a failed cloud read must never lead to an upload of local data.
const calls = vi.hoisted(() => ({
  update: 0,
  insert: 0,
  select: 0,
  authCallback: null as null | ((e: string, s: unknown) => void),
}));

vi.mock("@/integrations/supabase/client", () => {
  const chain: Record<string, unknown> = {};
  const self = () => chain;
  Object.assign(chain, {
    select: vi.fn(() => {
      calls.select++;
      return chain;
    }),
    eq: vi.fn(self),
    update: vi.fn(() => {
      calls.update++;
      return chain;
    }),
    insert: vi.fn(() => {
      calls.insert++;
      return chain;
    }),
    // Simulates a failing read from `user_state`.
    maybeSingle: vi.fn(() => Promise.resolve({ data: null, error: { message: "network down" } })),
  });
  return {
    supabaseConfigured: true,
    supabase: {
      from: vi.fn(() => chain),
      auth: {
        onAuthStateChange: vi.fn((cb: (e: string, s: unknown) => void) => {
          calls.authCallback = cb;
          return { data: { subscription: { unsubscribe() {} } } };
        }),
      },
    },
  };
});

vi.mock("@/lib/balans", () => ({
  getState: vi.fn(() => ({ meals: [] })),
  replaceState: vi.fn(),
  subscribeState: vi.fn(() => () => {}),
  getSyncBase: vi.fn(() => null),
  setSyncBase: vi.fn(),
  resetAll: vi.fn(),
  normalizeState: vi.fn((s: unknown) => s),
}));

describe("cloud sync", () => {
  beforeEach(() => {
    calls.update = 0;
    calls.insert = 0;
    calls.select = 0;
  });

  it("does not upload local data when the cloud read fails", async () => {
    const { startCloudSync } = await import("@/lib/cloudsync");
    startCloudSync();
    expect(calls.authCallback).not.toBeNull();

    calls.authCallback!("INITIAL_SESSION", { user: { id: "user-1" } });
    // Let the async read and any follow-up work settle.
    await new Promise((resolve) => setTimeout(resolve, 20));

    expect(calls.select).toBeGreaterThan(0);
    expect(calls.insert).toBe(0);
    expect(calls.update).toBe(0);
  });

  it("does not refresh before the cloud copy has been read", async () => {
    const { canSyncNow, syncNow } = await import("@/lib/cloudsync");
    // The read above failed, so a refresh must not read or upload anything yet.
    expect(canSyncNow()).toBe(false);
    const before = calls.select;
    expect(await syncNow()).toBe(false);
    expect(calls.select).toBe(before);
    expect(calls.insert).toBe(0);
    expect(calls.update).toBe(0);
  });
});
