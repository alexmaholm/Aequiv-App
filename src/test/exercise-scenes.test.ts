import { describe, expect, it } from "vitest";
import { sceneFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { faceOf, viewOf } from "@/lib/figurePose";
import { poseAt } from "@/lib/poseMotion";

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

  it("L-sittning lyfter kroppen på paralletter med raka armar, inte på en pall", () => {
    const sc = scene("L-sittning");
    expect(sc.parallettes).toBe(true);
    expect(sc.dipbars).toBeFalsy();
    expect(sc.b.ft[1]).toBeLessThan(88);
    expect(sc.b.hip[1]).toBeLessThan(88);
    const arm = Math.hypot(sc.b.ha[0] - sc.b.sh[0], sc.b.ha[1] - sc.b.sh[1]);
    const bones =
      Math.hypot(sc.b.el[0] - sc.b.sh[0], sc.b.el[1] - sc.b.sh[1]) +
      Math.hypot(sc.b.ha[0] - sc.b.el[0], sc.b.ha[1] - sc.b.el[1]);
    expect(arm / bones).toBeGreaterThan(0.98);
  });

  it("latsdrag med band talar om bandet, chins med band om stången man hänger i", () => {
    expect(scene("Latsdrag med band").labels.join(" ")).not.toMatch(/stången/i);
    expect(scene("Raka armars pulldown med band").labels.join(" ")).not.toMatch(/stången/i);
    expect(scene("Chins med band").labels.join(" ")).toMatch(/stången/i);
  });

  it("hack squat håller i maskinens handtag, inte armarna rakt fram", () => {
    const sc = scene("Hack squat");
    expect(sc.a.ha[0] - sc.a.sh[0]).toBeLessThan(6);
  });

  it("latsdrag drar stången till övre bröstet med armbågarna ner och bak", () => {
    const pulls = EXERCISES.filter((e) => /latsdrag/i.test(e.name));
    expect(pulls.length).toBeGreaterThanOrEqual(5);
    for (const ex of pulls) {
      const sc = sceneFor(ex).sc;
      const face = faceOf(sc.a, sc.b, sc.chest, sc.mid);
      const end = poseAt(sc, 1);
      expect(end.el[1], ex.name).toBeGreaterThan(end.sh[1]);
      expect((end.el[0] - end.sh[0]) * face, ex.name).toBeLessThan(0);
      expect(end.ha[1], ex.name).toBeGreaterThanOrEqual(end.sh[1] - 4);
      expect(end.ha[1], ex.name).toBeLessThanOrEqual(end.sh[1] + 6);
      expect((end.ha[0] - end.sh[0]) * face, ex.name).toBeGreaterThan(2);
      // On the way down the elbow never swings round behind the head.
      for (const t of [0.25, 0.5, 0.75]) {
        const p = poseAt(sc, t);
        if (p.el[1] < p.sh[1])
          expect((p.el[0] - p.sh[0]) * face, `${ex.name} t=${t}`).toBeGreaterThan(-6);
      }
    }
  });
});
