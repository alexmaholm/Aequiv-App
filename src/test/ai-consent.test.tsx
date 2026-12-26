import { act, fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { AiConsentDialog } from "@/components/AiConsentDialog";
import { hasAiConsent, requestAiConsent, revokeAiConsent } from "@/lib/ai-consent";
import { resetAll } from "@/lib/balans";

vi.mock("@tanstack/react-router", () => ({
  Link: ({ children }: { children: React.ReactNode }) => <a href="/">{children}</a>,
}));

beforeEach(() => revokeAiConsent());

async function ask() {
  let answer!: Promise<boolean>;
  await act(async () => {
    answer = requestAiConsent();
  });
  return answer;
}

it("is no when nothing can ask the question", async () => {
  expect(await requestAiConsent()).toBe(false);
});

it("asks until the user says yes, then remembers it", async () => {
  render(<AiConsentDialog />);
  let answer: boolean | undefined;
  await act(async () => void requestAiConsent().then((a) => (answer = a)));
  expect(screen.getByText(/Google Gemini/)).toBeInTheDocument();
  await act(async () => void fireEvent.click(screen.getByText("Inte nu")));
  expect(answer).toBe(false);
  expect(hasAiConsent()).toBe(false);

  await act(async () => void requestAiConsent().then((a) => (answer = a)));
  await act(async () => void fireEvent.click(screen.getByText("Tillåt")));
  expect(answer).toBe(true);
  expect(await ask()).toBe(true);
});

it("is forgotten when the device is cleared", async () => {
  render(<AiConsentDialog />);
  await act(async () => void requestAiConsent());
  await act(async () => void fireEvent.click(screen.getByText("Tillåt")));
  expect(hasAiConsent()).toBe(true);
  act(() => resetAll());
  expect(hasAiConsent()).toBe(false);
});
