/** Paid AI calls per user and Swedish calendar day, besides photos (see photoClaim.ts). */
export const AI_DAILY_LIMITS = { text: 30, coach: 40 } as const;
export type AiKind = keyof typeof AI_DAILY_LIMITS;

type RpcClient = {
  rpc: (
    fn: string,
    args: Record<string, string | number>,
  ) => PromiseLike<{ data: unknown; error: { message: string } | null }>;
};

const LIMIT_MESSAGE: Record<AiKind, string> = {
  text: "Du har använt dagens AI-beräkningar. Fyll i värdena själv, eller försök igen i morgon.",
  coach: "Coachen har svarat på dagens frågor. Försök igen i morgon.",
};

/** Claims one paid call on the server before the model is called. Fails closed. */
export async function claimAiCall(
  client: RpcClient,
  kind: AiKind,
): Promise<{ ok: true } | { ok: false; error: string }> {
  const { data, error } = await client.rpc("claim_ai_call", {
    p_kind: kind,
    p_limit: AI_DAILY_LIMITS[kind],
  });
  const status = data as { ok?: boolean } | null;
  if (error || !status) {
    console.error("claimAiCall", error?.message);
    return { ok: false, error: "Det går inte att kontrollera AI-gränsen just nu. Försök igen." };
  }
  return status.ok === true ? { ok: true } : { ok: false, error: LIMIT_MESSAGE[kind] };
}
