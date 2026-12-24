"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Mic } from "lucide-react";
import { Alert, Button, ButtonLink, Card, PageHeader } from "@/components/ui";
import { ProLocked } from "@/components/billing/pro-locked";
import { api, ApiError } from "@/lib/api";
import type { CoachPlan } from "@/lib/types";

export default function CoachPage() {
  const [plan, setPlan] = useState<CoachPlan | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => () => setError(null), []); // leaving clears the plan lock, so an upgrade shows on return

  async function makePlan() {
    setBusy(true);
    setError(null);
    try {
      setPlan(await api<CoachPlan>("/coach/plan", { method: "POST" }));
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(0, "network", "Could not reach the AI coach. Please try again."));
    } finally {
      setBusy(false);
    }
  }

  if (error?.code === "plan_required") return <ProLocked title="AI learning coach" />;
  return (
    <div className="space-y-6 animate-fade-up">
      <PageHeader title="AI learning coach" subtitle="A plan for your week, built from your own lessons, scores and goals.">
        <ButtonLink href="/interview" variant="secondary">
          <Mic className="size-4" aria-hidden /> Mock interview
        </ButtonLink>
      </PageHeader>

      {error && <Alert>{error.message}</Alert>}
      {!plan ? (
        <Card className="flex flex-col items-start gap-3">
          <p className="text-sm text-muted">The coach looks at the last few weeks of your learning, the topics you find hardest and the courses you have started, then suggests 3 to 5 goals.</p>
          <Button onClick={makePlan} loading={busy}>Plan my week</Button>
        </Card>
      ) : (
        <div className="space-y-4" aria-live="polite">
          <Card>
            <p>{plan.summary}</p>
          </Card>
          <ol className="space-y-3">
            {plan.goals.map((g, i) => (
              <li key={i}>
                <Card>
                  <h2 className="font-semibold">
                    {i + 1}. {g.title}
                  </h2>
                  {g.why && <p className="mt-1 text-sm text-muted">{g.why}</p>}
                  {g.action && <p className="mt-2 text-sm">{g.action}</p>}
                  {g.link && (
                    <Link href={g.link} className="mt-2 inline-flex items-center gap-1 text-sm font-medium text-brand-600 hover:underline">
                      {g.link_label ?? "Open lesson"} <ArrowRight className="size-3.5" aria-hidden />
                    </Link>
                  )}
                </Card>
              </li>
            ))}
          </ol>
          <div className="flex flex-wrap items-center gap-3">
            <Button variant="secondary" onClick={makePlan} loading={busy}>Make a new plan</Button>
            <p className="text-xs text-muted">{plan.disclaimer}</p>
          </div>
        </div>
      )}
    </div>
  );
}
