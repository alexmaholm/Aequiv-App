import type { ReactNode } from "react";
import { Link, useRouter } from "@tanstack/react-router";

/**
 * A back link that works like a native back button: it returns to the page you came from, so the
 * history, iOS swipe back and Android's back button stay in step. Opened directly, it goes to `to`.
 */
export function BackLink({
  to,
  className,
  children,
}: {
  to: "/profil" | "/installningar";
  className?: string;
  children: ReactNode;
}) {
  const router = useRouter();
  return (
    <Link
      to={to}
      className={className}
      onClick={(e) => {
        if (!router.history.canGoBack()) return;
        e.preventDefault();
        router.history.back();
      }}
    >
      {children}
    </Link>
  );
}
