import { addDays, calendarDays, markDays, mondayOf, shiftMonth } from "../calendar";
import { clock, MODES, newTimer, tick, toggleTimer } from "../timer";
import type { StudyTask } from "@/lib/types";
import { taskSchema } from "@/lib/validation";

describe("calendar", () => {
  it("shows Monday-first weeks", () => {
    expect(mondayOf("2026-12-27")).toBe("2026-12-21");
    expect(calendarDays("week", "2026-12-24")).toEqual(["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-26", "2026-12-27"]);
  });

  it("covers a month in whole weeks, inside the backend's 62-day range", () => {
    for (const day of ["2026-02-10", "2026-03-31", "2026-08-01", "2027-02-01"]) {
      const days = calendarDays("month", day);
      expect(days.length % 7).toBe(0);
      expect(days.length).toBeLessThanOrEqual(42);
      expect(days).toContain(`${day.slice(0, 7)}-01`);
      expect(days).toContain(addDays(shiftMonth(day, 1), -1));
    }
  });

  it("steps months without skipping short ones", () => {
    expect(shiftMonth("2026-01-31", 1)).toBe("2026-02-01");
    expect(shiftMonth("2026-01-31", -1)).toBe("2025-12-01");
  });

  it("counts open tasks per day", () => {
    const task = (due_on: string, status: string) => ({ due_on, status }) as StudyTask;
    expect(markDays([task("2026-12-24", "done"), task("2026-12-24", "todo")])).toEqual({ "2026-12-24": { total: 2, open: 1 } });
  });
});

describe("focus timer", () => {
  it("counts by the clock, pauses, and finishes once", () => {
    const running = toggleTimer(newTimer(), 0);
    const later = tick(running, 60_000).timer;
    expect(clock(later.left)).toBe("24:00");
    const paused = toggleTimer(later, 60_000);
    expect(tick(paused, 9e9)).toEqual({ timer: paused, finished: null });
    // Resumed, then the app was in the background far past the end.
    const done = tick(toggleTimer(paused, 100_000), 9e9);
    expect(done).toEqual({ finished: "focus", timer: { mode: "break", left: MODES.break.secs, endsAt: null, sessions: 1 } });
    expect(tick(done.timer, 9e9).finished).toBeNull();
  });
});

describe("taskSchema", () => {
  const ok = { title: " Revise ", due_on: "2026-12-24", planned_minutes: "30", start_time: null };
  const valid = (patch: object) => taskSchema("2026-12-24").safeParse({ ...ok, ...patch }).success;
  it("mirrors the backend limits", () => {
    expect(taskSchema("2026-12-24").parse(ok)).toEqual({ title: "Revise", due_on: "2026-12-24", planned_minutes: 30, start_time: null });
    expect([valid({ title: "a" }), valid({ planned_minutes: "4" }), valid({ planned_minutes: "481" }), valid({ planned_minutes: "" })]).toEqual([false, false, false, false]);
    expect([valid({ due_on: "2026-10-25" }), valid({ due_on: "2026-10-24" })]).toEqual([true, false]);
    expect([valid({ due_on: "2027-12-25" }), valid({ due_on: "2027-12-26" })]).toEqual([true, false]);
  });
});
