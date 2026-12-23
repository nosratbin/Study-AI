/** Pure helpers for the tracking board. */
import { addDays, mondayOf } from "@/components/planner/calendar";
import type { TrackingDay } from "@/lib/types";

/** Monday-first weeks covering `days` (oldest first); null where the board has no day. */
export function heatWeeks(days: TrackingDay[]): (TrackingDay | null)[][] {
  if (!days.length) return [];
  const byDay = new Map(days.map((d) => [d.day, d]));
  const last = days[days.length - 1].day;
  const weeks: (TrackingDay | null)[][] = [];
  for (let monday = mondayOf(days[0].day); monday <= last; monday = addDays(monday, 7)) {
    weeks.push(Array.from({ length: 7 }, (_, i) => byDay.get(addDays(monday, i)) ?? null));
  }
  return weeks;
}

/** 0 (nothing) to 4 (the best day on the board). */
export const heatLevel = (score: number, top: number) => (score > 0 && top > 0 ? Math.max(1, Math.ceil((4 * score) / top)) : 0);

/** "2 tasks · 25 min focus · 1 lesson", skipping zeros. */
export function daySummary(d: TrackingDay): string {
  const count = (n: number, word: string) => (n ? `${n} ${word}${n === 1 ? "" : "s"}` : null);
  return [
    count(d.tasks_done, "task"),
    d.focus_minutes ? `${d.focus_minutes} min focus` : null,
    count(d.lessons_completed, "lesson"),
    count(d.assessments_taken, "assessment"),
  ]
    .filter(Boolean)
    .join(" · ");
}
