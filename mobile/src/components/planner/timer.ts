/** Focus timer state, kept apart from React so finishing a round is testable. */
export const MODES = { focus: { label: "Focus", secs: 25 * 60 }, break: { label: "Break", secs: 5 * 60 } } as const;
export type TimerMode = keyof typeof MODES;

export interface Timer {
  mode: TimerMode;
  /** Seconds left. */
  left: number;
  /** Wall-clock end while running, so time in the background still counts. */
  endsAt: number | null;
  sessions: number;
}

export const newTimer = (mode: TimerMode = "focus", sessions = 0): Timer => ({ mode, left: MODES[mode].secs, endsAt: null, sessions });

export const toggleTimer = (t: Timer, now: number): Timer => ({ ...t, endsAt: t.endsAt === null ? now + t.left * 1000 : null });

/** Advance a running timer. A finished round switches focus <-> break and pauses, so the student starts the next one. */
export function tick(t: Timer, now: number): { timer: Timer; finished: TimerMode | null } {
  if (t.endsAt === null) return { timer: t, finished: null };
  const left = Math.max(0, Math.ceil((t.endsAt - now) / 1000));
  if (left > 0) return { timer: left === t.left ? t : { ...t, left }, finished: null };
  return { timer: t.mode === "focus" ? newTimer("break", t.sessions + 1) : newTimer("focus", t.sessions), finished: t.mode };
}

export const clock = (secs: number) => `${String(Math.floor(secs / 60)).padStart(2, "0")}:${String(secs % 60).padStart(2, "0")}`;
