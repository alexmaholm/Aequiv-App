import type { PlanId, Subscription } from "@/lib/tiers";

/** The parts of a RevenueCat entitlement we use. Kept separate so the rules can be tested without the SDK. */
export interface StoreEntitlement {
  isActive: boolean;
  willRenew: boolean;
  periodType: string;
  productIdentifier: string;
  productPlanIdentifier: string | null;
  latestPurchaseDateMillis: number;
  /** null = the purchase never expires. */
  expirationDateMillis: number | null;
}

function planFromProduct(e: StoreEntitlement): PlanId | undefined {
  const id = `${e.productIdentifier} ${e.productPlanIdentifier ?? ""}`.toLowerCase();
  if (/year|annual|12_?m|p1y/.test(id)) return "year";
  if (/quarter|three|3_?m|p3m/.test(id)) return "quarter";
  if (/month|p1m/.test(id)) return "month";
  return undefined;
}

/**
 * Turns the store's answer into our membership.
 * - A lifetime code is never replaced by a store purchase.
 * - `undefined` means the store knows of no purchase, so the membership is left alone.
 * - An inactive purchase only ends a membership that came from the store.
 */
export function subscriptionFromStore(
  e: StoreEntitlement | undefined,
  previous: Subscription | undefined,
  plan?: PlanId,
  now = Date.now(),
): Subscription | undefined {
  const fromStore = previous?.source === "store";
  if (!e || (previous?.lifetime && !fromStore)) return previous;

  if (!e.isActive) {
    if (!previous || !fromStore) return previous;
    return {
      ...previous,
      lifetime: false,
      cancelled: true,
      trialEndsAt: Math.min(previous.trialEndsAt, now),
      expiresAt: Math.min(e.expirationDateMillis ?? now, now),
    };
  }

  return {
    plan: plan ?? planFromProduct(e) ?? (fromStore ? previous.plan : "month"),
    source: "store",
    startedAt: e.latestPurchaseDateMillis,
    trialEndsAt: e.periodType === "TRIAL" ? (e.expirationDateMillis ?? 0) : 0,
    expiresAt: e.expirationDateMillis ?? undefined,
    lifetime: e.expirationDateMillis === null,
    cancelled: !e.willRenew,
  };
}
