// Which side of its trigger a dropdown panel opens on. Measured against the visible area (the window and every
// clipping ancestor), not just the window: a list inside the tutor's chat box on a phone had window room below, so it
// opened downward and was cut off. Every dropdown uses this; eslint flags a panel pinned with top-full/bottom-full.

export type DropSide = "top" | "bottom";

/** Pure rule: open upward only when the panel doesn't fit below and there's more room above. */
export function pickSide(trigger: { top: number; bottom: number }, visible: { top: number; bottom: number }, panelHeight: number): DropSide {
  const below = visible.bottom - trigger.bottom;
  const above = trigger.top - visible.top;
  return below < panelHeight + 16 && above > below ? "top" : "bottom";
}

export function dropSide(trigger: HTMLElement, panelHeight: number): DropSide {
  const visible = { top: 0, bottom: window.innerHeight };
  for (let el = trigger.parentElement; el && el !== document.body; el = el.parentElement) {
    const { overflowX, overflowY } = getComputedStyle(el);
    if (overflowX === "visible" && overflowY === "visible") continue;
    const box = el.getBoundingClientRect();
    visible.top = Math.max(visible.top, box.top);
    visible.bottom = Math.min(visible.bottom, box.bottom);
  }
  return pickSide(trigger.getBoundingClientRect(), visible, panelHeight);
}

/** Tailwind position classes for a panel inside a `relative` wrapper. The only place top-full/bottom-full may appear. */
export const DROP_CLASS: Record<DropSide, string> = { top: "bottom-full mb-1.5", bottom: "top-full mt-1.5" };
