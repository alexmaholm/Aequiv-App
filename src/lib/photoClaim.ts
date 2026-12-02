import { PHOTO_COOLDOWN_MS, PHOTO_DAILY_LIMIT } from "./fairuse";

/** Follow-up rounds the server allows per counted photo. Together with the daily limit this caps the paid calls. */
export const FOLLOWUPS_PER_PHOTO = 2;
const MAX_ANSWERS = 12;
const MAX_TEXT = 300;

type RpcClient = {
  rpc: (
    fn: string,
    args: Record<string, number>,
  ) => PromiseLike<{ data: unknown; error: { message: string } | null }>;
};

/** Rejects follow-up answers that are not what the app sends, before anything reaches the model. */
export function checkAnswers(answers: unknown): void {
  if (answers === undefined) return;
  const ok =
    Array.isArray(answers) &&
    answers.length <= MAX_ANSWERS &&
    answers.every((a) =>
      [a?.question, a?.answer].every((t) => typeof t === "string" && t.length <= MAX_TEXT),
    );
  if (!ok) throw new Error("Ogiltiga svar");
}

/**
 * Claims one paid photo call on the server. New photos and follow-ups both count, so sending
 * invented answers cannot skip the limit. Fails closed: no confirmed claim, no call.
 */
export async function claimPhotoCall(
  client: RpcClient,
  followup: boolean,
): Promise<{ ok: true } | { ok: false; error: string }> {
  const { data, error } = followup
    ? await client.rpc("claim_photo_followup", {
        p_limit: PHOTO_DAILY_LIMIT,
        p_per_photo: FOLLOWUPS_PER_PHOTO,
      })
    : await client.rpc("claim_photo_analysis", {
        p_limit: PHOTO_DAILY_LIMIT,
        p_cooldown_seconds: Math.ceil(PHOTO_COOLDOWN_MS / 1000),
      });
  const status = data as { ok?: boolean; reason?: string; waitS?: number } | null;
  if (error || !status) {
    console.error("claimPhotoCall", error?.message);
    return { ok: false, error: "Det går inte att kontrollera analysgränsen just nu." };
  }
  if (status.ok === true) return { ok: true };
  if (status.reason === "followups")
    return {
      ok: false,
      error: "Inga fler följdfrågor för fotot. Justera värdena själv eller ta ett nytt foto.",
    };
  if (status.reason === "cooldown")
    return { ok: false, error: `Vänta ${status.waitS ?? 15} sekunder innan nästa foto.` };
  return { ok: false, error: "Du har använt dagens fotoanalyser. Försök igen i morgon." };
}
