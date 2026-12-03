import { describe, expect, it } from "vitest";
import { sceneFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { viewOf } from "@/lib/figurePose";

const scene = (name: string) => {
  const ex = EXERCISES.find((e) => e.name === name);
  if (!ex) throw new Error(`saknar övningen ${name}`);
  return sceneFor(ex).sc;
};

describe("scener som visar övningen som den görs", () => {
  it("kettlebellsving svingar vikten fram till brösthöjd, inte ett marklyft", () => {
    for (const name of ["Kettlebellsving", "Sving med hantel"]) {
      const sc = scene(name);
      expect(sc.b.ha[0] - sc.b.sh[0]).toBeGreaterThan(12);
      expect(sc.b.ha[1]).toBeLessThan(sc.b.sh[1] + 12);
      expect(sc.labels.join(" ")).not.toMatch(/stången/i);
    }
  });

  it("sving med hantel håller en hantel, inte en kettlebell", () => {
    expect(scene("Sving med hantel").gear).toBe("dumbbell");
  });

  it("marklyft med hantlar talar om hantlarna, inte stången", () => {
    expect(scene("Marklyft med hantlar").labels.join(" ")).not.toMatch(/stången/i);
  });

  it("rensa och pressa går via axlarna, armen svänger inte bakåt", () => {
    const sc = scene("Rensa och pressa");
    expect(sc.mid).toBeDefined();
    expect(sc.mid!.ha[1]).toBeLessThan(sc.mid!.sh[1] + 6);
  });

  it("captain's chair hänger i stödet med fötterna ovanför golvet", () => {
    const sc = scene("Captain's chair");
    expect(sc.a.ft[1]).toBeLessThan(88);
    expect(sc.a.ft2[1]).toBeLessThan(88);
  });

  it("sidoplanka visas framifrån, inte som en vanlig planka", () => {
    const sc = scene("Sidoplanka");
    expect(sc.view ?? viewOf(sc.a, sc.b)).toBe("front");
  });

  it("omvända flyes med band stämmer med texten", () => {
    const sc = scene("Omvänd flyes med band");
    expect(sc.labels.join(" ")).not.toMatch(/framåtlutad/i);
    expect(sc.b.ha[1]).toBeLessThan(sc.b.sh[1] + 4);
  });

  it("hack squat håller i maskinens handtag, inte armarna rakt fram", () => {
    const sc = scene("Hack squat");
    expect(sc.a.ha[0] - sc.a.sh[0]).toBeLessThan(6);
  });
});
