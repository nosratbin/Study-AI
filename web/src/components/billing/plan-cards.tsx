"use client";

import type { CSSProperties, ReactNode } from "react";
import { Check, Clock } from "lucide-react";
import { AnimatedBadge, type AnimatedBadgeStatus } from "@/components/beui/animated-badge";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/beui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";
import { NumberAnimation } from "@/components/obsidian/number-animation";
import type { BillingCycle, PaymentStatus, Plan, Quote } from "@/lib/types";
import { cn } from "@/lib/utils";

export const taka = (n: number) => `${n < 0 ? "−" : ""}৳${Math.abs(n).toLocaleString("en-IN")}`;

export const PAYMENT_TONE: Record<PaymentStatus, { status: AnimatedBadgeStatus; label: string }> = {
  paid: { status: "success", label: "Paid" },
  initiated: { status: "loading", label: "Pending" },
  failed: { status: "danger", label: "Failed" },
  canceled: { status: "neutral", label: "Cancelled" },
  refunded: { status: "warning", label: "Refunded" },
};

export const dateFmt = new Intl.DateTimeFormat("en-GB", { dateStyle: "medium", timeZone: "Asia/Dhaka" });

/** Yearly price as a saving against twelve months, e.g. 17 (%). */
export function yearlySaving(plan: Plan) {
  if (!plan.price_monthly || !plan.price_yearly) return 0;
  return Math.round((1 - plan.price_yearly / (plan.price_monthly * 12)) * 100);
}

export function TestModeBadge({ className }: { className?: string }) {
  return (
    <AnimatedBadge status="warning" size="sm" className={className}>
      Test mode · no real money
    </AnimatedBadge>
  );
}

/** Monthly / yearly switch (BeUI segmented tabs). */
export function CycleToggle({ value, onChange, saving }: { value: BillingCycle; onChange: (c: BillingCycle) => void; saving: number }) {
  return (
    <Tabs value={value} onValueChange={(v) => onChange(v as BillingCycle)} variant="segment">
      <TabsList aria-label="Billing period">
        <TabsTrigger value="monthly">Monthly</TabsTrigger>
        <TabsTrigger value="yearly">
          Yearly{saving > 0 && <span className="ml-1.5 text-xs font-semibold text-success">save {saving}%</span>}
        </TabsTrigger>
      </TabsList>
    </Tabs>
  );
}

/**
 * The plan grid. `action` renders each card's button, so the public pricing page (sign up) and the in-app billing page
 * (buy, renew, switch) share one layout. Features that have not shipped carry a "Soon" tag.
 */
export function PlanCards({
  plans,
  cycle,
  currentSlug,
  quotes,
  action,
}: {
  plans: Plan[];
  cycle: BillingCycle;
  currentSlug?: string | null;
  /** Coupon prices by plan slug: shown with the list price struck through. */
  quotes?: Record<string, Quote>;
  action: (plan: Plan) => ReactNode;
}) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {plans.map((p, i) => {
        const current = p.slug === currentSlug;
        const list = cycle === "yearly" ? p.price_yearly : p.price_monthly;
        const deal = quotes?.[p.slug];
        const amount = deal ? deal.amount : list;
        return (
          <li key={p.id} className="animate-enter flex" style={{ animationDelay: `${i * 70}ms` } as CSSProperties}>
            <Card
              selected={p.highlight}
              className={cn("w-full shadow-card", p.highlight && "border-brand-500")}
            >
              <CardHeader>
                <div className="flex min-h-6 flex-wrap items-center gap-2">
                  <CardTitle as="h3">{p.name}</CardTitle>
                  {current && <AnimatedBadge status="success" size="sm">Current</AnimatedBadge>}
                  {p.highlight && !current && <AnimatedBadge status="info" size="sm" showIcon={false}>Most popular</AnimatedBadge>}
                </div>
                <CardDescription>{p.tagline}</CardDescription>
              </CardHeader>
              <CardContent>
                {p.contact_sales ? (
                  <p className="text-3xl font-semibold tracking-tight">Custom</p>
                ) : (
                  <>
                    <p className="flex flex-wrap items-baseline gap-x-1.5">
                      <NumberAnimation value={amount} format={taka} className="text-3xl font-semibold tracking-tight text-ink" />
                      {deal && <s className="text-base text-muted">{taka(list)}</s>}
                      <span className="text-sm text-muted">{list ? (cycle === "yearly" ? "/ year" : "/ month") : "forever"}</span>
                    </p>
                    {deal && (
                      <AnimatedBadge status="success" size="sm" className="mt-2">
                        {deal.coupon_code}: {taka(deal.discount_amount)} off
                      </AnimatedBadge>
                    )}
                  </>
                )}
                <ul className="mt-5 space-y-2.5">
                  {p.features.map((f) => (
                    <li key={f.label} className={cn("flex items-start gap-2", f.soon && "text-muted")}>
                      {f.soon ? (
                        <Clock className="mt-0.5 size-4 shrink-0" aria-hidden />
                      ) : (
                        <Check className="mt-0.5 size-4 shrink-0 text-brand-500" aria-hidden />
                      )}
                      <span>
                        {f.label}
                        {f.soon && <span className="ml-1.5 rounded-full bg-muted-bg px-1.5 py-0.5 text-[11px] font-medium">Soon</span>}
                      </span>
                    </li>
                  ))}
                </ul>
              </CardContent>
              <CardFooter className="mt-auto">{action(p)}</CardFooter>
            </Card>
          </li>
        );
      })}
    </ul>
  );
}
