"use client";

import Link from "next/link";
import { useState } from "react";
import { BadgeCheck, Clock, ListOrdered, Lock, PlayCircle, RotateCcw, ShieldCheck } from "lucide-react";
import { Alert, Badge, Button, ButtonLink, Card } from "@/components/ui";
import { taka } from "@/components/billing/plan-cards";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { useBusy } from "@/lib/use-busy";
import { COMPETENCY_LABELS, type Competency, type ExamInfo, type ProductAccess, type Verification } from "@/lib/types";

/** Start a one-off purchase and send the browser to the checkout (the test gateway page). */
export function usePurchase() {
  const [busy, setBusy] = useBusy(false);
  const [error, setError] = useState<string | null>(null);
  async function buy(productSlug: string, target?: string) {
    setBusy(true);
    setError(null);
    try {
      const r = await api<{ checkout_url: string }>("/purchases", { method: "POST", body: { product_slug: productSlug, target: target ?? null } });
      window.location.assign(r.checkout_url);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start checkout.");
      setBusy(false);
    }
  }
  return { buy, busy, error };
}

export function CompetencyBadges({ levels }: { levels: Competency[] }) {
  if (!levels.length) return null;
  return (
    <span className="inline-flex flex-wrap items-center gap-1" aria-label={`UNESCO levels: ${levels.map((l) => COMPETENCY_LABELS[l]).join(", ")}`}>
      {levels.map((l) => (
        <Badge key={l} tone="brand">
          {COMPETENCY_LABELS[l]}
        </Badge>
      ))}
    </span>
  );
}

/** One line about how the student has (or can get) a product. */
export function AccessNote({ access }: { access: ProductAccess }) {
  if (access.via_plan) return <Badge tone="success">Included in your plan</Badge>;
  if (access.owned) return <Badge tone="success">Unlocked</Badge>;
  if (!access.product) return null;
  return <span className="text-sm text-muted">{taka(access.product.price)} once{access.product.included_in_plans.includes("pro") ? " · or included in Student Pro" : ""}</span>;
}

/** An exam's facts and its start button. `blocked_reason` explains, in plain words, why it can't start yet. */
export function ExamPanel({ exam }: { exam: ExamInfo }) {
  const left = exam.max_attempts ? Math.max(0, exam.max_attempts - exam.attempts_used) : null;
  return (
    <div className="space-y-3">
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
        <span className="inline-flex items-center gap-1">
          <ListOrdered className="size-4" aria-hidden /> {exam.question_count} questions
        </span>
        {exam.time_limit_min && (
          <span className="inline-flex items-center gap-1">
            <Clock className="size-4" aria-hidden /> {exam.time_limit_min} min
          </span>
        )}
        {exam.pass_percent !== null && <span>Pass mark {exam.pass_percent}%</span>}
        {left !== null && !exam.passed && <span>{left} of {exam.max_attempts} attempts left</span>}
        {exam.best_percent !== null && <span>Best score {exam.best_percent}%</span>}
      </p>
      {exam.passed ? (
        <p className="inline-flex items-center gap-1.5 text-sm font-medium text-success">
          <BadgeCheck className="size-4" aria-hidden /> Passed
        </p>
      ) : exam.can_start ? (
        <ButtonLink href={`/assessment/${exam.id}`}>
          {exam.attempts_used ? <RotateCcw className="size-4" aria-hidden /> : <PlayCircle className="size-4" aria-hidden />}
          {exam.attempts_used ? "Try again" : "Start the exam"}
        </ButtonLink>
      ) : (
        exam.blocked_reason && (
          <p className="inline-flex items-start gap-1.5 text-sm text-muted">
            <Lock className="mt-0.5 size-4 shrink-0" aria-hidden /> {exam.blocked_reason}
          </p>
        )
      )}
    </div>
  );
}

/** Course page card: the paid Verified upgrade for a free completion certificate. Hidden until the course has an exam. */
export function VerificationCard({ courseId }: { courseId: string }) {
  const { data: v } = useApi<Verification>(`/courses/${encodeURIComponent(courseId)}/verification`);
  const purchase = usePurchase();
  if (!v || !v.available) return null;
  return (
    <Card as="section" aria-labelledby="verify-heading" className="space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h2 id="verify-heading" className="flex items-center gap-2 font-semibold">
          <ShieldCheck className="size-5 text-brand-500" aria-hidden /> Verified certificate
        </h2>
        {v.verified ? <Badge tone="success">Verified · {v.score_percent}%</Badge> : <AccessNote access={v.access} />}
      </div>
      {v.verified ? (
        <p className="text-sm text-muted">
          Your certificate shows the Verified badge.{" "}
          <Link href={`/certificates/${v.certificate_code}`} className="font-medium text-brand-600 hover:text-brand-700">
            See the public check page
          </Link>
        </p>
      ) : (
        <>
          <p className="text-sm text-muted">
            The course and its certificate are free. A verified certificate adds a timed final exam, scored only from fixed answer keys, and shows your
            score to anyone who checks the certificate code.
          </p>
          {v.access.has_access ? (
            v.exam && <ExamPanel exam={v.exam} />
          ) : (
            <Button onClick={() => purchase.buy("verified-certificate", v.course_id)} loading={purchase.busy}>
              Get verified for {v.access.product ? taka(v.access.product.price) : ""}
            </Button>
          )}
          {!v.course_completed && v.access.has_access && <p className="text-xs text-muted">Finish every lesson first. The exam opens after that.</p>}
          {purchase.error && <Alert>{purchase.error}</Alert>}
        </>
      )}
    </Card>
  );
}
