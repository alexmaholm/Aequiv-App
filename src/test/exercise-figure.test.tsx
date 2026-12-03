import { render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { ExerciseDemo, sceneFor, setupFor } from "@/components/ExerciseDemo";
import { EXERCISES } from "@/lib/exercises";
import { faceOf } from "@/lib/figurePose";
import { poseAt } from "@/lib/poseMotion";

describe("övningsfiguren", () => {
  it("ritar varje övning, från start till topp, utan trasig geometri", () => {
    const bad: string[] = [];
    for (const ex of EXERCISES) {
      for (const t of [0, 0.5, 1]) {
        const html = renderToStaticMarkup(<ExerciseDemo ex={ex} still={t} />);
        if (html.includes("NaN")) bad.push(`${ex.name} @${t}: NaN`);
        if (!html.includes("rgba(0,0,0,0.32)")) bad.push(`${ex.name} @${t}: ingen figur`);
      }
    }
    expect(bad).toEqual([]);
  }, 120_000);
});

describe("stegtexten under figuren", () => {
  // jsdom lays out no text: give every glyph a width, as the browser would.
  const width = 3;
  beforeAll(() => {
    Object.defineProperty(SVGElement.prototype, "getComputedTextLength", {
      configurable: true,
      value(this: SVGElement) {
        return (
          (this.textContent ?? "").length * width * (Number(this.getAttribute("font-size")) / 6.5)
        );
      },
    });
  });
  afterAll(() => {
    delete (SVGElement.prototype as { getComputedTextLength?: unknown }).getComputedTextLength;
  });

  const label = (name: string) => {
    const { container, unmount } = render(
      <ExerciseDemo ex={EXERCISES.find((e) => e.name === name)!} still={0} />,
    );
    const text = [...container.querySelectorAll("text")].find(
      (t) => t.textContent === sceneFor(EXERCISES.find((e) => e.name === name)!).sc.labels[0],
    )!;
    const size = Number(text.getAttribute("font-size"));
    unmount();
    return size;
  };

  it("en lång text krymper så att den ryms inom figurens bredd", () => {
    const name = "Rear delt cuff flyes";
    const text = sceneFor(EXERCISES.find((e) => e.name === name)!).sc.labels[0];
    const size = label(name);
    expect(text.length * width * (size / 6.5)).toBeLessThanOrEqual(92);
  });

  it("en kort text behåller sin storlek", () => {
    expect(label("Clamshells")).toBe(6.5);
  });

  it("mäter färdigt fast webbläsarens bredd inte är exakt proportionell mot storleken", () => {
    // A browser rounds glyph widths, so every measurement differs a little; this must not loop.
    let calls = 0;
    Object.defineProperty(SVGElement.prototype, "getComputedTextLength", {
      configurable: true,
      value(this: SVGElement) {
        calls += 1;
        const len = (this.textContent ?? "").length * width;
        return len * (Number(this.getAttribute("font-size")) / 6.5) + (calls % 2) * 0.3;
      },
    });
    expect(() => label("Rear delt cuff flyes")).not.toThrow();
    expect(calls).toBeLessThan(5);
  });
});

describe("redskapen syns", () => {
  const drawn = (name: string, still: number) => {
    const ex = EXERCISES.find((e) => e.name === name)!;
    const { container, unmount } = render(<ExerciseDemo ex={ex} still={still} />);
    return { container, unmount, pose: poseAt(sceneFor(ex).sc, still) };
  };
  const nums = (d: string) => (d.match(/-?\d+(\.\d+)?/g) ?? []).map(Number);

  it("hopprepet går över huvudet i början och under fötterna i hoppet", () => {
    for (const name of ["Hoppa hopprep", "Dubbla hopprep"]) {
      for (const still of [0, 1]) {
        const { container, unmount, pose } = drawn(name, still);
        const rope = container.querySelector('[data-gear="jumprope"]');
        expect(rope, `${name} ${still}`).not.toBeNull();
        // M x0 y0 C c1x c c2x c x3 y3: the lowest or highest point of the loop is at its middle.
        const [, y0, , c, , , , y3] = nums(rope!.getAttribute("d") ?? "");
        const apex = 0.125 * (y0! + y3!) + 0.75 * c!;
        const feet = Math.max(pose.ft[1], pose.ft2[1]);
        if (still === 0) expect(apex, name).toBeLessThan(pose.head[1] - 6);
        else {
          expect(feet, name).toBeLessThan(88);
          expect(apex, name).toBeGreaterThan(feet);
        }
        unmount();
      }
    }
  });

  it("stavgång har en stav i varje hand, snett bakåt ner i golvet", () => {
    for (const still of [0, 1]) {
      const { container, unmount, pose } = drawn("Stavgång", still);
      const poles = [...container.querySelectorAll('[data-gear="pole"]')];
      expect(poles).toHaveLength(2);
      for (const pole of poles) {
        const [x1, y1, x2, y2] = ["x1", "y1", "x2", "y2"].map((k) => Number(pole.getAttribute(k)));
        const hand = [pose.ha, pose.ha2].find((h) => Math.hypot(h[0] - x1!, h[1] - y1!) < 4);
        expect(hand).toBeDefined();
        expect(y2).toBe(91);
        expect(x2!).toBeLessThan(hand![0] - 5);
      }
      unmount();
    }
  });

  it("wall balls och slam ball har en boll i händerna", () => {
    for (const name of ["Wall balls", "Slam ball"]) {
      for (const still of [0, 1]) {
        const { container, unmount } = drawn(name, still);
        expect(container.querySelector('[data-gear="medball"]'), `${name} ${still}`).not.toBeNull();
        unmount();
      }
    }
  });

  it("wall balls: bollen vid bröstet i botten, armarna upp mot väggen i toppen", () => {
    const { pose: low, unmount: u0 } = drawn("Wall balls", 0);
    u0();
    const { pose: high, unmount: u1 } = drawn("Wall balls", 1);
    u1();
    expect(low.hip[1]).toBeGreaterThan(65);
    expect(Math.hypot(low.ha[0] - low.sh[0], low.ha[1] - low.sh[1])).toBeLessThan(12);
    expect(high.ha[1]).toBeLessThan(high.head[1]);
    expect(high.ha[0]).toBeGreaterThan(high.sh[0] + 8);
  });

  it("framåtlyft med viktskiva håller en viktskiva, inte en hantel", () => {
    expect(setupFor(EXERCISES.find((e) => e.name === "Framåtlyft med viktskiva")!).gear).toBe(
      "plate",
    );
    const { container, unmount } = drawn("Framåtlyft med viktskiva", 1);
    expect(container.querySelector('[data-gear="plate"]')).not.toBeNull();
    unmount();
  });
});

describe("gummibandet och kettlebellen ritas rätt", () => {
  const show = (name: string, still = 0) =>
    render(<ExerciseDemo ex={EXERCISES.find((e) => e.name === name)!} still={still} />);

  it("bandet från golvet syns framför kroppen, utom när det går upp längs ryggen", () => {
    const after = (name: string) => {
      const { container, unmount } = show(name);
      const figure = container.querySelector("[data-figure]")!;
      const band = container.querySelector("[data-band]")!;
      expect(figure, name).not.toBeNull();
      expect(band, name).not.toBeNull();
      const following = !!(figure.compareDocumentPosition(band) & Node.DOCUMENT_POSITION_FOLLOWING);
      unmount();
      return following;
    };
    for (const name of [
      "Knäböj med band",
      "Axelpress med band",
      "Bandrodd",
      "Bicepscurls med band",
    ])
      expect(after(name), name).toBe(true);
    // The hands start behind the head, so the band runs up the back.
    expect(after("Triceps overhead med band")).toBe(false);
    // A band fixed to the room (a door, a post) is drawn behind the body as before.
    const anchored = EXERCISES.find((e) => sceneFor(e).sc.band && !sceneFor(e).sc.bandBetween)!;
    expect(after(anchored.name), anchored.name).toBe(false);
  });

  it("kettlebellen i waiters walk vilar på underarmen, inne i bilden", () => {
    const { container, unmount } = show("Waiters walk");
    const bell = container.querySelector('[data-gear="kettlebell"]')!;
    expect(bell).not.toBeNull();
    const [, ty] = (bell.parentElement!.getAttribute("transform") ?? "")
      .match(/-?\d+(\.\d+)?/g)!
      .map(Number);
    const circle = bell.querySelector("circle")!;
    const top = ty! + Number(circle.getAttribute("cy")) - Number(circle.getAttribute("r"));
    expect(top).toBeGreaterThanOrEqual(0);
    // The handle's heights are the V commands of its path.
    const d = bell.querySelector("path")!.getAttribute("d") ?? "";
    const ys = [...d.matchAll(/V(-?\d+(?:\.\d+)?)/g)].map((m) => Number(m[1]));
    expect(ys.length).toBe(2);
    expect(ty! + Math.min(...ys)).toBeGreaterThanOrEqual(0);
    // Overhead it rests on the back of the forearm, behind the hand.
    const sc = sceneFor(EXERCISES.find((e) => e.name === "Waiters walk")!).sc;
    const face = faceOf(sc.a, sc.b, sc.chest, sc.mid);
    expect(Number(circle.getAttribute("cx")) * face).toBeLessThan(0);
    unmount();
  });

  it("framifrån hänger kettlebellen mitt på underarmen, inte vid sidan", () => {
    const { container, unmount } = show("Kettlebell windmill");
    const circle = container.querySelector('[data-gear="kettlebell"] circle')!;
    expect(Number(circle.getAttribute("cx") ?? 0)).toBe(0);
    unmount();
  });

  it("multihip: maskinens spak följer låret, med dynan bakom knät", () => {
    const sc = sceneFor(EXERCISES.find((e) => e.name === "Multihip")!).sc;
    // The figure faces right in this scene; "behind" below assumes it.
    expect(sc.a.ha[0]).toBeGreaterThan(sc.a.sh[0]);
    for (const still of [0, 1]) {
      const { container, unmount } = show("Multihip", still);
      expect(container.querySelector('[data-machine="multihip"]'), `${still}`).not.toBeNull();
      const pad = container.querySelector('[data-gear="hiplever"] [data-pad]');
      expect(pad, `${still}`).not.toBeNull();
      const c = [Number(pad!.getAttribute("cx")), Number(pad!.getAttribute("cy"))] as const;
      unmount();
      const p = poseAt(sc, still);
      expect(Math.hypot(c[0] - p.kn[0], c[1] - p.kn[1]), `${still}`).toBeLessThan(9);
      // On the back of the thigh: to the left of the thigh line when it points down.
      const L = Math.hypot(p.kn[0] - p.hip[0], p.kn[1] - p.hip[1]);
      const back = [-(p.kn[1] - p.hip[1]) / L, (p.kn[0] - p.hip[0]) / L] as const;
      const off = (c[0] - p.hip[0]) * back[0] + (c[1] - p.hip[1]) * back[1];
      expect(off, `${still}`).toBeGreaterThan(3);
    }
  });
});
