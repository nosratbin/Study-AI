"use client";

import { useState } from "react";
import { ButtonLink, LoadError, Spinner } from "@/components/ui";
import { CycleToggle, PlanCards, yearlySaving } from "@/components/billing/plan-cards";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import type { BillingCycle, Plan } from "@/lib/types";

/** Public pricing: the same plan cards as in-app billing, with sign-up or "go to billing" buttons. */
export function PublicPricing() {
  const plans = useApi<Plan[]>("/plans");
  const { user } = useAuth();
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  if (plans.error) return <LoadError message={plans.error.message} onRetry={plans.reload} />;
  if (!plans.data) return <Spinner label="Loading plans…" />;
  const student = user?.role === "student";

  return (
    <div className="space-y-6">
      <div className="flex justify-center">
        <CycleToggle value={cycle} onChange={setCycle} saving={Math.max(0, ...plans.data.map(yearlySaving))} />
      </div>
      <PlanCards
        plans={plans.data}
        cycle={cycle}
        action={(p) =>
          p.contact_sales ? (
            <ButtonLink href="/contact" variant="secondary" className="w-full">Talk to us</ButtonLink>
          ) : student ? (
            <ButtonLink href="/billing" variant={p.highlight ? "primary" : "secondary"} className="w-full">
              {p.slug === "free" ? "Open your account" : `Choose ${p.name}`}
            </ButtonLink>
          ) : (
            <ButtonLink href="/register" variant={p.highlight ? "primary" : "secondary"} className="w-full">
              {p.slug === "free" ? "Start free" : `Start with ${p.name}`}
            </ButtonLink>
          )
        }
      />
    </div>
  );
}
