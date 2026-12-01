import { describe, expect, it } from "vitest";
import { canStartTrial, pickSubscription, startTrial, status } from "@/lib/tiers";
import { subscriptionFromStore, type StoreEntitlement } from "@/lib/storeSubscription";

const DAY = 86_400_000;
const NOW = 1_000 * DAY;

const entitlement = (over: Partial<StoreEntitlement> = {}): StoreEntitlement => ({
  isActive: true,
  willRenew: true,
  periodType: "NORMAL",
  productIdentifier: "aequiv_month",
  productPlanIdentifier: null,
  latestPurchaseDateMillis: NOW - DAY,
  expirationDateMillis: NOW + 30 * DAY,
  ...over,
});

describe("köp från butiken", () => {
  it("är PRO fram till utgångsdatumet och gratis därefter", () => {
    const sub = subscriptionFromStore(entitlement(), undefined, "month");
    expect(status(sub, NOW)).toBe("pro");
    expect(status(sub, NOW + 31 * DAY)).toBe("free");
  });

  it("sparar den plan som köptes", () => {
    expect(subscriptionFromStore(entitlement(), undefined, "quarter")?.plan).toBe("quarter");
  });

  it("gissar planen från produkt-id när den inte är känd", () => {
    const plan = (id: string, base: string | null = null) =>
      subscriptionFromStore(
        entitlement({ productIdentifier: id, productPlanIdentifier: base }),
        undefined,
      )?.plan;
    expect(plan("aequiv_year")).toBe("year");
    expect(plan("aequiv_3month")).toBe("quarter");
    expect(plan("aequiv_monthly")).toBe("month");
    expect(plan("aequiv_pro", "annual")).toBe("year");
  });

  it("visar provperiod när butiken ger en", () => {
    const sub = subscriptionFromStore(
      entitlement({ periodType: "TRIAL", expirationDateMillis: NOW + 7 * DAY }),
      undefined,
    );
    expect(status(sub, NOW)).toBe("trial");
    expect(status(sub, NOW + 8 * DAY)).toBe("free");
  });

  it("uppsagd prenumeration gäller perioden ut", () => {
    const sub = subscriptionFromStore(entitlement({ willRenew: false }), undefined);
    expect(sub?.cancelled).toBe(true);
    expect(status(sub, NOW + 29 * DAY)).toBe("pro");
  });

  it("låser PRO när butiken säger att köpet inte längre är aktivt", () => {
    const bought = subscriptionFromStore(entitlement(), undefined);
    const refunded = subscriptionFromStore(
      entitlement({ isActive: false }),
      bought,
      undefined,
      NOW,
    );
    expect(status(refunded, NOW)).toBe("free");
  });

  it("rör inte medlemskapet när butiken inte känner till något köp", () => {
    const trial = startTrial("month", NOW);
    expect(subscriptionFromStore(undefined, trial)).toBe(trial);
  });

  it("ett gammalt utgånget köp tar inte bort en pågående provperiod", () => {
    const trial = startTrial("month", NOW);
    expect(subscriptionFromStore(entitlement({ isActive: false }), trial, undefined, NOW)).toBe(
      trial,
    );
  });

  it("skriver inte över en livstidskod", () => {
    const code = { plan: "year" as const, startedAt: 0, trialEndsAt: 0, lifetime: true };
    expect(subscriptionFromStore(entitlement(), code)).toBe(code);
  });
});

describe("provperiod", () => {
  it("kan bara startas en gång", () => {
    expect(canStartTrial(undefined)).toBe(true);
    expect(canStartTrial(startTrial("month", NOW))).toBe(false);
  });
});

describe("sammanslagning av medlemskap", () => {
  const bought = subscriptionFromStore(entitlement(), undefined)!;

  it("ett aktivt köp på telefonen vinner över en utgången provperiod i molnet", () => {
    expect(pickSubscription(bought, startTrial("month", 0), NOW)).toBe(bought);
  });
  it("en ny lokal provperiod vinner inte över molnet", () => {
    const remote = startTrial("month", 0);
    expect(pickSubscription(startTrial("month", NOW), remote, NOW)).toBe(remote);
  });
  it("den senaste förnyelsen vinner", () => {
    const renewed = { ...bought, expiresAt: NOW + 60 * DAY };
    expect(pickSubscription(renewed, bought, NOW)).toBe(renewed);
    expect(pickSubscription(bought, renewed, NOW)).toBe(renewed);
  });
  it("livstid vinner alltid", () => {
    const life = { plan: "year" as const, startedAt: 0, trialEndsAt: 0, lifetime: true };
    expect(pickSubscription(life, bought, NOW)).toBe(life);
    expect(pickSubscription(bought, life, NOW)).toBe(life);
  });
});
