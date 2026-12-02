import { describe, expect, it } from "vitest";
import { createNonce, emailLinkOrigin, sha256Hex, signInMethods } from "@/lib/signIn";

describe("inloggning per plattform", () => {
  it("visar bara knappar som fungerar på plattformen", () => {
    expect(signInMethods("ios")).toEqual({ apple: true, google: false });
    expect(signInMethods("android")).toEqual({ apple: false, google: false });
    expect(signInMethods("web").google).toBe(true);
  });
  it("öppnar länkar i mejl på webben, även från apparna", () => {
    expect(emailLinkOrigin("ios", "capacitor://localhost")).toBe("https://app.aequiv.com");
    expect(emailLinkOrigin("android", "https://localhost")).toBe("https://app.aequiv.com");
    expect(emailLinkOrigin("web", "https://app.aequiv.com")).toBe("https://app.aequiv.com");
  });
  it("skapar en ny engångskod varje gång och hashar den som Apple förväntar sig", async () => {
    const a = createNonce();
    expect(a).toMatch(/^[0-9a-f]{64}$/);
    expect(createNonce()).not.toBe(a);
    expect(await sha256Hex("abc")).toBe(
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    );
  });
});
