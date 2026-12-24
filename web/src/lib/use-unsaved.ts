import { useCallback, useEffect, useRef } from "react";

const warn = (e: BeforeUnloadEvent) => e.preventDefault();

/**
 * Guards typed text. Call `touch` when a field changes, `clear` after saving, and only close the form when `leave()` is true.
 * Closing the tab warns too, but only while something is unsaved (an idle listener would keep the page out of the back/forward cache).
 */
export function useUnsaved(question: string) {
  const dirty = useRef(false);
  const clear = useCallback(() => {
    dirty.current = false;
    window.removeEventListener("beforeunload", warn);
  }, []);
  const touch = useCallback(() => {
    dirty.current = true;
    window.addEventListener("beforeunload", warn);
  }, []);
  const leave = useCallback(() => {
    if (dirty.current && !window.confirm(question)) return false;
    clear();
    return true;
  }, [question, clear]);
  useEffect(() => clear, [clear]);
  return { touch, clear, leave };
}
