import { act, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useTweenNumber } from "@/hooks/use-tween-number";

function Shown({ value, id }: { value: number; id?: string }) {
  return <p data-testid="n">{useTweenNumber(value, id)}</p>;
}
const n = () => Number(screen.getByTestId("n").textContent);
const wait = (ms: number) => act(() => new Promise<void>((r) => setTimeout(r, ms)));

describe("useTweenNumber", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("räknar vidare från senast visade tal när vyn öppnas igen", async () => {
    const first = render(<Shown value={2650} id="a" />);
    expect(n()).toBe(2650);
    first.unmount();
    render(<Shown value={2010} id="a" />);
    expect(n()).toBeGreaterThan(2010);
    await wait(900);
    expect(n()).toBe(2010);
  });

  it("visar talet direkt utan nyckel och vid reducerad rörelse", async () => {
    const first = render(<Shown value={500} />);
    expect(n()).toBe(500);
    first.unmount();
    vi.stubGlobal("matchMedia", () => ({ matches: true }));
    const second = render(<Shown value={900} id="b" />);
    second.unmount();
    render(<Shown value={100} id="b" />);
    await wait(0);
    expect(n()).toBe(100);
  });
});
