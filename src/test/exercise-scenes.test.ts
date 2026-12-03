import { describe, expect, it } from "vitest";
import { bandLines, cableAnchor, patternFor, sceneFor, setupFor } from "@/components/ExerciseDemo";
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

  it("burpee box jump: ner i armhävningsläge på golvet, sedan upp på lådan", () => {
    const sc = scene("Burpee box jump");
    expect(sc.a.ha[1]).toBeGreaterThanOrEqual(89);
    expect(onBox(sc, sc.a, "ft")).toBe(false);
    expect(onBox(sc, sc.b, "ft") && onBox(sc, sc.b, "ft2")).toBe(true);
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

describe("gummibandet", () => {
  // The band is longest where the work ends, at b, except where the work ends at a.
  const LONGEST_AT_A: Record<string, string> = {
    "Armhävningar med band": "pressen uppåt slutar i läge a",
    "Knäböj med band": "uppresningen slutar stående, i läge a",
    "Chins med band": "bandet hjälper till: det är mest sträckt i botten, i läge a",
  };
  const NOT_STRETCHED: Record<string, string> = {
    "Spanish squat": "bandet håller knäna på plats, det sträcks inte",
    "Glute bridge med band": "bandet runt knäna arbetar åt sidan, ut ur bilden",
  };
  const length = (ex: (typeof EXERCISES)[number], t: number) =>
    bandLines(sceneFor(ex).sc, setupFor(ex), poseAt(sceneFor(ex).sc, t)).reduce(
      (s, [p, q]) => s + Math.hypot(q[0] - p[0], q[1] - p[1]),
      0,
    );

  it("bandet drar emot rörelsen: handen eller foten rör sig bort från fästet, längs bandet", () => {
    const wrong = EXERCISES.filter(
      (ex) => setupFor(ex).gear === "band" && !(ex.name in NOT_STRETCHED),
    ).flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      const [end, start] = ex.name in LONGEST_AT_A ? [0, 1] : [1, 0];
      const s0 = bandLines(sc, setupFor(ex), poseAt(sc, start));
      const s1 = bandLines(sc, setupFor(ex), poseAt(sc, end));
      return s0.flatMap(([p0, q0], i) => {
        const q1 = s1[i]![1];
        const move = [q1[0] - q0[0], q1[1] - q0[1]] as const;
        const m = Math.hypot(...move);
        if (m < 5) return [];
        const len = Math.hypot(q0[0] - p0[0], q0[1] - p0[1]) || 1;
        const along = (move[0] * (q0[0] - p0[0]) + move[1] * (q0[1] - p0[1])) / len;
        return along >= m / 2
          ? []
          : [`${ex.name} (band ${i}): ${along.toFixed(1)} av ${m.toFixed(1)}`];
      });
    });
    expect(wrong).toEqual([]);
  });

  it("bandet sträcks när övningen arbetar", () => {
    const wrong = EXERCISES.filter(
      (ex) => setupFor(ex).gear === "band" && !(ex.name in NOT_STRETCHED),
    ).flatMap((ex) => {
      const [end, start] = ex.name in LONGEST_AT_A ? [0, 1] : [1, 0];
      const d = length(ex, end) - length(ex, start);
      return d > 3 ? [] : [`${ex.name}: ${d.toFixed(1)}`];
    });
    expect(wrong).toEqual([]);
  });

  it("ingen bandövning talar om en trissa", () => {
    const wrong = EXERCISES.filter(
      (ex) => setupFor(ex).gear === "band" && /trissa/i.test(sceneFor(ex).sc.labels.join(" ")),
    ).map((ex) => ex.name);
    expect(wrong).toEqual([]);
  });

  it("spanish squat har bandet bakom knäna, sidosteg runt knäna", () => {
    for (const name of ["Spanish squat", "Sidosteg med band"]) {
      const ex = EXERCISES.find((e) => e.name === name)!;
      const sc = sceneFor(ex).sc;
      const p = poseAt(sc, 0.5);
      const [, to] = bandLines(sc, setupFor(ex), p)[0]!;
      expect(to, name).toEqual(p.kn);
    }
  });

  it("i glute kickbacks står det andra benet kvar på golvet", () => {
    const wrong = EXERCISES.filter((ex) => patternFor(ex) === "glute").flatMap((ex) => {
      const sc = sceneFor(ex).sc;
      return T.filter((t) => poseAt(sc, t).ft2[1] < 89).map((t) => `${ex.name} t=${t}`);
    });
    expect(wrong).toEqual([]);
  });
});

describe("sidoliggande", () => {
  const bend = (p: ReturnType<typeof scene>["a"]) => {
    const u = [p.kn[0] - p.hip[0], p.kn[1] - p.hip[1]];
    const v = [p.ft[0] - p.kn[0], p.ft[1] - p.kn[1]];
    const c =
      (u[0]! * v[0]! + u[1]! * v[1]!) / (Math.hypot(u[0]!, u[1]!) * Math.hypot(v[0]!, v[1]!));
    return (Math.acos(Math.min(1, Math.max(-1, c))) * 180) / Math.PI;
  };

  it("visas framifrån, med bröstet mot betraktaren", () => {
    for (const name of ["Clamshells", "Sidoliggande benlyft"]) {
      const sc = scene(name);
      expect(sc.view ?? viewOf(sc.a, sc.b), name).toBe("front");
    }
  });

  it("sidoliggande benlyft lyfter det övre benet rakt", () => {
    const sc = scene("Sidoliggande benlyft");
    expect(sc.b.ft[1]).toBeLessThan(sc.a.ft[1] - 12);
    expect(bend(sc.b)).toBeLessThan(10);
  });

  it("clamshells: knäna böjda, fötterna ihop och övre knät öppnas uppåt", () => {
    const sc = scene("Clamshells");
    expect(bend(sc.a)).toBeGreaterThan(45);
    expect(Math.hypot(sc.a.ft[0] - sc.b.ft[0], sc.a.ft[1] - sc.b.ft[1])).toBeLessThan(0.5);
    expect(sc.b.kn[1]).toBeLessThan(sc.a.kn[1] - 8);
  });
});

describe("hack squat-maskinen", () => {
  it("ryggen ligger mot en bakåtlutad dyna som glider längs skenan", () => {
    const tilt = (p: Record<"sh" | "hip", [number, number]>) =>
      (Math.atan2(p.hip[0] - p.sh[0], p.hip[1] - p.sh[1]) * 180) / Math.PI;
    const sc = scene("Hack squat");
    expect(sc.hackSled).toBe(true);
    const tilts = T.map((t) => tilt(poseAt(sc, t)));
    // Leaned back against the pad (the shoulders behind the hips) and at the sled's angle throughout.
    expect(Math.min(...tilts)).toBeGreaterThan(15);
    expect(Math.max(...tilts) - Math.min(...tilts)).toBeLessThan(3);
  });

  it("vänd benpress: ryggen ligger mot en pendel som svänger runt en led, inte längs en skena", () => {
    const sc = scene("Vänd benpress");
    expect(sc.hackSled).not.toBe(true);
    const pivot = sc.pendulum!;
    expect(pivot).toBeDefined();
    const r = (p: { sh: readonly number[] }) =>
      Math.hypot(p.sh[0]! - pivot[0], p.sh[1]! - pivot[1]);
    const R = r(sc.a);
    for (const t of T) expect(Math.abs(r(poseAt(sc, t)) - R), `t ${t}`).toBeLessThan(1);
    const back = (p: Record<"sh" | "hip", readonly number[]>) =>
      (Math.atan2(p.hip[1]! - p.sh[1]!, p.hip[0]! - p.sh[0]!) * 180) / Math.PI;
    expect(Math.abs(back(sc.b) - back(sc.a))).toBeGreaterThan(15);
    expect(sc.b.hip[1] - sc.a.hip[1]).toBeGreaterThan(10);
  });
});

describe("detaljer i maskiner och kabel", () => {
  it("multihip står i en maskin", () => {
    expect(setupFor(EXERCISES.find((e) => e.name === "Multihip")!).machine).toBe(true);
  });

  it("kabelcrunch rullar ner utan att hamna vid viktmagasinet", () => {
    const sc = scene("Kabelcrunch");
    for (const t of T) {
      const p = poseAt(sc, t);
      expect(Math.max(p.head[0], p.ha[0], p.el[0]), `t ${t}`).toBeLessThanOrEqual(78);
    }
  });
});

describe("bålövningarna visar sin egen rörelse, inte en enklare", () => {
  type Sc = ReturnType<typeof scene>;
  type Pt = readonly [number, number] | readonly number[];
  const dist = (p: Pt, q: Pt) => Math.hypot(p[0]! - q[0]!, p[1]! - q[1]!);
  /** Degrees above the floor of the line from p to q. */
  const rise = (p: Pt, q: Pt) =>
    (Math.atan2(Math.abs(q[1]! - p[1]!), Math.abs(q[0]! - p[0]!)) * 180) / Math.PI;
  const on = (q: Pt) => q[1]! >= 86;
  /** The leg is straight: hip to foot as long as the thigh and shin together. */
  const straight = (hip: Pt, kn: Pt, ft: Pt) =>
    dist(hip, ft) / (dist(hip, kn) + dist(kn, ft)) > 0.97;
  const at = (sc: Sc, t: number) => poseAt(sc, t);

  it("planka med axeltryck: raka armar, ena handen upp till motsatt axel", () => {
    const sc = scene("Planka med axeltryck");
    expect(on(sc.a.ha) && on(sc.a.ha2)).toBe(true);
    expect(dist(sc.a.sh, sc.a.ha)).toBeGreaterThan(24);
    expect(dist(sc.b.ha, sc.b.sh)).toBeLessThan(10);
    expect(on(sc.b.ha2)).toBe(true);
  });

  it("planka med benlyft: ena benet lyfts rakt, det andra står kvar", () => {
    const sc = scene("Planka med benlyft");
    expect(sc.b.ft[1]).toBeLessThan(sc.a.ft[1] - 8);
    expect(straight(sc.b.hip, sc.b.kn, sc.b.ft)).toBe(true);
    expect(on(sc.b.ft2)).toBe(true);
  });

  it("plankjack: händerna står kvar och fötterna hoppar", () => {
    const sc = scene("Plankjack");
    for (const t of [0, 0.5, 1]) expect(on(at(sc, t).ha), `t ${t}`).toBe(true);
    expect(on(sc.a.ft) && on(sc.b.ft)).toBe(true);
    expect(at(sc, 0.5).ft[1]).toBeLessThan(86);
    expect(sc.labels.join(" ")).toMatch(/isär/);
  });

  it("v-ups: ligger raklång och lyfter raka ben och överkropp till ett V", () => {
    const sc = scene("V-ups");
    expect(rise(sc.a.hip, sc.a.sh)).toBeLessThan(12);
    expect(rise(sc.a.hip, sc.a.ft)).toBeLessThan(12);
    expect(rise(sc.b.hip, sc.b.sh)).toBeGreaterThan(35);
    expect(rise(sc.b.hip, sc.b.ft)).toBeGreaterThan(35);
    expect(straight(sc.b.hip, sc.b.kn, sc.b.ft)).toBe(true);
    expect(dist(sc.b.ha, sc.b.kn)).toBeLessThan(12);
  });

  it("omvända crunches: knäna böjda över höften, höften lyfter mot bröstet", () => {
    const sc = scene("Omvända crunches");
    expect(rise(sc.a.hip, sc.a.kn)).toBeGreaterThan(60);
    expect(dist(sc.a.hip, sc.a.ft)).toBeLessThan(30);
    expect(sc.b.hip[1]).toBeLessThan(sc.a.hip[1] - 4);
    expect(dist(sc.b.kn, sc.b.sh)).toBeLessThan(dist(sc.a.kn, sc.a.sh) - 6);
  });

  it("sit-ups: från liggande hela vägen upp till sittande", () => {
    const sc = scene("Sit-ups");
    expect(rise(sc.a.hip, sc.a.sh)).toBeLessThan(12);
    expect(rise(sc.b.hip, sc.b.sh)).toBeGreaterThan(60);
    expect(on(sc.a.ft) && on(sc.b.ft)).toBe(true);
  });

  it("hängande benlyft: raka ben upp till höfthöjd", () => {
    const sc = scene("Hängande benlyft");
    expect(straight(sc.a.hip, sc.a.kn, sc.a.ft)).toBe(true);
    expect(straight(sc.b.hip, sc.b.kn, sc.b.ft)).toBe(true);
    expect(sc.b.ft[1]).toBeLessThanOrEqual(sc.b.hip[1] + 4);
    expect(sc.labels.join(" ")).not.toMatch(/knäna/);
  });

  it("fire hydrants: knät lyfts ut åt sidan, mot betraktaren", () => {
    const sc = scene("Fire hydrants");
    expect(sc.b.kn[1]).toBeLessThan(sc.a.kn[1] - 8);
    expect(sc.depth ?? []).toContain("kn");
    expect(sc.labels.join(" ")).toMatch(/sidan/);
    expect(sc.labels.join(" ")).not.toMatch(/taket/);
  });
});

describe("riktning och läge", () => {
  type Pt = readonly number[];
  const dist = (p: Pt, q: Pt) => Math.hypot(p[0]! - q[0]!, p[1]! - q[1]!);
  const view = (sc: ReturnType<typeof scene>) => sc.view ?? viewOf(sc.a, sc.b);

  it("skridskohopp visas framifrån och hoppar i sidled från ben till ben", () => {
    const sc = scene("Skridskohopp");
    expect(view(sc)).toBe("front");
    expect(Math.abs(sc.b.hip[0] - sc.a.hip[0])).toBeGreaterThan(20);
    expect(sc.a.ft2[1]).toBeGreaterThanOrEqual(89);
    expect(sc.a.ft[1]).toBeLessThan(86);
    expect(sc.b.ft[1]).toBeGreaterThanOrEqual(89);
    expect(sc.b.ft2[1]).toBeLessThan(86);
    const mid = poseAt(sc, 0.5);
    expect(Math.max(mid.ft[1], mid.ft2[1])).toBeLessThan(86);
  });

  it("laterala step-ups visas framifrån med lådan vid sidan", () => {
    const sc = scene("Laterala step-ups");
    expect(view(sc)).toBe("front");
    // The box is beside the foot that stays on the floor, not in front of it.
    expect(sc.box![0]).toBeGreaterThan(sc.a.ft2[0]);
  });

  it("skivstången ligger på ryggen i utfall och step-ups", () => {
    const names = EXERCISES.filter(
      (e) => setupFor(e).gear === "barbell" && patternFor(e) === "lunge",
    ).map((e) => e.name);
    expect(names).toEqual(
      expect.arrayContaining([
        "Step-ups med skivstång",
        "Bulgariska utfall med skivstång",
        "Smithmaskin utfall",
      ]),
    );
    for (const name of names) {
      const sc = scene(name);
      for (const t of [0, 0.5, 1]) {
        const p = poseAt(sc, t);
        expect(dist(p.ha, p.sh), `${name} t ${t}`).toBeLessThan(6);
      }
    }
  });

  it("rotationsmaskinen: sitter på sätet och vrider händerna i brösthöjd", () => {
    const sc = scene("Rotationsmaskin");
    expect(sc.bench).toBe("seat");
    for (const p of [sc.a, sc.b]) {
      expect(p.hip[1]).toBeGreaterThan(54);
      expect(p.hip[1]).toBeLessThan(62);
      expect(p.ft[1]).toBeGreaterThanOrEqual(89);
      expect(p.ha[1]).toBeGreaterThan(p.sh[1]);
      expect(p.ha[1]).toBeLessThan(p.sh[1] + 20);
    }
    expect(Math.abs(sc.a.ha[0] - sc.b.ha[0])).toBeGreaterThan(8);
  });
});

describe("omvända flyes och lutande sidolyft går att läsa", () => {
  type Pt = readonly number[];
  const rise = (p: Pt, q: Pt) =>
    (Math.atan2(Math.abs(q[1]! - p[1]!), Math.abs(q[0]! - p[0]!)) * 180) / Math.PI;
  const angle = (u: Pt, v: Pt) =>
    (Math.acos(
      (u[0]! * v[0]! + u[1]! * v[1]!) / (Math.hypot(u[0]!, u[1]!) * Math.hypot(v[0]!, v[1]!)),
    ) *
      180) /
    Math.PI;

  it("omvända flyes med hantlar visas från sidan: framåtlutad, armarna lyfts ut mot betraktaren", () => {
    for (const name of ["Omvänd flyes", "Omvänd flyes på bänk"]) {
      const sc = scene(name);
      expect(sc.view ?? viewOf(sc.a, sc.b), name).toBe("side");
      expect(sc.chest, name).toBe("down");
      expect(rise(sc.a.hip, sc.a.sh), name).toBeLessThan(40);
      expect(sc.a.ha[1], name).toBeGreaterThan(sc.a.sh[1] + 20);
      expect(sc.b.ha[1], name).toBeLessThan(sc.b.sh[1] + 12);
      expect(sc.depth ?? [], name).toEqual(expect.arrayContaining(["el", "ha"]));
    }
    expect(scene("Omvänd flyes på bänk").bench).toBe("high");
  });

  it("lutande sidolyft på bänk: ligger på sidan framifrån, armen går i en båge från höften", () => {
    const sc = scene("Lutande sidolyft på bänk");
    expect(sc.view).toBe("front");
    const r = rise(sc.a.hip, sc.a.sh);
    expect(r).toBeGreaterThan(25);
    expect(r).toBeLessThan(60);
    const torso = (p: typeof sc.a) => [p.hip[0] - p.sh[0], p.hip[1] - p.sh[1]];
    const arm = (p: typeof sc.a) => [p.ha[0] - p.sh[0], p.ha[1] - p.sh[1]];
    expect(angle(torso(sc.a), arm(sc.a))).toBeLessThan(30);
    expect(Math.abs(angle(torso(sc.b), arm(sc.b)) - 90)).toBeLessThan(20);
    // The arm swings away from the bench, above the body, not through it.
    const mid = poseAt(sc, 0.5);
    const cross = (u: number[], v: number[]) => u[0]! * v[1]! - u[1]! * v[0]!;
    expect(Math.sign(cross(torso(mid), arm(mid)))).toBe(Math.sign(cross(torso(sc.b), arm(sc.b))));
  });
});
