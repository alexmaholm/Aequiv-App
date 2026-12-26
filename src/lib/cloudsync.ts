import type { Json } from "@/integrations/supabase/types";
import { supabase, supabaseConfigured } from "@/integrations/supabase/client";
import {
  getState,
  getSyncBase,
  normalizeState,
  replaceState,
  resetAll,
  setSyncBase,
  subscribeState,
  type State,
} from "@/lib/balans";
import { mergeStates } from "@/lib/cloudmerge";
import { baseOf } from "@/lib/syncBase";

/**
 * Offline-first sync. The app always reads and writes local state (the source of truth on the
 * device). When signed in, the state is mirrored to one row per user in `user_state`.
 *
 * Rules:
 * - Sign-in merges local and cloud data (see cloudmerge.ts). Nothing is silently dropped.
 * - Every upload is conditional on the cloud row's `updated_at` we last saw. If another device
 *   wrote in between, we download, merge and upload again. Two devices never overwrite each other.
 * - Uploads happen only after the cloud copy was read successfully, so a failed download
 *   cannot replace cloud data.
 * - Local data belongs to one account. When another account signs in, it is cleared first and never
 *   merged into the other account.
 * - After each read or upload the cloud copy is remembered (syncBase.ts), so changes made offline
 *   are recognised as newer, also after the app was closed.
 * - Failed reads and uploads are retried. Pending changes are flushed when the page is hidden.
 */
const DEBOUNCE_MS = 1500;
const RETRY_MS = 15_000;
const MAX_CONFLICT_ROUNDS = 3;

let started = false;
let userId: string | null = null;
let ready = false;
let dirty = false;
/** `updated_at` of the cloud row we last read or wrote. null = no cloud row seen yet. */
let known: string | null = null;
let timer: ReturnType<typeof setTimeout> | null = null;
let applyingRemote = false;
/** Waiting for the signed-in user's cloud copy to be read (see whenCloudReady). */
const readyWaiters = new Set<() => void>();

/** The cloud copy has been read and merged into local state. Uploads may run from now on. */
function markReady() {
  ready = true;
  for (const resolve of readyWaiters) resolve();
  readyWaiters.clear();
}

function clearTimer() {
  if (timer) clearTimeout(timer);
  timer = null;
}

/** Uploads the local state. Returns true when the cloud copy now matches this device. */
async function push(round = 0): Promise<boolean> {
  if (!userId || !ready) return false;
  clearTimer();
  const id = userId;
  const now = new Date().toISOString();
  const sent = getState();
  const payload = sent as unknown as Json;
  const uploaded = (updatedAt: string) => {
    known = updatedAt;
    dirty = getState() !== sent; // changed while uploading: the next upload is already scheduled
    setSyncBase(baseOf(id, sent));
    return true;
  };

  if (known === null) {
    // First write for this user. Insert fails if another device created the row meanwhile.
    const { data, error } = await supabase
      .from("user_state")
      .insert({ user_id: id, data: payload, updated_at: now })
      .select("updated_at");
    if (userId !== id) return false;
    if (!error && data && data.length > 0) {
      return uploaded(data[0]!.updated_at);
    }
    return reconcile(round, error?.message);
  }

  const { data, error } = await supabase
    .from("user_state")
    .update({ data: payload, updated_at: now })
    .eq("user_id", id)
    .eq("updated_at", known)
    .select("updated_at");
  if (userId !== id) return false;
  if (error) {
    console.warn("[sync] Uppladdningen misslyckades, försöker igen:", error.message);
    dirty = true;
    timer = setTimeout(() => void push(), RETRY_MS);
    return false;
  }
  if (!data || data.length === 0) {
    // The cloud row changed since we read it: another device wrote. Merge, then upload again.
    return reconcile(round, "conflict");
  }
  return uploaded(data[0]!.updated_at);
}

async function reconcile(round: number, reason?: string): Promise<boolean> {
  if (round >= MAX_CONFLICT_ROUNDS) {
    console.warn("[sync] För många samtidiga ändringar, försöker senare.", reason);
    dirty = true;
    timer = setTimeout(() => void pullOrSeed(userId!), RETRY_MS);
    return false;
  }
  await pullOrSeed(userId!, round + 1);
  return !dirty;
}

/** Downloads the cloud copy, merges it with local data and uploads the result. */
async function pullOrSeed(id: string, round = 0) {
  ready = false;
  const { data, error } = await supabase
    .from("user_state")
    .select("data, updated_at")
    .eq("user_id", id)
    .maybeSingle();
  if (userId !== id) return; // signed out or switched account meanwhile

  if (error) {
    // Never upload local data when the cloud copy could not be read. Try the download again.
    console.warn("[sync] Kunde inte läsa molnet, försöker igen:", error.message);
    clearTimer();
    timer = setTimeout(() => void pullOrSeed(id), RETRY_MS);
    return;
  }

  if (!data) {
    // Confirmed: no cloud row yet. Upload local data as the first copy.
    known = null;
    markReady();
    await push(round);
    return;
  }

  const remote = normalizeState((data.data ?? {}) as Partial<State>);
  known = data.updated_at;
  const merged = mergeStates(getState(), remote, getSyncBase()?.items);
  applyingRemote = true;
  try {
    setSyncBase(baseOf(id, remote), false); // saved together with the merged state
    replaceState(merged);
  } finally {
    applyingRemote = false;
  }
  dirty = true;
  markReady();
  await push(round);
}

/** Whether a refresh can run: signed in, and the cloud copy has been read once. */
export function canSyncNow(): boolean {
  return userId !== null && ready;
}

/**
 * Resolves true once the signed-in user's cloud copy has been read and merged into local state,
 * or false after `timeoutMs` (offline, signed out, or sync not running).
 */
export function whenCloudReady(timeoutMs: number): Promise<boolean> {
  if (canSyncNow()) return Promise.resolve(true);
  return new Promise((resolve) => {
    const finish = (ok: boolean) => {
      clearTimeout(timeout);
      readyWaiters.delete(onReady);
      resolve(ok);
    };
    const onReady = () => finish(true);
    const timeout = setTimeout(() => finish(false), timeoutMs);
    readyWaiters.add(onReady);
  });
}

/**
 * Fetches changes from other devices now, merges them with local data and uploads the result
 * (pull to refresh in the apps). Does nothing before the cloud copy has been read once, so a
 * refresh can never upload local data over a cloud copy it has not seen (K2 in REVIEW.md).
 */
export async function syncNow(): Promise<boolean> {
  if (!canSyncNow()) return false;
  clearTimer();
  await pullOrSeed(userId!);
  return true;
}

/** Uploads the latest changes before signing out. False when they could not be saved in the cloud. */
export async function saveBeforeSignOut(): Promise<boolean> {
  if (!canSyncNow()) return false;
  try {
    return await push();
  } catch {
    return false;
  }
}

export function startCloudSync() {
  if (started || typeof window === "undefined" || !supabaseConfigured) return;
  started = true;

  subscribeState(() => {
    if (!userId || !ready || applyingRemote) return;
    dirty = true;
    clearTimer();
    timer = setTimeout(() => void push(), DEBOUNCE_MS);
  });

  // Flush pending changes when the app goes to the background or closes.
  const flush = () => {
    if (dirty && userId && ready) void push();
  };
  window.addEventListener("pagehide", flush);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") flush();
  });

  supabase.auth.onAuthStateChange((event, session) => {
    const id = session?.user.id ?? null;
    if (event === "SIGNED_OUT") {
      userId = null;
      ready = false;
      known = null;
      clearTimer();
      return;
    }
    if (id && id !== userId && (event === "SIGNED_IN" || event === "INITIAL_SESSION")) {
      const owner = getSyncBase()?.owner;
      if (owner && owner !== id) {
        userId = null; // clearing the device must not reach any cloud copy
        ready = false;
        clearTimer();
        resetAll();
      }
      if (owner !== id) setSyncBase({ owner: id });
      userId = id;
      known = null;
      void pullOrSeed(id);
    }
  });
}
