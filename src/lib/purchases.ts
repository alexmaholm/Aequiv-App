/**
 * In-app purchases through RevenueCat. Only active inside the native iOS/Android shell;
 * the web app keeps the simulated trial. The SDK key is public (it is meant for apps).
 * The Test Store key is used until the App Store and Play keys exist.
 */
import { Capacitor } from "@capacitor/core";
import {
  Purchases,
  type CustomerInfo,
  type PurchasesPackage as Package,
} from "@revenuecat/purchases-capacitor";
import { update } from "@/lib/balans";
import type { PlanId } from "@/lib/tiers";

export const ENTITLEMENT = "aequiv_pro";
const TEST_STORE_KEY = "test_yHCyiDFmyjFaPnOZBXGvVmSWwLl";

/** RevenueCat package types for each of our plans. */
const PACKAGE_TYPE: Record<PlanId, string> = {
  month: "MONTHLY",
  quarter: "THREE_MONTH",
  year: "ANNUAL",
};

export const isNativeShell = () => Capacitor.isNativePlatform();

let configured: Promise<void> | null = null;
export function configurePurchases() {
  if (!isNativeShell()) return Promise.resolve();
  configured ??= (async () => {
    await Purchases.configure({ apiKey: TEST_STORE_KEY });
    await Purchases.addCustomerInfoUpdateListener((customerInfo) =>
      applyCustomerInfo(customerInfo),
    );
    applyCustomerInfo((await Purchases.getCustomerInfo()).customerInfo);
  })();
  return configured;
}

/** Writes the store's entitlement into local state, so PRO gates work the same everywhere. */
export function applyCustomerInfo(info: CustomerInfo) {
  const active = info.entitlements.active[ENTITLEMENT];
  if (!active) return;
  update((st) => ({
    ...st,
    subscription: { plan: "year", startedAt: Date.now(), trialEndsAt: 0, lifetime: false },
  }));
}

export async function loadPackages(): Promise<Record<PlanId, Package | undefined>> {
  await configurePurchases();
  const offerings = await Purchases.getOfferings();
  const list = offerings.current?.availablePackages ?? [];
  const find = (plan: PlanId) => list.find((p) => p.packageType === PACKAGE_TYPE[plan]);
  return { month: find("month"), quarter: find("quarter"), year: find("year") };
}

export async function buyPackage(pkg: Package) {
  const { customerInfo } = await Purchases.purchasePackage({ aPackage: pkg });
  applyCustomerInfo(customerInfo);
  return customerInfo.entitlements.active[ENTITLEMENT] !== undefined;
}

export async function restorePurchases() {
  await configurePurchases();
  const { customerInfo } = await Purchases.restorePurchases();
  applyCustomerInfo(customerInfo);
  return customerInfo.entitlements.active[ENTITLEMENT] !== undefined;
}
