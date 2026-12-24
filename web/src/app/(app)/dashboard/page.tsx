"use client";

import { useState, type CSSProperties, type ReactNode } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  PlayCircle,
  RefreshCw,
  RotateCcw,
  Trophy,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { Alert, Button, ButtonLink, EmptyState, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { Digits } from "@/components/obsidian/digits";
import { CourseCard } from "@/components/learning/course-card";
import { AdminDashboard } from "@/components/staff/admin-dashboard";
import { TeacherDashboard } from "@/components/staff/teacher-dashboard";
import { useApi } from "@/lib/use-api";
import { useAuth } from "@/lib/auth";
import { LEVELS, type Dashboard } from "@/lib/types";
import { cn } from "@/lib/utils";

export default function DashboardPage() {
  const { user } = useAuth();
  if (user?.role === "admin") return <AdminDashboard />;
  if (user?.role === "teacher") return <TeacherDashboard />;
  return <StudentDashboard />;
}

/** Staggered blur-rise entrance (ObsidianUI): `i` is the section's place in the reading order. */
const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

function StudentDashboard() {
  const { data, error, reload } = useApi<Dashboard>("/students/dashboard");
  // Read the clock once per visit so "in 3 days" stays stable across re-renders.
  const [now] = useState(() => Date.now());

  if (error)
    return (
      <div className="space-y-4">
        <Alert>{error.message}</Alert>
        <Button variant="secondary" onClick={reload}>
          <RefreshCw className="size-4" /> Try again
        </Button>
      </div>
    );
  if (!data) return <Spinner label="Loading your dashboard…" />;

  const level = LEVELS.find((l) => l.value === data.education_level);
  const bn = data.preferred_language === "bn";
  const locale = bn ? "bn-BD" : "en-GB";
  const today = new Date(now).toLocaleDateString(locale, { weekday: "long", day: "numeric", month: "long" });
  const score = data.stats.latest_score_percent;
  // Right after onboarding there is nothing to come back to: the lesson offered is the first one of a recommended course.
  const started = data.stats.lessons_completed + data.stats.courses_in_progress + data.stats.assessments_taken > 0;

  return (
    <div className="space-y-6">
      <header style={delay(0)} className="animate-enter flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wider text-muted">{today}</p>
          <h1 className="mt-1.5 text-[1.75rem] leading-tight font-semibold tracking-[-0.022em] sm:text-[2.0625rem]">
            {bn ? <span lang="bn">স্বাগতম, {data.greeting_name}!</span> : <>{started ? "Welcome back" : "Welcome"}, {data.greeting_name}</>}
          </h1>
          <p className="mt-1 text-muted">Here&apos;s where you are on your AI learning journey.</p>
        </div>
        {level && (
          <AnimatedBadge status="info" showIcon={false} className="self-start sm:self-auto">
            {level.label} · {level.tag}
          </AnimatedBadge>
        )}
      </header>

      <section aria-label="Your progress" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat i={1} icon={CheckCircle2} label="Lessons completed" value={data.stats.lessons_completed} />
        <Stat i={2} icon={BookOpen} label="Courses in progress" value={data.stats.courses_in_progress}
          note={data.stats.courses_completed ? `${data.stats.courses_completed} completed` : undefined} />
        <Stat i={3} icon={ClipboardCheck} label="Assessments taken" value={data.stats.assessments_taken}
          note={score !== null ? `Latest score ${score}%` : undefined} />
        <Stat i={4} icon={Trophy} label="Saved opportunities" value={data.stats.saved_opportunities} />
      </section>

      {data.stats.review_due > 0 && (
        <Link
          href="/assessment/review"
          style={delay(4.5)}
          className="animate-enter group flex items-center gap-4 rounded-card border border-brand-200 bg-brand-50 p-4 transition-colors hover:border-brand-500 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500"
        >
          <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-brand-500 text-white">
            <RotateCcw className="size-5" aria-hidden />
          </span>
          <span className="min-w-0 flex-1">
            <span className="block font-semibold text-ink">
              {data.stats.review_due} question{data.stats.review_due > 1 ? "s" : ""} to review today
            </span>
            <span className="block text-sm text-muted">You missed {data.stats.review_due > 1 ? "these" : "this"} in a test. Try again while it&apos;s fresh.</span>
          </span>
          <ArrowRight className="size-4 shrink-0 text-brand-600 transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden />
        </Link>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card style={delay(5)} className="animate-enter shadow-card">
          <CardHeader>
            <CardTitle as="h2">{started ? "Continue learning" : "Start learning"}</CardTitle>
            <CardDescription>{started ? "Pick up right where you left off." : "A first lesson picked for your level."}</CardDescription>
            <CardAction>
              <SectionLink href="/learn">All courses</SectionLink>
            </CardAction>
          </CardHeader>
          <CardContent>
            {data.continue_learning ? (
              <Link
                href={`/lessons/${data.continue_learning.lesson_id}`}
                className="group flex items-center gap-4 rounded-xl border border-line bg-muted-bg/60 p-4 transition-colors hover:border-brand-200 hover:bg-brand-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-500"
              >
                <span className="grid size-12 shrink-0 place-items-center rounded-xl bg-brand-500 text-white shadow-sm">
                  <PlayCircle className="size-6" aria-hidden />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-xs text-muted">{data.continue_learning.course_title}</span>
                  <span className="block truncate font-semibold text-ink">{data.continue_learning.lesson_title}</span>
                  <span className="mt-0.5 inline-flex items-center gap-1 text-xs text-muted">
                    <Clock className="size-3.5" aria-hidden /> {data.continue_learning.duration_min} min
                  </span>
                </span>
                <span className="hidden items-center gap-1 text-sm font-semibold text-brand-600 sm:inline-flex">
                  {started ? "Resume" : "Start"}
                  <ArrowRight className="size-4 transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden />
                </span>
              </Link>
            ) : (
              <div className="flex flex-col items-start gap-3 rounded-xl border border-dashed border-line p-5 sm:flex-row sm:items-center sm:justify-between">
                <p className="text-sm text-muted">Pick a course to start, or take the placement test to find your level.</p>
                <div className="flex shrink-0 gap-2">
                  <ButtonLink href="/learn" size="sm">Browse courses</ButtonLink>
                  <ButtonLink href="/assessment" size="sm" variant="secondary">Placement test</ButtonLink>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card style={delay(5.5)} className="animate-enter shadow-card">
          <CardHeader>
            <CardTitle as="h2" className="flex items-center gap-2">
              <CalendarClock className="size-4 text-brand-500" aria-hidden /> Upcoming deadlines
            </CardTitle>
            <CardDescription>From opportunities you saved.</CardDescription>
          </CardHeader>
          <CardContent className="flex-1">
            {data.upcoming_deadlines.length ? (
              <ul className="-mx-2">
                {data.upcoming_deadlines.map((d) => (
                  <Deadline key={d.opportunity_id} {...d} locale={locale} now={now} />
                ))}
              </ul>
            ) : (
              <p className="flex h-full items-center rounded-xl border border-dashed border-line p-4 text-sm text-muted">
                Deadlines of opportunities you save will show here.{" "}
                <Link href="/opportunities-hub" className="font-medium text-brand-600 hover:underline">
                  Find opportunities
                </Link>
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      <section aria-labelledby="rec-heading" style={delay(6)} className="animate-enter">
        <div className="mb-3 flex items-end justify-between gap-3">
          <div>
            <h2 id="rec-heading" className="text-[15px] font-semibold">
              Recommended for {level ? level.label.toLowerCase() : "you"}
            </h2>
            <p className="text-sm text-muted">Courses picked for your level.</p>
          </div>
          <SectionLink href="/learn">Browse all</SectionLink>
        </div>
        {data.recommended_courses.length ? (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {data.recommended_courses.map((c) => (
              <CourseCard key={c.id} course={c} />
            ))}
          </div>
        ) : (
          <EmptyState icon={<BookOpen className="size-7" />} title="No courses published for your level yet" />
        )}
      </section>
    </div>
  );
}

function Stat({ i, icon: Icon, label, value, note }: { i: number; icon: LucideIcon; label: string; value: number; note?: string }) {
  return (
    <Card size="compact" style={delay(i)} className="animate-enter gap-3 shadow-card">
      <CardContent className="flex items-center gap-2 text-[13px] font-medium text-muted">
        <span className="grid size-7 place-items-center rounded-lg bg-brand-50 text-brand-600">
          <Icon className="size-4" strokeWidth={1.9} aria-hidden />
        </span>
        {label}
      </CardContent>
      <CardContent>
        <Digits value={value} delay={420 + i * 70} className="text-3xl font-semibold tracking-tight text-ink" />
        <p className={cn("mt-1 text-xs", note ? "text-success" : "text-transparent select-none")} aria-hidden={!note}>
          {note ?? "·"}
        </p>
      </CardContent>
    </Card>
  );
}

function Deadline({ title, deadline, official_url, locale, now }: { title: string; deadline: string; official_url: string; locale: string; now: number }) {
  // Count whole calendar days between today and the deadline's day, in the visitor's time zone.
  const date = new Date(deadline);
  const days = Math.round((new Date(date).setHours(0, 0, 0, 0) - new Date(now).setHours(0, 0, 0, 0)) / 86_400_000);
  const soon = days <= 7;
  const left = new Intl.RelativeTimeFormat(locale, { numeric: "auto" }).format(days, "day");
  return (
    <li>
      <a
        href={official_url}
        target="_blank"
        rel="noopener noreferrer"
        className="group flex items-center gap-3 rounded-xl p-2 transition-colors hover:bg-muted-bg focus-visible:outline-2 focus-visible:outline-brand-500"
      >
        <span className={cn("grid w-11 shrink-0 place-items-center rounded-lg border py-1 leading-none",
          soon ? "border-brand-200 bg-brand-50 text-brand-700" : "border-line bg-card text-ink")}>
          <span className="text-[10px] font-medium uppercase">{date.toLocaleDateString(locale, { month: "short" })}</span>
          <span className="mt-0.5 text-base font-semibold tabular-nums">{date.toLocaleDateString(locale, { day: "numeric" })}</span>
        </span>
        <span className="min-w-0 flex-1">
          <span className="line-clamp-2 text-sm font-medium text-ink group-hover:text-brand-600">{title}</span>
          <span className={cn("text-xs", soon ? "text-brand-600" : "text-muted")}>{left}</span>
        </span>
        <ArrowUpRight className="size-4 shrink-0 text-muted transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" aria-hidden />
        <span className="sr-only">(opens official page)</span>
      </a>
    </li>
  );
}

function SectionLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className="group inline-flex items-center gap-1 rounded-md text-sm font-medium text-brand-600 hover:text-brand-700 focus-visible:outline-2 focus-visible:outline-brand-500">
      {children}
      <ArrowRight className="size-3.5 transition-transform duration-200 group-hover:translate-x-0.5" aria-hidden />
    </Link>
  );
}
