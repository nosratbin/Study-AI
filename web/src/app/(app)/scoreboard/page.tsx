"use client";

import clsx from "clsx";
import { Award, Crown } from "lucide-react";
import { Badge, Card, LoadError, PageHeader, Progress, Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import type { Scoreboard } from "@/lib/types";

const LIFETIME: [string, string][] = [["tasks", "Tasks done"], ["focus_hours", "Focus hours"], ["lessons", "Lessons"], ["certificates", "Certificates"], ["best_streak", "Best streak (days)"]];

export default function ScoreboardPage() {
  const { data, error, reload } = useApi<Scoreboard>("/planner/scoreboard");
  if (error) return <LoadError message={error.message} onRetry={reload} />;
  if (!data) return <Spinner label="Loading the scoreboard…" />;
  const since = new Date(`${data.week_start}T00:00:00Z`).toLocaleDateString("en-GB", { day: "numeric", month: "long", timeZone: "UTC" });
  const earned = data.achievements.filter((a) => a.earned).length;

  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Scoreboard" subtitle={`This week's productivity ranking, since Monday ${since}.`} />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <p className="text-sm text-muted">Your score this week</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{data.my_score}</p>
        </Card>
        <Card>
          <p className="text-sm text-muted">Your rank</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{data.my_rank ? `#${data.my_rank}` : "Not ranked yet"}</p>
        </Card>
        <Card>
          <p className="text-sm text-muted">Achievements</p>
          <p className="mt-1 text-2xl font-semibold tabular-nums">{earned} / {data.achievements.length}</p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <Card as="section">
          <h2 className="flex items-center gap-2 font-semibold"><Crown className="size-4 text-brand-600" aria-hidden /> Leaderboard</h2>
          {data.leaderboard.length ? (
            <table className="mt-3 w-full text-sm">
              <caption className="sr-only">Students ranked by this week&apos;s score</caption>
              <thead className="text-left text-xs text-muted">
                <tr>
                  <th scope="col" className="w-12 py-1.5 font-medium">Rank</th>
                  <th scope="col" className="py-1.5 font-medium">Student</th>
                  <th scope="col" className="py-1.5 text-right font-medium">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {data.leaderboard.map((r) => (
                  <tr key={r.rank} className={clsx(r.me && "bg-brand-50 font-medium")} aria-current={r.me ? "true" : undefined}>
                    <td className="py-2 pl-1 tabular-nums">{r.rank}</td>
                    <th scope="row" className="py-2 text-left font-[inherit]">{r.name}{r.me && <Badge tone="brand" className="ml-2">You</Badge>}</th>
                    <td className="py-2 pr-1 text-right tabular-nums">{r.score}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p className="mt-2 text-sm text-muted">Nobody has scored this week yet. Finish a task to be first.</p>
          )}
          {data.my_rank && data.my_rank > data.leaderboard.length && (
            <p className="mt-3 text-sm text-muted">You are #{data.my_rank} with {data.my_score} points.</p>
          )}
        </Card>

        <aside className="space-y-6">
          <Card as="section">
            <h2 className="font-semibold">How points work</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
              {data.rules.map((r) => <li key={r}>{r}</li>)}
            </ul>
            <p className="mt-2 text-xs text-muted">Everyone is shown by first name and last initial.</p>
          </Card>
          <Card as="section">
            <h2 className="font-semibold">All time</h2>
            <dl className="mt-2 divide-y divide-line text-sm">
              {LIFETIME.map(([k, label]) => (
                <div key={k} className="flex justify-between py-1.5">
                  <dt className="text-muted">{label}</dt>
                  <dd className="font-medium tabular-nums">{data.lifetime[k] ?? 0}</dd>
                </div>
              ))}
            </dl>
          </Card>
        </aside>
      </div>

      <Card as="section">
        <h2 className="flex items-center gap-2 font-semibold"><Award className="size-4 text-brand-600" aria-hidden /> Achievements</h2>
        <ul className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {data.achievements.map((a) => (
            <li key={a.key} className={clsx("space-y-2 rounded-xl border p-3", a.earned ? "border-brand-200 bg-brand-50" : "border-line")}>
              <p className="flex items-center justify-between gap-2 font-medium">
                {a.title} {a.earned && <Badge tone="success">Earned</Badge>}
              </p>
              <p className="text-sm text-muted">{a.description}</p>
              {!a.earned && <Progress value={(a.progress / a.goal) * 100} label={`${a.title}: ${a.progress} of ${a.goal}`} />}
              {!a.earned && <p className="text-xs text-muted tabular-nums">{a.progress} / {a.goal}</p>}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
