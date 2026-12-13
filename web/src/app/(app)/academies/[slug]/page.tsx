"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import type { ReactNode } from "react";
import { ArrowLeft, Award, BookOpen, CheckCircle2, Circle, FlaskConical, GraduationCap } from "lucide-react";
import { Alert, Badge, Button, ButtonLink, Card, LoadError, Progress, Spinner } from "@/components/ui";
import { CourseCard } from "@/components/learning/course-card";
import { AccessNote, CompetencyBadges, ExamPanel, usePurchase } from "@/components/academies/commerce";
import { taka } from "@/components/billing/plan-cards";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import type { AcademyDetail } from "@/lib/types";

export default function AcademyPage() {
  const { slug } = useParams<{ slug: string }>();
  const { user } = useAuth();
  const { data: a, error, reload } = useApi<AcademyDetail>(`/academies/${encodeURIComponent(slug)}`);
  const purchase = usePurchase();

  if (error) return <LoadError message={error.status === 404 ? "This academy does not exist." : error.message} onRetry={reload} />;
  if (!a) return <Spinner label="Loading academy…" />;

  const unlocked = a.access.has_access;
  const product = a.access.product;
  const capstoneDone = !a.capstone || a.capstone.passed;
  const examDone = !!a.exam?.passed;

  return (
    <div className="space-y-6 animate-fade-up">
      <Link href="/academies" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft className="size-4" aria-hidden /> All academies
      </Link>

      <Card className="p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-2">
          <Badge>Academy</Badge>
          <CompetencyBadges levels={a.competencies} />
          {a.coming_soon && <Badge>Coming soon</Badge>}
        </div>
        <h1 className="mt-3 text-2xl font-bold tracking-tight sm:text-3xl">{a.name}</h1>
        <p className="mt-2 max-w-2xl text-muted">{a.description}</p>
        {!a.coming_soon && (
          <div className="mt-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="w-full max-w-sm space-y-1.5">
              <div className="flex justify-between text-sm text-muted">
                <span>
                  Courses completed · {a.available_count} of {a.course_count} open
                </span>
                <span className="font-semibold text-ink">{a.percent}%</span>
              </div>
              <Progress value={a.percent} label="Academy progress" />
            </div>
            {unlocked ? (
              <AccessNote access={a.access} />
            ) : (
              user?.role === "student" &&
              product && (
                <div className="flex flex-col items-start gap-1 sm:items-end">
                  <Button onClick={() => purchase.buy(product.slug)} loading={purchase.busy}>
                    Unlock for {taka(product.price)}
                  </Button>
                  {product.included_in_plans.includes("pro") && (
                    <Link href="/billing" className="text-sm font-medium text-brand-600 hover:text-brand-700">
                      Or get every academy with Student Pro
                    </Link>
                  )}
                </div>
              )
            )}
          </div>
        )}
        {purchase.error && (
          <div className="mt-4">
            <Alert>{purchase.error}</Alert>
          </div>
        )}
      </Card>

      {a.certificate_code && (
        <Alert tone="success">
          You earned the {a.name} Academy certificate.{" "}
          <Link href={`/certificates/${a.certificate_code}`} className="font-medium underline">
            See the public check page
          </Link>
        </Alert>
      )}

      {a.coming_soon ? (
        <Card className="text-sm text-muted">The courses for this academy are being written. It opens, and can be unlocked, once the first one is ready.</Card>
      ) : (
        <>
          <section aria-labelledby="steps-heading" className="space-y-3">
            <h2 id="steps-heading" className="font-semibold">
              How to earn the certificate
            </h2>
            <ol className="grid gap-3 md:grid-cols-3">
              <Step n={1} done={a.courses_done} icon={<BookOpen className="size-5" aria-hidden />} title="Finish the open courses">
                Lessons are free for everyone. Courses marked &quot;Coming soon&quot; aren&apos;t required yet.
              </Step>
              <Step n={2} done={capstoneDone} icon={<FlaskConical className="size-5" aria-hidden />} title="Build the capstone">
                {a.capstone ? (
                  <>
                    <Link href={`/projects/challenges/${a.capstone.slug}`} className="font-medium text-brand-600 hover:text-brand-700">
                      {a.capstone.title}
                    </Link>
                    : a teacher scores it, and {a.capstone.pass_score}/100 passes.
                    {a.capstone.score !== null && ` Your score: ${a.capstone.score}.`}
                  </>
                ) : (
                  "No capstone for this academy."
                )}
              </Step>
              <Step n={3} done={examDone} icon={<GraduationCap className="size-5" aria-hidden />} title="Pass the final exam">
                Scored only from fixed answer keys, never by AI.
              </Step>
            </ol>
          </section>

          <Card as="section" aria-labelledby="exam-heading" className="space-y-3">
            <h2 id="exam-heading" className="flex items-center gap-2 font-semibold">
              <Award className="size-5 text-brand-500" aria-hidden /> Final exam
            </h2>
            {a.exam ? (
              unlocked ? (
                <ExamPanel exam={a.exam} />
              ) : (
                <p className="text-sm text-muted">Unlock the academy to take its exam.</p>
              )
            ) : (
              <p className="text-sm text-muted">The exam is being reviewed by a teacher and opens soon.</p>
            )}
          </Card>

          <section aria-labelledby="courses-heading" className="space-y-3">
            <h2 id="courses-heading" className="font-semibold">
              Courses in order
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {a.courses.map((c) => (
                <CourseCard key={c.id} course={c} showLevel />
              ))}
            </div>
          </section>

          {!unlocked && user?.role === "student" && (
            <ButtonLink href="/learn" variant="secondary">
              Browse every free course
            </ButtonLink>
          )}
        </>
      )}
    </div>
  );
}

function Step({ n, done, icon, title, children }: { n: number; done: boolean; icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <li>
      <Card className="h-full space-y-2 p-5">
        <div className="flex items-center justify-between">
          <span className="text-brand-500">{icon}</span>
          {done ? (
            <CheckCircle2 className="size-5 text-success" aria-label="Done" />
          ) : (
            <Circle className="size-5 text-muted" aria-label="Not done yet" />
          )}
        </div>
        <h3 className="font-semibold">
          {n}. {title}
        </h3>
        <p className="text-sm text-muted">{children}</p>
      </Card>
    </li>
  );
}
