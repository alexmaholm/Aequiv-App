import { describe, expect, it, vi } from "vitest";
import { USER_DATA_TABLES, deleteUserData } from "@/lib/accountData";

const fakeClient = (failOn?: string, code?: string) => {
  const calls: { table: string; col: string; val: string }[] = [];
  const client = {
    from: (table: string) => ({
      delete: () => ({
        eq: async (col: string, val: string) => {
          calls.push({ table, col, val });
          return { error: table === failOn ? { message: "boom", code } : null };
        },
      }),
    }),
  };
  return { client, calls };
};

describe("deleteUserData", () => {
  it("deletes the user's rows in every table that holds them, including the usage counters", async () => {
    const { client, calls } = fakeClient();
    await deleteUserData(client, "u1");
    expect(calls.map((c) => c.table).sort()).toEqual(["ai_usage", "photo_usage", "user_state"]);
    expect(calls.every((c) => c.col === "user_id" && c.val === "u1")).toBe(true);
    expect(USER_DATA_TABLES).toHaveLength(3);
  });

  it("throws when a table cannot be cleared, so the account is not deleted half-way", async () => {
    const { client } = fakeClient("ai_usage");
    await expect(deleteUserData(client, "u1")).rejects.toThrow("Kunde inte radera kontot");
  });

  it("skips a table whose migration has not run, so account deletion still works", async () => {
    const { client, calls } = fakeClient("ai_usage", "42P01");
    await expect(deleteUserData(client, "u1")).resolves.toBeUndefined();
    expect(calls).toHaveLength(3);
  });

  it("logs the error when a table cannot be cleared", async () => {
    const spy = vi.spyOn(console, "error").mockImplementation(() => {});
    const { client } = fakeClient("photo_usage");
    await expect(deleteUserData(client, "u1")).rejects.toThrow();
    expect(spy).toHaveBeenCalled();
    spy.mockRestore();
  });
});
