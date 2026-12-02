import { describe, expect, it } from "vitest";
import { corsHeaders, isNativeOrigin, serverFnUrl } from "@/lib/nativeOrigins";

describe("anrop från de inbyggda apparna", () => {
  it("känner igen iOS- och Android-appens ursprung men inga andra", () => {
    expect(isNativeOrigin("capacitor://localhost")).toBe(true);
    expect(isNativeOrigin("https://localhost")).toBe(true);
    expect(isNativeOrigin("https://evil.example")).toBe(false);
    expect(isNativeOrigin("http://localhost:8080")).toBe(false);
    expect(isNativeOrigin(null)).toBe(false);
  });
  it("svarar bara det egna ursprunget och de huvuden som efterfrågas", () => {
    const h = corsHeaders("capacitor://localhost", "authorization, content-type");
    expect(h.get("Access-Control-Allow-Origin")).toBe("capacitor://localhost");
    expect(h.get("Access-Control-Allow-Headers")).toBe("authorization, content-type");
    expect(h.get("Vary")).toBe("Origin");
  });
  it("skickar serveranrop till servern i appbygget, och lämnar webben orörd", () => {
    expect(serverFnUrl("/_serverFn/abc", true)).toBe("https://app.aequiv.com/_serverFn/abc");
    expect(serverFnUrl("/_serverFn/abc", false)).toBe("/_serverFn/abc");
    expect(serverFnUrl("https://x.example/y", true)).toBe("https://x.example/y");
  });
});
