/** Box breathing: four seconds in, hold, out, hold. */
const PHASE_SECS = 4;
const PHASES = [
  { label: "Breathe in", scale: 1 },
  { label: "Hold", scale: 1 },
  { label: "Breathe out", scale: 0.6 },
  { label: "Hold", scale: 0.6 },
];

/** Where the exercise is after `secs` seconds. */
export function breathAt(secs: number) {
  const phase = PHASES[Math.floor(secs / PHASE_SECS) % PHASES.length];
  return { ...phase, left: PHASE_SECS - (secs % PHASE_SECS), round: Math.floor(secs / (PHASE_SECS * PHASES.length)) + 1 };
}
