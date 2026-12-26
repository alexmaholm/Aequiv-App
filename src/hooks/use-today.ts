import { useEffect, useState } from "react";
import { dateKey } from "@/lib/balans";

/** Today's date, kept right when the app stays open past midnight or wakes up on a new day. */
export function useToday(): string {
  const [today, setToday] = useState(() => dateKey());
  useEffect(() => {
    const check = () => setToday(dateKey());
    const id = setInterval(check, 30_000);
    document.addEventListener("visibilitychange", check);
    window.addEventListener("focus", check);
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", check);
      window.removeEventListener("focus", check);
    };
  }, []);
  return today;
}
