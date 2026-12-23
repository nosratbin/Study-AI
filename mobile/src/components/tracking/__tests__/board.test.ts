import type { TrackingDay } from "@/lib/types";
import { daySummary, heatLevel, heatWeeks } from "../board";

const day = (iso: string, score = 0): TrackingDay => ({ day: iso, score, tasks_done: 0, focus_minutes: 0, lessons_completed: 0, assessments_taken: 0 });

it("lays days out in Monday-first weeks with gaps outside the range", () => {
  const weeks = heatWeeks([day("2026-12-26"), day("2026-12-27"), day("2026-12-28")]);
  expect(weeks.map((w) => w.map((d) => d?.day ?? null))).toEqual([
    [null, null, null, null, null, "2026-12-26", "2026-12-27"],
    ["2026-12-28", null, null, null, null, null, null],
  ]);
  expect(heatWeeks([])).toEqual([]);
});

it("scales heat to the best day and never hides a small score", () => {
  expect([heatLevel(0, 40), heatLevel(1, 400), heatLevel(20, 40), heatLevel(40, 40), heatLevel(0, 0)]).toEqual([0, 1, 2, 4, 0]);
});

it("summarises only what happened", () => {
  expect(daySummary({ ...day("2026-12-24", 9), tasks_done: 2, focus_minutes: 25, lessons_completed: 1 })).toBe("2 tasks · 25 min focus · 1 lesson");
});
