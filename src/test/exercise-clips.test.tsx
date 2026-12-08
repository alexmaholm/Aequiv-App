import { describe, expect, it } from "vitest";
import { EXERCISES } from "@/lib/exercises";
import { clipFor, clipKey, clipManifest, clipSlug } from "@/lib/exerciseClips";

describe("3D-klippen", () => {
  it("clip keys cover every built-in exercise", () => {
    const ids = clipManifest().flatMap((c) => c.exercises.map((e) => e.id));
    expect(ids.length).toBe(EXERCISES.length);
    expect(new Set(ids)).toEqual(new Set(EXERCISES.map((e) => e.id)));
  });

  it("clip manifest is up to date", async () => {
    await expect(JSON.stringify(clipManifest(), null, 2) + "\n").toMatchFileSnapshot(
      "../../tools/figure3d/clips.json",
    );
  });

  it("slugs are file-safe and unique", () => {
    const slugs = clipManifest().map((c) => c.slug);
    for (const s of slugs) expect(s).toMatch(/^[a-z0-9-]+$/);
    expect(new Set(slugs).size).toBe(slugs.length);
  });

  it("finds the clip and poster for an exercise by its key", () => {
    const ex = EXERCISES[0]!;
    const slug = clipSlug(clipKey(ex));
    const files = { [slug + ".mp4"]: "/v.mp4", [slug + ".jpg"]: "/p.jpg" };
    expect(clipFor(ex, files)).toEqual({ video: "/v.mp4", poster: "/p.jpg" });
    expect(clipFor(ex, {})).toBeNull();
  });
});
