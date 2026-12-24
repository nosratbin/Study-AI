import { useCallback, useEffect, useRef } from "react";

/** True for a plain click on a link that would replace this page inside the app. Other links open elsewhere or unload the page. */
function leavesPage(e: MouseEvent) {
  const a = e.target instanceof Element ? e.target.closest<HTMLAnchorElement>("a[href]") : null;
  return !!a && !e.button && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && a.target !== "_blank" && !a.hasAttribute("download") &&
    a.origin === location.origin && a.pathname + a.search !== location.pathname + location.search;
}

/**
 * Guards typed text. Call `touch` when a field changes, `clear` after saving, and only close the form when `leave()` is true.
 * Links inside the app ask first and closing the tab warns, but only while something is unsaved (an idle beforeunload listener
 * would keep the page out of the back/forward cache). The browser's Back button isn't covered.
 */
export function useUnsaved(question: string) {
  const guard = useRef<AbortController | null>(null); // set while something is unsaved
  const clear = useCallback(() => {
    guard.current?.abort();
    guard.current = null;
  }, []);
  const leave = useCallback(() => {
    if (guard.current && !window.confirm(question)) return false;
    clear();
    return true;
  }, [question, clear]);
  const touch = useCallback(() => {
    if (guard.current) return;
    guard.current = new AbortController();
    const { signal } = guard.current;
    window.addEventListener("beforeunload", (e) => e.preventDefault(), { signal });
    // Capture phase, so it runs before the router's own click handler.
    document.addEventListener("click", (e) => {
      if (!leavesPage(e) || leave()) return;
      e.preventDefault();
      e.stopPropagation();
    }, { capture: true, signal });
  }, [leave]);
  useEffect(() => clear, [clear]);
  return { touch, clear, leave };
}
