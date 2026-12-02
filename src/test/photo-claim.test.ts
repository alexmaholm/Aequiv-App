import { describe, expect, it, vi } from "vitest";
import { claimPhotoCall, checkAnswers } from "@/lib/photoClaim";

const rpc = (data: unknown, error: { message: string } | null = null) =>
  vi.fn().mockResolvedValue({ data, error });

describe("fotogränsen på servern", () => {
  it("räknar ett nytt foto mot dagsgränsen", async () => {
    const call = rpc({ ok: true, left: 5 });
    expect(await claimPhotoCall({ rpc: call }, false)).toEqual({ ok: true });
    expect(call).toHaveBeenCalledWith("claim_photo_analysis", {
      p_limit: 6,
      p_cooldown_seconds: 15,
    });
  });

  it("räknar även följdfrågor, så påhittade svar inte kringgår gränsen", async () => {
    const call = rpc({ ok: false, reason: "followups" });
    const r = await claimPhotoCall({ rpc: call }, true);
    expect(call).toHaveBeenCalledWith("claim_photo_followup", { p_limit: 6, p_per_photo: 2 });
    expect(r.ok).toBe(false);
  });

  it("stoppar anropet när gränsen inte kan kontrolleras", async () => {
    expect((await claimPhotoCall({ rpc: rpc(null, { message: "nere" }) }, true)).ok).toBe(false);
    expect((await claimPhotoCall({ rpc: rpc(null) }, false)).ok).toBe(false);
  });

  it("ger olika besked för dagsgräns och väntetid", async () => {
    const limit = await claimPhotoCall({ rpc: rpc({ ok: false, reason: "limit" }) }, false);
    const wait = await claimPhotoCall(
      { rpc: rpc({ ok: false, reason: "cooldown", waitS: 9 }) },
      false,
    );
    expect(limit).toMatchObject({ error: expect.stringContaining("dagens fotoanalyser") });
    expect(wait).toMatchObject({ error: expect.stringContaining("9 sekunder") });
  });

  it("avvisar orimligt många eller långa svar", () => {
    const a = { question: "Vilken sås?", answer: "Ingen" };
    expect(() => checkAnswers([a, a])).not.toThrow();
    expect(() => checkAnswers(undefined)).not.toThrow();
    expect(() => checkAnswers(Array(13).fill(a))).toThrow();
    expect(() => checkAnswers([{ ...a, answer: "x".repeat(301) }])).toThrow();
    expect(() => checkAnswers("svar")).toThrow();
  });
});
