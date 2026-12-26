import { render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TechniqueCoach } from "@/components/TechniqueCoach";
import { EXERCISES, type ExercisePreset } from "@/lib/exercises";

const clip = vi.hoisted(() => ({ value: null as { video: string; poster: string } | null }));
vi.mock("@/lib/exerciseClips", () => ({ clipFor: () => clip.value }));

const squat = EXERCISES.find((e) => /knäböj/i.test(e.name))!;

describe("teknikvyn med 3D-klipp", () => {
  afterEach(() => {
    clip.value = null;
    vi.unstubAllGlobals();
  });

  it("technique view plays the clip when one exists", () => {
    clip.value = { video: "/k.mp4", poster: "/k.jpg" };
    const { container } = render(<TechniqueCoach ex={squat} />);
    const v = container.querySelector("video")!;
    expect(v.getAttribute("src")).toBe("/k.mp4");
    expect(v.getAttribute("poster")).toBe("/k.jpg");
    expect(v.getAttribute("aria-label")).toBe(`Teknikguide: ${squat.name}`);
    expect(v.loop).toBe(true);
    expect(v.muted).toBe(true);
    expect(v.hasAttribute("playsinline")).toBe(true);
    expect(v.autoplay).toBe(true);
  });

  it("custom exercise falls back to the 2D figure", () => {
    const own: ExercisePreset = { ...squat, id: "egen-x", name: "Min egen övning", custom: true };
    const { container } = render(<TechniqueCoach ex={own} />);
    expect(container.querySelector("video")).toBeNull();
    expect(container.querySelector('svg[role="img"]')).not.toBeNull();
  });

  it("reduced motion shows the poster with controls", () => {
    clip.value = { video: "/k.mp4", poster: "/k.jpg" };
    vi.stubGlobal("matchMedia", (q: string) => ({ matches: q.includes("reduce") }));
    const { container } = render(<TechniqueCoach ex={squat} />);
    const v = container.querySelector("video")!;
    expect(v.autoplay).toBe(false);
    expect(v.controls).toBe(true);
  });
});
