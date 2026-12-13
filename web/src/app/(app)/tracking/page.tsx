"use client";

import Link from "next/link";
import clsx from "clsx";
import { Activity, Flame, Trash2 } from "lucide-react";
import { useState } from "react";
import { Button, Card, LoadError, PageHeader, Spinner } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { TrackingBoard, WeekTotals } from "@/lib/types";

const dayFmt = (iso: string) => new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
const timeFmt = (iso: string) => new Date(iso).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "Asia/Dhaka" });
const hours = (m: number) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`);

const COMPARE: { key: keyof WeekTotals; label: string; show: (n: number) => string }[] = [
  { key: "score", label: "Score", show: String },
  { key: "tasks_done", label: "Tasks done", show: String },
  { key: "focus_minutes", label: "Focus time", show: hours },
  { key: "lessons_completed", label: "Lessons", show: String },
];

export default function TrackingPage() {
  const { data, error, reload } = useApi<TrackingBoard>("/planner/tracking");
  const [removing, setRemoving] = useState<string | null>(null);
  if (error) return <LoadError message={error.message} onRetry={reload} />;
  if (!data) return <Spinner label="Loading your tracking board…" />;

  const activeDays = data.days.filter((d) => d.score > 0).length;
  const top = Math.max(1, ...data.days.map((d) => d.score));

  async function remove(id: string) {
    setRemoving(id);
    try {
      await api(`/planner/sessions/${id}`, { method: "DELETE" });
      reload();
    } finally {
      setRemoving(null);
    }
  }

  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Tracking board" subtitle="Your daily activity, consistency and focus sessions over the last 30 days." />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <p className="text-sm text-muted">Current streak</p>
          <p className="mt-1 flex items-center gap-2 text-2xl font-semibold tabular-nums">
            <Flame className="size-5 text-brand-500" aria-hidden /> {data.current_streak} day{data.current_streak === 1 ? "" : "s"}
          </p>
        </Card>
        <Card>
          <p className="text-sm text-muted">Best streak this year</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{data.best_streak} day{data.best_streak === 1 ? "" : "s"}</p>
        </Card>
        <Card>
          <p className="text-sm text-muted">Active days (last 30)</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{activeDays} / 30</p>
        </Card>
      </div>

      <Card as="section">
        <h2 className="font-semibold">Consistency</h2>
        <p className="mt-1 text-sm text-muted">Each square is one day. Darker means more done.</p>
        <ol className="mt-3 grid grid-cols-10 gap-1.5 sm:grid-cols-15">
          {data.days.map((d) => {
            const level = d.score === 0 ? 0 : Math.ceil((d.score / top) * 3);
            return (
              <li key={d.day} title={`${dayFmt(d.day)}: ${d.score} points`}
                className={clsx("aspect-square rounded-md", ["bg-surface", "bg-brand-100", "bg-brand-300", "bg-brand-500"][level])}>
                <span className="sr-only">{dayFmt(d.day)}: {d.score} points</span>
              </li>
            );
          })}
        </ol>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card as="section">
          <h2 className="font-semibold">This week compared with last week</h2>
          <table className="mt-3 w-full text-sm">
            <caption className="sr-only">Totals for this week and last week</caption>
            <thead className="text-left text-xs text-muted">
              <tr>
                <th scope="col" className="py-1.5 font-medium">Measure</th>
                <th scope="col" className="py-1.5 text-right font-medium">Last week</th>
                <th scope="col" className="py-1.5 text-right font-medium">This week</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {COMPARE.map(({ key, label, show }) => {
                const now = data.this_week[key], before = data.last_week[key];
                return (
                  <tr key={key}>
                    <th scope="row" className="py-2 text-left font-normal">{label}</th>
                    <td className="py-2 text-right tabular-nums text-muted">{show(before)}</td>
                    <td className={clsx("py-2 text-right font-medium tabular-nums", now > before && "text-success")}>
                      {show(now)}{now > before && <span className="sr-only"> (up)</span>}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>

        <Card as="section">
          <h2 className="font-semibold">Recent focus sessions</h2>
          {data.sessions.length ? (
            <ul className="mt-3 divide-y divide-line text-sm">
              {data.sessions.map((s) => (
                <li key={s.id} className="flex items-center justify-between gap-3 py-2">
                  <span>
                    <span className="font-medium">{s.minutes} min</span> <span className="text-muted">· {timeFmt(s.started_at)}</span>
                    {s.task_title && <span className="block text-xs text-muted">{s.task_title}</span>}
                  </span>
                  <Button size="sm" variant="ghost" loading={removing === s.id} onClick={() => remove(s.id)} aria-label={`Remove the ${s.minutes} minute session`}>
                    <Trash2 className="size-4" aria-hidden />
                  </Button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted">
              No sessions yet. Finish a focus round with the timer in the <Link href="/planner" className="text-brand-600 hover:underline">Study Planner</Link>.
            </p>
          )}
        </Card>
      </div>

      <Card as="section">
        <h2 className="flex items-center gap-2 font-semibold"><Activity className="size-4 text-brand-600" aria-hidden /> Daily log</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-sm">
            <caption className="sr-only">Activity per day, newest first</caption>
            <thead className="text-left text-xs text-muted">
              <tr>
                <th scope="col" className="py-1.5 font-medium">Day</th>
                <th scope="col" className="py-1.5 text-right font-medium">Tasks</th>
                <th scope="col" className="py-1.5 text-right font-medium">Focus</th>
                <th scope="col" className="py-1.5 text-right font-medium">Lessons</th>
                <th scope="col" className="py-1.5 text-right font-medium">Tests</th>
                <th scope="col" className="py-1.5 text-right font-medium">Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {[...data.days].reverse().filter((d) => d.score > 0).map((d) => (
                <tr key={d.day}>
                  <th scope="row" className="py-2 text-left font-normal whitespace-nowrap">{dayFmt(d.day)}</th>
                  <td className="py-2 text-right tabular-nums">{d.tasks_done}</td>
                  <td className="py-2 text-right tabular-nums">{d.focus_minutes} min</td>
                  <td className="py-2 text-right tabular-nums">{d.lessons_completed}</td>
                  <td className="py-2 text-right tabular-nums">{d.assessments_taken}</td>
                  <td className="py-2 text-right font-medium tabular-nums">{d.score}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {activeDays === 0 && <p className="mt-2 text-sm text-muted">Nothing logged in the last 30 days yet.</p>}
        </div>
      </Card>
    </div>
  );
}
