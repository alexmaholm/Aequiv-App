import { describe, expect, it } from "vitest";
import { cableAnchor, patternFor, sceneFor, setupFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { faceOf, viewOf } from "@/lib/figurePose";
import { poseAt } from "@/lib/poseMotion";
import { T } from "./figureChecks";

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

  it("omvända flyes och rear delt-flyes: händerna går aldrig över axelhöjd", () => {
    const flyes = EXERCISES.filter((e) => ["revfly", "reardelt"].includes(patternFor(e)));
    expect(flyes.length).toBeGreaterThanOrEqual(5);
    const high = flyes.flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      return T.filter((t) => {
        const p = poseAt(sc, t);
        return p.ha[1] < p.sh[1] - 2 || p.ha2[1] < p.sh[1] - 2;
      }).map((t) => `${ex.name} t=${t}`);
    });
    expect(high).toEqual([]);
  });

  it("nerifrån börjar under höften och slutar i axelhöjd eller högre", () => {
    const lows = EXERCISES.filter((e) => setupFor(e).cable && /nerifrån/i.test(e.name));
    expect(lows.length).toBeGreaterThanOrEqual(2);
    const wrong = lows.flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      const start = poseAt(sc, 0);
      const end = poseAt(sc, 1);
      return [
        ...(start.ha[1] > start.hip[1] ? [] : [`${ex.name} börjar vid y=${start.ha[1]}`]),
        ...(end.ha[1] <= end.sh[1] + 3 ? [] : [`${ex.name} slutar vid y=${end.ha[1]}`]),
      ];
    });
    expect(wrong).toEqual([]);
  });

  it("kabelns fäste stämmer med nerifrån och uppifrån i namnet", () => {
    const wrong = EXERCISES.flatMap((ex) => {
      const at = cableAnchor(sceneFor(ex).sc, setupFor(ex));
      if (!at) return [];
      if (/nerifrån/i.test(ex.name) && at[1] < 80) return [`${ex.name} y=${at[1]}`];
      if (/uppifrån/i.test(ex.name) && at[1] > 20) return [`${ex.name} y=${at[1]}`];
      return [];
    });
    expect(wrong).toEqual([]);
  });

  it("dragkedja i kabel drar från golvet", () => {
    const ex = EXERCISES.find((e) => e.name === "Dragkedja i kabel")!;
    expect(cableAnchor(sceneFor(ex).sc, setupFor(ex))![1]).toBeGreaterThanOrEqual(85);
  });

  it("kabelpress och Pallof press visas från sidan", () => {
    for (const name of ["Kabelpress", "Bröstpress med band", "Pallof press med hållning"]) {
      const sc = scene(name);
      expect(sc.view ?? viewOf(sc.a, sc.b), name).toBe("side");
    }
  });
});

describe("bänkens lutning", () => {
  const benchEx = (re: RegExp) =>
    EXERCISES.filter((ex) => re.test(ex.name.toLowerCase()) && sceneFor(ex).sc.bench);

  it("nedåtlutande bänk: huvudet ligger lägre än höften hela repetitionen", () => {
    const list = benchEx(/nedåtlutande|decline/);
    expect(list.length).toBeGreaterThan(0);
    const wrong = list.flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      return T.filter((t) => {
        const p = poseAt(sc, t);
        return p.head[1] <= p.hip[1];
      }).map((t) => `${ex.name} t=${t}`);
    });
    expect(wrong).toEqual([]);
  });

  it("nedåtlutande räknas inte som lutande", () => {
    for (const ex of benchEx(/nedåtlutande/)) expect(setupFor(ex).incline).toBe(false);
  });
});

describe("namnen matchas rätt", () => {
  it("nedåtlutande armhävningar har fötterna på bänken och tränar övre bröstet", () => {
    const ex = EXERCISES.find((e) => e.name === "Nedåtlutande armhävningar")!;
    expect(sceneFor(ex).sc.labels.join(" ")).toMatch(/fötterna på bänken/i);
    expect(setupFor(ex).primary).toMatch(/övre bröst/i);
  });

  it("bencurl med boll och glidande bencurl ritas utan maskin", () => {
    for (const name of ["Bencurl med boll", "Glidande bencurl"]) {
      const ex = EXERCISES.find((e) => e.name === name)!;
      expect(setupFor(ex).machine, name).toBe(false);
    }
  });
});

describe("posen stämmer med övningen", () => {
  it("negativa chins börjar i toppläget och sänker kroppen", () => {
    const sc = scene("Negativa chins");
    expect(sc.a.sh[1]).toBeLessThan(sc.b.sh[1] - 8);
  });

  it("waiters walk håller vikten över huvudet hela vägen", () => {
    const sc = scene("Waiters walk");
    const low = T.filter((t) => {
      const p = poseAt(sc, t);
      return p.ha[1] >= p.head[1];
    });
    expect(low).toEqual([]);
  });

  it("good mornings bär stången på övre ryggen, inte i händerna", () => {
    const sc = scene("Good mornings");
    const off = T.filter((t) => {
      const p = poseAt(sc, t);
      return Math.hypot(p.ha[0] - p.sh[0], p.ha[1] - p.sh[1]) > 10;
    });
    expect(off).toEqual([]);
  });

  it("armhävningar på knä och kneeling press står på knäna", () => {
    for (const name of ["Armhävningar på knä", "Kneeling press"]) {
      const sc = scene(name);
      const up = T.filter((t) => {
        const p = poseAt(sc, t);
        return p.kn[1] < 86 || p.kn2[1] < 86;
      });
      expect(up, name).toEqual([]);
    }
  });

  it("den som hänger i stången har fötterna ovanför golvet", () => {
    const wrong = EXERCISES.flatMap((e) => {
      const sc = sceneFor(e).sc;
      if (!sc.bar) return [];
      return T.filter((t) => {
        const p = poseAt(sc, t);
        return p.ha[1] < 12 && Math.max(p.ft[1], p.ft2[1]) > 88;
      }).map((t) => `${e.name} t=${t}`);
    });
    expect([...new Set(wrong.map((w) => w.split(" t=")[0]))]).toEqual([]);
  });

  it("i framvy byter benen inte sida", () => {
    // Curtsy-utfall crosses one leg behind the other on purpose.
    const CROSSES = [/curtsy/i];
    const wrong = EXERCISES.flatMap((e) => {
      const sc = sceneFor(e).sc;
      if ((sc.view ?? viewOf(sc.a, sc.b)) !== "front" || CROSSES.some((re) => re.test(e.name)))
        return [];
      const side = T.map((t) => {
        const p = poseAt(sc, t);
        return Math.sign(Math.round(p.ft[0] - p.ft2[0]));
      }).filter((s) => s !== 0);
      return new Set(side).size > 1 ? [e.name] : [];
    });
    expect(wrong).toEqual([]);
  });
});

describe("lådan, bänken och fötterna", () => {
  type Sc = ReturnType<typeof scene>;
  type End = "ft" | "ft2" | "ha";
  const onBox = (sc: Sc, p: Sc["a"], j: End) => {
    const box = sc.box;
    if (!box) return false;
    const [x, top, w] = box;
    const q = p[j];
    return q[0] >= x - 1 && q[0] <= x + w + 1 && Math.abs(q[1] - top) <= 2;
  };
  const same = (u: readonly number[], v: readonly number[]) =>
    Math.hypot(u[0]! - v[0]!, u[1]! - v[1]!);

  it("step-ups: främre foten står på lådan och kroppen kliver upp", () => {
    for (const name of ["Bänksteg", "Step-ups med skivstång", "Laterala step-ups"]) {
      const sc = scene(name);
      expect(onBox(sc, sc.a, "ft") && onBox(sc, sc.b, "ft"), name).toBe(true);
      expect(sc.b.hip[1], name).toBeLessThan(sc.a.hip[1] - 8);
    }
  });

  it("boxjumps landar med båda fötterna på lådan", () => {
    const sc = scene("Boxjumps");
    expect(onBox(sc, sc.b, "ft") && onBox(sc, sc.b, "ft2")).toBe(true);
  });

  it("bulgariska utfall: bakre foten på bänken och fötterna står still", () => {
    for (const name of [
      "Bulgariska utfall",
      "Bulgariska utfall med skivstång",
      "Bulgarian med kroppsvikt",
    ]) {
      const sc = scene(name);
      expect(onBox(sc, sc.a, "ft2") && onBox(sc, sc.b, "ft2"), name).toBe(true);
      // Knees either side of the hip would otherwise read as legs seen from the front.
      expect(sc.view ?? viewOf(sc.a, sc.b), name).toBe("side");
      expect(same(sc.a.ft, sc.b.ft), name).toBeLessThan(0.5);
      expect(same(sc.a.ft2, sc.b.ft2), name).toBeLessThan(0.5);
    }
  });

  it("lutande armhävningar har händerna på bänken, nedåtlutande fötterna", () => {
    const inc = scene("Lutande armhävningar");
    expect(onBox(inc, inc.a, "ha") && onBox(inc, inc.b, "ha")).toBe(true);
    const dec = scene("Nedåtlutande armhävningar");
    expect(onBox(dec, dec.a, "ft") && onBox(dec, dec.b, "ft")).toBe(true);
  });

  it("ringrodd med fötterna upp har fötterna på en låda", () => {
    const sc = scene("Ringrodd med fötterna upp");
    expect(onBox(sc, sc.a, "ft") && onBox(sc, sc.b, "ft")).toBe(true);
  });

  it("statiska utfall sänker kroppen med fötterna kvar", () => {
    for (const name of ["Statisk utfallshållning", "Utfallssteg på stället"]) {
      const sc = scene(name);
      expect(same(sc.a.ft, sc.b.ft), name).toBeLessThan(0.5);
      expect(same(sc.a.ft2, sc.b.ft2), name).toBeLessThan(0.5);
      expect(sc.b.hip[1], name).toBeGreaterThan(sc.a.hip[1] + 6);
    }
  });

  it("bakåtutfall: främre foten står kvar och den bakre kliver bakåt", () => {
    const sc = scene("Bakåtutfall");
    expect(same(sc.a.ft, sc.b.ft)).toBeLessThan(0.5);
    expect(sc.b.ft2[0]).toBeLessThan(sc.a.ft2[0] - 15);
  });
});
