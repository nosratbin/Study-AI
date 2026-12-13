"use client";
// obsidianui.dev/r/analytics-dashboard (ui.tsx `Digits`), MIT. Trimmed to what the dashboard uses.

import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";
import { NumberAnimation } from "./number-animation";

/**
 * Slot-machine number. It shows 0 first, then rolls up to the real value after `delay` ms,
 * so the roll lands once its card has faded in. Later changes spin from what is on screen.
 */
export function Digits({ value, delay = 0, className }: { value: number; delay?: number; className?: string }) {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const wait = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : delay;
    const t = window.setTimeout(() => setReady(true), wait);
    return () => window.clearTimeout(t);
  }, [delay]);
  return <NumberAnimation value={ready ? value : 0} align="end" className={cn("tabular-nums", className)} />;
}
