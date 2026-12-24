"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Bot, CalendarClock, CreditCard, Receipt, TicketPercent, X } from "lucide-react";
import { Alert, Button, ButtonLink, Input, LoadError, PageHeader, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { StatefulButton, type ButtonState } from "@/components/beui/button/stateful";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { CycleToggle, dateFmt, PAYMENT_TONE, PlanCards, taka, TestModeBadge, yearlySaving } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia, EmptyTitle } from "@/components/vengeance/empty";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { useBusy } from "@/lib/use-busy";
import type { BillingCycle, BillingMe, Checkout, Entitlement, Payment, Plan, Quote } from "@/lib/types";

export default function BillingPage() {
  const me = useApi<BillingMe>("/billing/me");
  const plans = useApi<Plan[]>("/plans");
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  const [busy, setBusy] = useBusy<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [coupon, setCoupon] = useState<string | null>(null);
  const [quotes, setQuotes] = useState<Record<string, Quote>>({});
  const [couponError, setCouponError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [attempt, setAttempt] = useState(0);

  // Price every paid plan with the coupon (for this billing period). A coupon may fit only some plans.
  useEffect(() => {
    if (!coupon || !plans.data) return;
    let live = true;
    const buyable = plans.data.filter((p) => !p.contact_sales && p.slug !== "free");
    Promise.allSettled(
      buyable.map((p) => api<Quote>("/billing/quote", { method: "POST", body: { plan_slug: p.slug, billing_cycle: cycle, coupon_code: coupon } })),
    ).then((results) => {
      if (!live) return;
      const ok: Record<string, Quote> = {};
      let firstError: string | null = null;
      results.forEach((r) => {
        if (r.status === "fulfilled") ok[r.value.plan_slug] = r.value;
        else firstError ??= r.reason instanceof ApiError ? r.reason.message : "Could not check that coupon.";
      });
      setQuotes(ok);
      setCouponError(Object.keys(ok).length ? null : firstError);
      setChecking(false);
    });
    return () => {
      live = false;
    };
  }, [coupon, cycle, plans.data, attempt]);

  function applyCoupon(code: string | null) {
    setCouponError(null);
    setQuotes({});
    setChecking(!!code);
    setCoupon(code);
    setAttempt((n) => n + 1);
  }

  if (me.error) return <LoadError message={me.error.message} onRetry={me.reload} />;
  if (plans.error) return <LoadError message={plans.error.message} onRetry={plans.reload} />;
  if (!me.data || !plans.data) return <Spinner label="Loading your plan…" />;

  const { plan, subscription: sub } = me.data;
  const currentSlug = plan?.slug ?? null;
  const saving = Math.max(0, ...plans.data.map(yearlySaving));

  async function choose(p: Plan) {
    setError(null);
    setBusy(p.slug);
    try {
      const code = quotes[p.slug]?.coupon_code ?? null; // only send a coupon to plans it applies to
      const r = await api<Checkout>("/subscriptions", { method: "POST", body: { plan_slug: p.slug, billing_cycle: cycle, coupon_code: code } });
      window.location.assign(r.checkout_url); // the test checkout page
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not start checkout.");
      setBusy(null);
    }
  }

  function action(p: Plan) {
    if (p.contact_sales)
      return <ButtonLink href="/contact" variant="secondary" className="w-full">Talk to us</ButtonLink>;
    if (p.slug === "free") {
      if (currentSlug === "free") return <Button variant="secondary" className="w-full" disabled>Your plan</Button>;
      return (
        <p className="text-sm text-muted">
          {sub?.cancel_at_period_end ? "You move to Free when your paid period ends." : "Cancel your plan below to move to Free when it ends."}
        </p>
      );
    }
    if (sub?.sponsored)
      return <p className="text-sm text-muted">You can choose a plan once your scholarship ends.</p>;
    const label = p.slug === currentSlug ? `Renew for a ${cycle === "yearly" ? "year" : "month"}` : currentSlug && currentSlug !== "free" ? `Switch to ${p.name}` : `Get ${p.name}`;
    return (
      <Button
        variant={p.highlight || p.slug === currentSlug ? "primary" : "secondary"}
        className="w-full"
        loading={busy === p.slug}
        disabled={!!busy || !me.data?.payments_enabled}
        onClick={() => choose(p)}
      >
        {label}
      </Button>
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader title="Plans & billing" subtitle="Pick the plan that fits how you learn. Change or cancel any time.">
        {me.data.test_mode && <TestModeBadge className="self-start sm:self-auto" />}
      </PageHeader>

      <PaymentResult onSettled={me.reload} />
      {error && <Alert>{error}</Alert>}
      {!me.data.payments_enabled && <Alert tone="info">Online payments are not set up yet. You can still use everything in the Free plan.</Alert>}

      <CurrentPlan data={me.data} onChange={me.reload} />

      <section aria-labelledby="plans-heading" className="space-y-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <h2 id="plans-heading" className="text-[15px] font-semibold">All plans</h2>
            <p className="text-sm text-muted">
              One-off payments. Nothing renews by itself. Switching plans starts the new one today.
            </p>
          </div>
          <div className="flex flex-col gap-2 sm:items-end">
            <CycleToggle value={cycle} onChange={setCycle} saving={saving} />
          </div>
        </div>
        {!sub?.sponsored && <CouponBox applied={coupon} checking={checking} error={couponError} quotes={quotes} onApply={applyCoupon} />}
        <PlanCards plans={plans.data} cycle={cycle} currentSlug={currentSlug} quotes={quotes} action={action} />
      </section>

      <Purchases />
      <History payments={me.data.payments} />
    </div>
  );
}

function CurrentPlan({ data, onChange }: { data: BillingMe; onChange: () => void }) {
  const [state, setState] = useState<ButtonState>("idle");
  const [error, setError] = useState<string | null>(null);
  const sub = data.subscription;

  async function toggle() {
    setError(null);
    setState("loading");
    try {
      await api(`/subscriptions/${sub?.cancel_at_period_end ? "resume" : "cancel"}`, { method: "POST" });
      setState("success");
      onChange();
    } catch (e) {
      setState("error");
      setError(e instanceof ApiError ? e.message : "Could not update your plan.");
    }
  }

  return (
    <section aria-label="Your plan" className="grid gap-3 sm:grid-cols-3">
      <Card className="animate-enter shadow-card sm:col-span-3 lg:col-span-1" size="compact">
        <CardHeader>
          <CardDescription className="flex items-center gap-2 text-[13px] font-medium">
            <CreditCard className="size-4 text-brand-600" aria-hidden /> Your plan
          </CardDescription>
          <CardTitle as="h2" className="text-2xl tracking-tight">{data.plan?.name ?? "Free Student"}</CardTitle>
        </CardHeader>
        <CardContent>
          {data.institution && (!sub || data.plan?.name === data.institution.plan_name) ? (
            <AnimatedBadge status="info" size="sm">
              From {data.institution.institution_name} · until {dateFmt.format(new Date(`${data.institution.ends_on}T12:00:00+06:00`))}
            </AnimatedBadge>
          ) : sub?.sponsored ? (
            <AnimatedBadge status="info" size="sm">
              Scholarship{sub.sponsor ? ` · sponsored by ${sub.sponsor}` : ""}
            </AnimatedBadge>
          ) : sub ? (
            <AnimatedBadge status={sub.cancel_at_period_end ? "warning" : "success"} size="sm">
              {sub.cancel_at_period_end ? "Cancelled · ends with this period" : `Active · ${sub.billing_cycle}`}
            </AnimatedBadge>
          ) : (
            <AnimatedBadge status="neutral" size="sm" showIcon={false}>Free forever</AnimatedBadge>
          )}
        </CardContent>
      </Card>

      <Card className="animate-enter shadow-card [animation-delay:70ms]" size="compact">
        <CardHeader>
          <CardDescription className="flex items-center gap-2 text-[13px] font-medium">
            <CalendarClock className="size-4 text-brand-600" aria-hidden /> {sub ? (sub.cancel_at_period_end || sub.sponsored ? "Ends on" : "Paid until") : "Billing"}
          </CardDescription>
          <CardTitle className="text-2xl tracking-tight">{sub ? dateFmt.format(new Date(sub.current_period_end)) : "Nothing to pay"}</CardTitle>
          {sub && !sub.sponsored && (
            <CardAction>
              <StatefulButton size="sm" variant="ghost" state={state} onClick={toggle} loadingText="Saving" successText="Saved">
                {sub.cancel_at_period_end ? "Keep plan" : "Cancel plan"}
              </StatefulButton>
            </CardAction>
          )}
        </CardHeader>
        {error && <CardContent><p className="text-sm text-danger">{error}</p></CardContent>}
      </Card>

      <Card className="animate-enter shadow-card [animation-delay:140ms]" size="compact">
        <CardHeader>
          <CardDescription className="flex items-center gap-2 text-[13px] font-medium">
            <Bot className="size-4 text-brand-600" aria-hidden /> AI Tutor messages a day
          </CardDescription>
          <CardTitle className="text-2xl tracking-tight">
            <Digits value={data.ai_daily_limit} delay={300} />
          </CardTitle>
          <CardAction>
            <Link href="/tutor" className="text-sm font-medium text-brand-600 hover:text-brand-700">Open tutor</Link>
          </CardAction>
        </CardHeader>
      </Card>
    </section>
  );
}

/** Banner after returning from checkout (?payment=<tran_id>). Polls briefly while a gateway payment is confirming. */
function PaymentResult({ onSettled }: { onSettled: () => void }) {
  const tran = useSearchParams().get("payment");
  const router = useRouter();
  const [p, setP] = useState<Payment | null>(null);

  useEffect(() => {
    if (!tran) return;
    let live = true;
    let tries = 0;
    const load = () =>
      api<Payment>(`/payments/${encodeURIComponent(tran)}`).then(
        (r) => {
          if (!live) return;
          setP(r);
          if (r.status === "initiated" && tries++ < 5) setTimeout(load, 2000);
          else onSettled();
        },
        () => live && setP(null),
      );
    load();
    return () => {
      live = false;
    };
  }, [tran, onSettled]);

  if (!tran || !p) return null;
  const dismiss = () => router.replace("/billing");
  if (p.status === "paid")
    return (
      <Alert tone="success">
        Payment of {taka(p.amount)} received. {p.billing_cycle ? <>You&apos;re on {p.plan_name}</> : <>{p.plan_name} is yours</>}.{" "}
        {p.invoice_id && <Link href={`/billing/invoices/${p.invoice_id}`} className="font-medium underline">View invoice</Link>}{" "}
        <button type="button" onClick={dismiss} className="ml-1 text-sm underline">Dismiss</button>
      </Alert>
    );
  if (p.status === "initiated") return <Alert tone="info">We&apos;re confirming your payment with the gateway…</Alert>;
  return (
    <Alert>
      {p.status === "canceled" ? "You cancelled the payment." : `The payment didn't go through${p.failure_reason ? `: ${p.failure_reason}` : ""}.`} You
      weren&apos;t charged. <button type="button" onClick={dismiss} className="ml-1 underline">Dismiss</button>
    </Alert>
  );
}

function History({ payments }: { payments: Payment[] }) {
  return (
    <Card className="animate-enter shadow-card [animation-delay:210ms]">
      <CardHeader>
        <CardTitle as="h2">Payment history</CardTitle>
        <CardDescription>Every checkout you started, with invoices for paid ones.</CardDescription>
      </CardHeader>
      <CardContent>
        {payments.length ? (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Plan</TableHead>
                <TableHead className="text-right">Amount</TableHead>
                <TableHead>Status</TableHead>
                <TableHead className="hidden sm:table-cell">Method</TableHead>
                <TableHead className="text-right">Invoice</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {payments.map((p) => (
                <TableRow key={p.id}>
                  <TableCell className="whitespace-nowrap">{dateFmt.format(new Date(p.created_at))}</TableCell>
                  <TableCell>{p.plan_name} <span className="text-muted">· {p.billing_cycle ?? "one-off"}</span></TableCell>
                  <TableCell className="text-right tabular-nums">
                    {taka(p.amount)}
                    {p.discount_amount > 0 && <span className="block text-xs text-success">{p.coupon_code}: −{taka(p.discount_amount)}</span>}
                  </TableCell>
                  <TableCell>
                    <AnimatedBadge status={PAYMENT_TONE[p.status].status} size="sm" pulse={false}>{PAYMENT_TONE[p.status].label}</AnimatedBadge>
                  </TableCell>
                  <TableCell className="hidden text-muted sm:table-cell">{p.method ?? "—"}</TableCell>
                  <TableCell className="text-right">
                    {p.invoice_id ? (
                      <Link href={`/billing/invoices/${p.invoice_id}`} className="inline-flex items-center gap-1 font-medium text-brand-600 hover:text-brand-700">
                        <Receipt className="size-3.5" aria-hidden /> View
                      </Link>
                    ) : (
                      <span className="text-muted">—</span>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        ) : (
          <Empty>
            <EmptyHeader>
              <EmptyMedia variant="icon"><Receipt aria-hidden /></EmptyMedia>
              <EmptyTitle>No payments yet</EmptyTitle>
              <EmptyDescription>Your payments and invoices will show here.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
      </CardContent>
    </Card>
  );
}

function CouponBox({ applied, checking, error, quotes, onApply }: {
  applied: string | null;
  checking: boolean;
  error: string | null;
  quotes: Record<string, Quote>;
  onApply: (code: string | null) => void;
}) {
  const [code, setCode] = useState("");
  const fits = Object.values(quotes);
  if (applied && !error && !checking)
    return (
      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-success/30 bg-success-50 px-4 py-3 text-sm text-success">
        <TicketPercent className="size-4" aria-hidden />
        <span>
          <strong className="font-semibold">{applied}</strong> applied{fits[0]?.coupon_description ? `: ${fits[0].coupon_description}` : ""}. The
          prices below include it.
        </span>
        <button type="button" onClick={() => onApply(null)} className="ml-auto inline-flex items-center gap-1 font-medium hover:underline">
          <X className="size-3.5" aria-hidden /> Remove
        </button>
      </div>
    );
  return (
    <form
      className="flex flex-col gap-2 sm:flex-row sm:items-start"
      onSubmit={(e) => {
        e.preventDefault();
        if (code.trim()) onApply(code.trim().toUpperCase());
      }}
    >
      <div className="sm:w-72">
        <label htmlFor="coupon" className="sr-only">Coupon code</label>
        <Input id="coupon" placeholder="Coupon code" value={code} onChange={(e) => setCode(e.target.value)} invalid={!!error}
          autoComplete="off" className="uppercase placeholder:normal-case" />
        {error && <p className="mt-1 text-sm text-danger">{error}</p>}
      </div>
      <Button type="submit" variant="secondary" loading={checking} disabled={!code.trim()}>
        <TicketPercent className="size-4" aria-hidden /> Apply
      </Button>
    </form>
  );
}

/** One-off purchases still in use: academies, verified certificates, project evaluations. Hidden when there are none. */
function Purchases() {
  const { data } = useApi<Entitlement[]>("/me/entitlements");
  if (!data?.length) return null;
  const link = (e: Entitlement) =>
    e.product.kind === "academy" ? `/academies/${e.product.slug.replace(/^academy-/, "")}` : e.product.kind === "project_evaluation" ? `/projects/${e.target}` : null;
  return (
    <Card className="animate-enter shadow-card [animation-delay:180ms]">
      <CardHeader>
        <CardTitle as="h2">My purchases</CardTitle>
        <CardDescription>Bought once, yours to keep. A refund takes the access back.</CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="divide-y divide-line">
          {data.map((e) => {
            const href = link(e);
            return (
              <li key={e.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                <span>
                  <span className="font-medium">{e.product.name}</span>
                  {e.target_title && e.product.kind !== "academy" && <span className="text-muted"> · {e.target_title}</span>}
                  {e.used_at && <span className="text-muted"> · done</span>}
                </span>
                <span className="flex items-center gap-3 text-muted">
                  {dateFmt.format(new Date(e.granted_at))}
                  {href && (
                    <Link href={href} className="font-medium text-brand-600 hover:text-brand-700">
                      Open
                    </Link>
                  )}
                </span>
              </li>
            );
          })}
        </ul>
      </CardContent>
    </Card>
  );
}
