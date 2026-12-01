/**
 * In-app purchases through RevenueCat. Only active inside the native iOS/Android shell;
 * the web app only has the free trial. The SDK keys are public (they are meant for apps).
 * The Test Store key is used until the App Store and Play keys exist.
 */
import { Capacitor } from "@capacitor/core";
import type { CustomerInfo, PurchasesPackage as Package } from "@revenuecat/purchases-capacitor";
import { supabase, supabaseConfigured } from "@/integrations/supabase/client";
import { update } from "@/lib/balans";
import { subscriptionFromStore } from "@/lib/storeSubscription";
import type { PlanId } from "@/lib/tiers";

export const ENTITLEMENT = "aequiv_pro";
const TEST_STORE_KEY = "test_yHCyiDFmyjFaPnOZBXGvVmSWwLl";
const IOS_KEY: string | undefined = import.meta.env["VITE_REVENUECAT_IOS_KEY"];
const ANDROID_KEY: string | undefined = import.meta.env["VITE_REVENUECAT_ANDROID_KEY"];

/** RevenueCat package types for each of our plans. */
const PACKAGE_TYPE: Record<PlanId, string> = {
  month: "MONTHLY",
  quarter: "THREE_MONTH",
  year: "ANNUAL",
};

export const isNativeShell = () => Capacitor.isNativePlatform();

/** Where the user manages or cancels a store subscription. */
export const manageUrl = () =>
  Capacitor.getPlatform() === "android"
    ? "https://play.google.com/store/account/subscriptions"
    : "https://apps.apple.com/account/subscriptions";

// Loaded on demand: the SDK only works in the native shell and must not run on the server.
// Returns the module, not the plugin: a Capacitor plugin answers to every method name, also
// `then`, so resolving a promise with it would hang.
const sdk = () => import("@revenuecat/purchases-capacitor");

function apiKey() {
  const key = Capacitor.getPlatform() === "android" ? ANDROID_KEY : IOS_KEY;
  return key || TEST_STORE_KEY;
}

let configured: Promise<void> | null = null;
export function configurePurchases(): Promise<void> {
  if (!isNativeShell()) return Promise.resolve();
  configured ??= (async () => {
    const { Purchases } = await sdk();
    await Purchases.configure({ apiKey: apiKey() });
    await Purchases.addCustomerInfoUpdateListener((info) => applyCustomerInfo(info));
    applyCustomerInfo((await Purchases.getCustomerInfo()).customerInfo);
  })().catch((e: unknown) => {
    configured = null; // Let the next attempt try again, for example after being offline.
    throw e;
  });
  return configured;
}

/** Ties purchases to the signed-in account, so PRO follows the user between phones. */
async function setPurchaseUser(userId: string | null) {
  await configurePurchases();
  const { Purchases } = await sdk();
  if (userId) {
    applyCustomerInfo((await Purchases.logIn({ appUserID: userId })).customerInfo);
  } else if (!(await Purchases.isAnonymous()).isAnonymous) {
    await Purchases.logOut();
  }
}

let started = false;
/** Called once at app start. Refreshes the membership from the store, also without the paywall. */
export function startPurchases() {
  if (started || !isNativeShell()) return;
  started = true;
  const warn = (e: unknown) => console.warn("[köp] Kunde inte läsa medlemskapet:", e);
  configurePurchases().catch(warn);
  if (!supabaseConfigured) return;
  supabase.auth.onAuthStateChange((event, session) => {
    const id = session?.user.id ?? null;
    if (event === "SIGNED_OUT") void setPurchaseUser(null).catch(warn);
    else if (id && (event === "SIGNED_IN" || event === "INITIAL_SESSION"))
      void setPurchaseUser(id).catch(warn);
  });
}

/** Writes the store's answer into local state, so PRO gates work the same everywhere. */
export function applyCustomerInfo(info: CustomerInfo, plan?: PlanId) {
  const entitlement = info.entitlements.all[ENTITLEMENT];
  update((st) => {
    const next = subscriptionFromStore(entitlement, st.subscription, plan);
    return next === st.subscription ? st : { ...st, subscription: next };
  });
}

export async function loadPackages(): Promise<Record<PlanId, Package | undefined>> {
  await configurePurchases();
  const offerings = await (await sdk()).Purchases.getOfferings();
  const list = offerings.current?.availablePackages ?? [];
  const find = (plan: PlanId) => list.find((p) => p.packageType === PACKAGE_TYPE[plan]);
  return { month: find("month"), quarter: find("quarter"), year: find("year") };
}

export async function buyPackage(pkg: Package, plan: PlanId) {
  const { customerInfo } = await (await sdk()).Purchases.purchasePackage({ aPackage: pkg });
  applyCustomerInfo(customerInfo, plan);
  return customerInfo.entitlements.active[ENTITLEMENT] !== undefined;
}

export async function restorePurchases() {
  await configurePurchases();
  const { customerInfo } = await (await sdk()).Purchases.restorePurchases();
  applyCustomerInfo(customerInfo);
  return customerInfo.entitlements.active[ENTITLEMENT] !== undefined;
}
