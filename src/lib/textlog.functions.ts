import { createServerFn } from "@tanstack/react-start";
import { requireSupabaseAuth } from "@/integrations/supabase/auth-middleware";
import { z } from "zod";
import { claimAiCall } from "./aiClaim";
import { round1 } from "@/lib/utils";

const schema = z.object({
  name: z.string(),
  amount: z.string(),
  kcal: z.number(),
  protein: z.number(),
  carbs: z.number(),
  fat: z.number(),
  fiber: z.number(),
  sugar: z.number(),
  satFat: z.number(),
  salt: z.number(),
});
export type TextEstimate = z.infer<typeof schema>;

const SYSTEM = `Du är en svensk kostexpert. Användaren beskriver en måltid i fritext (svenska mått som g, dl, msk, tsk, st förekommer).
Uppskatta rimliga portioner om mängd saknas. Returnera för HELA måltiden: kort svenskt namn ("name"), kort mängdbeskrivning ("amount", t.ex. "2 ägg + 1 knäckemacka"), kcal, protein, kolhydrater, fett, fibrer, socker, mättat fett (satFat) och salt, alla i gram utom kcal. Avrunda till en decimal.`;

export const estimateText = createServerFn({ method: "POST" })
  .middleware([requireSupabaseAuth])
  .inputValidator((input: { text: string }) => {
    const text = typeof input?.text === "string" ? input.text.trim() : "";
    if (text.length < 2 || text.length > 500)
      throw new Error("Beskriv måltiden kort (max 500 tecken).");
    return { text };
  })
  .handler(
    async ({
      data,
      context,
    }): Promise<{ ok: true; result: TextEstimate } | { ok: false; error: string }> => {
      const { geminiModel } = await import("./gemini.server");
      const model = await geminiModel();
      if (!model) return { ok: false, error: "AI-beräkningen är inte konfigurerad." };
      // Counted on the server per user and day, so the paid model cannot be called without limit.
      const claim = await claimAiCall(
        context.supabase as unknown as Parameters<typeof claimAiCall>[0],
        "text",
      );
      if (!claim.ok) return claim;
      const { streamText, Output } = await import("ai");
      try {
        const result = streamText({
          model,
          system: SYSTEM,
          output: Output.object({ schema }),
          maxRetries: 0,
          prompt: data.text,
        });
        const v = await result.output;
        return {
          ok: true,
          result: {
            ...v,
            kcal: Math.round(v.kcal),
            protein: round1(v.protein),
            carbs: round1(v.carbs),
            fat: round1(v.fat),
            fiber: round1(v.fiber),
            sugar: round1(v.sugar),
            satFat: round1(v.satFat),
            salt: round1(v.salt),
          },
        };
      } catch (e) {
        const status = (e as { statusCode?: number }).statusCode;
        if (status === 429)
          return { ok: false, error: "För många beräkningar just nu – försök igen om en stund." };
        if (status === 402) return { ok: false, error: "AI-krediterna är slut för tillfället." };
        console.error("estimateText", e);
        return { ok: false, error: "Kunde inte beräkna. Försök igen eller fyll i manuellt." };
      }
    },
  );
