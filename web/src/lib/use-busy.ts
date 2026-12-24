import { useEffect, useState } from "react";

/**
 * Busy state for a button that opens another site (checkout, Google). The button stays busy while the browser leaves, and
 * the browser's Back button can bring this page back exactly as it was, so the state goes back to `idle` then.
 */
export function useBusy<T>(idle: T) {
  const [busy, setBusy] = useState(idle);
  useEffect(() => {
    const onShow = (e: PageTransitionEvent) => e.persisted && setBusy(() => idle);
    window.addEventListener("pageshow", onShow);
    return () => window.removeEventListener("pageshow", onShow);
  }, [idle]);
  return [busy, setBusy] as const;
}
