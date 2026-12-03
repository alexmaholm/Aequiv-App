import { act, render, waitFor } from "@testing-library/react";
import { toast } from "sonner";
import { describe, expect, it } from "vitest";

import { Toaster } from "@/components/ui/sonner";

// The app draws under the status bar and the Dynamic Island (viewport-fit=cover), so a toast at
// the top must start below the top safe area or the island covers it.
describe("Toaster", () => {
  it("places toasts below the top safe area", async () => {
    render(<Toaster position="top-center" />);
    act(() => {
      toast("Du är inloggad");
    });

    const list = await waitFor(() => {
      const el = document.querySelector<HTMLElement>("[data-sonner-toaster]");
      expect(el).not.toBeNull();
      return el!;
    });
    expect(list.style.getPropertyValue("--mobile-offset-top")).toContain("safe-area-inset-top");
    expect(list.style.getPropertyValue("--offset-top")).toContain("safe-area-inset-top");
  });
});
