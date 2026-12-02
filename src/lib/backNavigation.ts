/** Open sheets, dialogs, menus and lists that a back press should close before anything else. */
export const OPEN_LAYER_SELECTOR = [
  '[role="dialog"][data-state="open"]',
  '[role="alertdialog"][data-state="open"]',
  '[role="menu"][data-state="open"]',
  '[role="listbox"][data-state="open"]',
].join(", ");

export type BackAction = "close-layer" | "history-back" | "go-home" | "leave-app";

/**
 * What Android's back button does, in the order native apps use: close what is open on top, return
 * from a subpage, return from another tab to Hem, and finally put the app in the background.
 * Tab switches are not kept in the history in the apps, so `canGoBack` means "on a subpage".
 */
export function androidBackAction(s: {
  layerOpen: boolean;
  canGoBack: boolean;
  path: string;
}): BackAction {
  if (s.layerOpen) return "close-layer";
  if (s.canGoBack) return "history-back";
  if (s.path !== "/") return "go-home";
  return "leave-app";
}
