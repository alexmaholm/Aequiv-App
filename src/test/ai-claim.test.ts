import { describe, expect, it, vi } from "vitest";
import { AI_DAILY_LIMITS, claimAiCall } from "@/lib/aiClaim";

const rpc = (data: unknown, error: { message: string } | null = null) =>
  vi.fn().mockResolvedValue({ data, error });

describe("daglig gräns för textlogg och coach", () => {
  it("frågar servern med rätt gräns för varje sort", async () => {
    const call = rpc({ ok: true, left: 3 });
    expect(await claimAiCall({ rpc: call }, "coach")).toEqual({ ok: true });
    expect(call).toHaveBeenCalledWith("claim_ai_call", {
      p_kind: "coach",
      p_limit: AI_DAILY_LIMITS.coach,
    });
  });
  it("nekar när gränsen är nådd, med ett besked som säger vad man kan göra", async () => {
    const r = await claimAiCall({ rpc: rpc({ ok: false, reason: "limit" }) }, "text");
    expect(r).toMatchObject({ ok: false, error: expect.stringContaining("Fyll i värdena själv") });
  });
  it("stoppar anropet när gränsen inte kan kontrolleras", async () => {
    expect((await claimAiCall({ rpc: rpc(null, { message: "nere" }) }, "coach")).ok).toBe(false);
    expect((await claimAiCall({ rpc: rpc(null) }, "text")).ok).toBe(false);
  });
});
