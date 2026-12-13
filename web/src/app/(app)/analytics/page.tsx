"use client";

import Link from "next/link";
import { BarChart3, Target } from "lucide-react";
import { Badge, ButtonLink, Card, EmptyState, LoadError, PageHeader, Progress, Spinner } from "@/components/ui";
import { useApi } from "@/lib/use-api";
import type { LearningAnalytics } from "@/lib/types";

const topicLabel = (t: string) => t.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
const weekLabel = (iso: string) => new Date(`${iso}T00:00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });

export default function AnalyticsPage() {
  const { data, error, reload } = useApi<LearningAnalytics>("/students/analytics");
  if (error?.code === "plan_required") return <Locked />;
  if (error) return <LoadError message={error.message} onRetry={reload} />;
  if (!data) return <Spinner label="Loading your analytics…" />;

  const active = data.weeks.some((w) => w.lessons_completed || w.assessments_taken || w.ai_messages);
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Learning analytics" subtitle="How your learning is going over the last 8 weeks, and what to work on next." />

      {data.focus.length > 0 && (
        <Card>
          <h2 className="flex items-center gap-2 font-semibold">
            <Target className="size-4 text-brand-600" aria-hidden /> Focus next
          </h2>
          <p className="mt-1 text-sm text-muted">Your answers in these topics were mostly wrong. Revisit the lessons, then try an assessment again.</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {data.focus.map((t) => (
              <Badge key={t} tone="brand">{topicLabel(t)}</Badge>
            ))}
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card as="section">
          <h2 className="font-semibold">Weekly activity</h2>
          {active ? (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full text-sm">
                <caption className="sr-only">Lessons completed, assessments taken and AI Tutor messages per week</caption>
                <thead className="text-left text-xs text-muted">
                  <tr>
                    <th scope="col" className="py-1.5 font-medium">Week of</th>
                    <th scope="col" className="py-1.5 text-right font-medium">Lessons</th>
                    <th scope="col" className="py-1.5 text-right font-medium">Assessments</th>
                    <th scope="col" className="py-1.5 text-right font-medium">AI Tutor</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {[...data.weeks].reverse().map((w) => (
                    <tr key={w.week_start}>
                      <th scope="row" className="py-2 text-left font-normal">{weekLabel(w.week_start)}</th>
                      <td className="py-2 text-right tabular-nums">{w.lessons_completed}</td>
                      <td className="py-2 text-right tabular-nums">{w.assessments_taken}</td>
                      <td className="py-2 text-right tabular-nums">{w.ai_messages}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="mt-2 text-sm text-muted">No activity in the last 8 weeks yet. Finish a lesson to get started.</p>
          )}
        </Card>

        <Card as="section">
          <h2 className="font-semibold">Accuracy by topic</h2>
          {data.topics.length ? (
            <ul className="mt-3 space-y-3">
              {data.topics.map((t) => (
                <li key={t.topic} className="space-y-1">
                  <div className="flex justify-between text-sm">
                    <span>{topicLabel(t.topic)}</span>
                    <span className="text-muted tabular-nums">
                      {t.correct}/{t.total} · <span className="font-medium text-ink">{t.percent}%</span>
                    </span>
                  </div>
                  <Progress value={t.percent} label={`${topicLabel(t.topic)} accuracy`} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted">
              Take an <Link href="/assessment" className="text-brand-600 underline">assessment</Link> to see your strong and weak topics.
            </p>
          )}
        </Card>

        <Card as="section">
          <h2 className="font-semibold">Recent scores</h2>
          {data.scores.length ? (
            <ol className="mt-3 divide-y divide-line text-sm">
              {[...data.scores].reverse().map((s) => (
                <li key={`${s.title}-${s.completed_at}`} className="flex items-center justify-between gap-3 py-2">
                  <span className="min-w-0 truncate">{s.title}</span>
                  <span className="shrink-0 text-muted">
                    {new Date(s.completed_at).toLocaleDateString("en-GB", { day: "numeric", month: "short" })} ·{" "}
                    <span className="font-medium text-ink tabular-nums">{s.percent}%</span>
                  </span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-2 text-sm text-muted">No assessment results yet.</p>
          )}
        </Card>

        <Card as="section">
          <h2 className="font-semibold">Course progress</h2>
          {data.courses.length ? (
            <ul className="mt-3 space-y-3">
              {data.courses.map((c) => (
                <li key={c.slug} className="space-y-1">
                  <div className="flex justify-between gap-3 text-sm">
                    <Link href={`/learn/${c.slug}`} className="min-w-0 truncate hover:text-brand-600">{c.title}</Link>
                    <span className="shrink-0 text-muted tabular-nums">
                      {c.lessons_done}/{c.lessons_total} lessons
                    </span>
                  </div>
                  <Progress value={c.percent} label={`${c.title} progress`} />
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted">
              Start a course in the <Link href="/learn" className="text-brand-600 underline">Learning Center</Link>.
            </p>
          )}
        </Card>
      </div>
    </div>
  );
}

function Locked() {
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="Learning analytics" />
      <EmptyState icon={<BarChart3 className="size-7" />} title="Part of Student Plus">
        <p>See your weekly activity, your accuracy in every topic, your score trend and what to focus on next.</p>
        <ButtonLink href="/billing" className="mt-4">See plans</ButtonLink>
      </EmptyState>
    </div>
  );
}
