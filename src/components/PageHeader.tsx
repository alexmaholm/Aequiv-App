import type { ReactNode } from "react";

/** One header for every tab, so the title stays put when the tab changes. */
export function PageHeader({
  title,
  sub,
  action,
}: {
  title: string;
  sub?: string | undefined;
  action?: ReactNode;
}) {
  return (
    <header
      className={`flex items-center justify-between gap-3 pb-2 pt-2 ${sub || action ? "min-h-[4.5rem]" : ""}`}
    >
      <div className="self-start">
        <h1 className="text-[2rem] font-semibold leading-[1.1] tracking-[-0.03em]">{title}</h1>
        {sub && <p className="mt-1 text-sm text-muted-foreground">{sub}</p>}
      </div>
      {action}
    </header>
  );
}
