/** Pure date helpers for the planner. Days are YYYY-MM-DD on the Bangladesh calendar; weeks start on Monday. */
import type { StudyTask } from "@/lib/types";

const DAY_MS = 86_400_000;
/** How far from today the backend accepts a task's day. */
export const TASK_DAYS_BACK = 60;
export const TASK_DAYS_AHEAD = 366;

const utc = (iso: string) => new Date(`${iso}T00:00:00Z`);

export function addDays(iso: string, n: number): string {
  return new Date(utc(iso).getTime() + n * DAY_MS).toISOString().slice(0, 10);
}

export function mondayOf(iso: string): string {
  return addDays(iso, -((utc(iso).getUTCDay() + 6) % 7));
}

/** First day of the month `n` months away. */
export function shiftMonth(iso: string, n: number): string {
  const d = utc(`${iso.slice(0, 7)}-01`);
  d.setUTCMonth(d.getUTCMonth() + n);
  return d.toISOString().slice(0, 10);
}

export type CalendarView = "week" | "month";

/** The Monday-first days on screen: the week of `day`, or every week that touches its month. */
export function calendarDays(view: CalendarView, day: string): string[] {
  const start = mondayOf(view === "week" ? day : `${day.slice(0, 7)}-01`);
  const last = view === "week" ? addDays(start, 6) : addDays(shiftMonth(day, 1), -1);
  const days: string[] = [];
  for (let d = start; d <= last || days.length % 7; d = addDays(d, 1)) days.push(d);
  return days;
}

const format = (options: Intl.DateTimeFormatOptions) => (iso: string) => new Intl.DateTimeFormat("en-GB", { ...options, timeZone: "UTC" }).format(utc(iso));
/** "Thu 24 Dec" */
export const dayTitle = format({ weekday: "short", day: "numeric", month: "short" });
export const shortDate = format({ day: "numeric", month: "short" });
export const monthTitle = format({ month: "long", year: "numeric" });

export type DayMark = { total: number; open: number };

export function markDays(tasks: StudyTask[]): Record<string, DayMark> {
  const out: Record<string, DayMark> = {};
  for (const t of tasks) {
    const m = (out[t.due_on] ??= { total: 0, open: 0 });
    m.total += 1;
    if (t.status !== "done") m.open += 1;
  }
  return out;
}
