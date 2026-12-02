import { describe, expect, it } from "vitest";
import { androidBackAction } from "@/lib/backNavigation";

describe("Androids bakåtknapp", () => {
  it("stänger först det som är öppet ovanpå", () => {
    expect(androidBackAction({ layerOpen: true, canGoBack: true, path: "/installningar" })).toBe(
      "close-layer",
    );
  });
  it("går tillbaka från en undersida", () => {
    expect(androidBackAction({ layerOpen: false, canGoBack: true, path: "/integritet" })).toBe(
      "history-back",
    );
  });
  it("går till Hem från en annan flik och lägger sedan appen i bakgrunden", () => {
    expect(androidBackAction({ layerOpen: false, canGoBack: false, path: "/mat" })).toBe("go-home");
    expect(androidBackAction({ layerOpen: false, canGoBack: false, path: "/" })).toBe("leave-app");
  });
});
