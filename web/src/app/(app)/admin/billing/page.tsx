"use client";

import { useState, type CSSProperties } from "react";
import { Banknote, Pencil, Plus, Receipt, Repeat, RotateCcw, TrendingUp, Users } from "lucide-react";
import Link from "next/link";
import { Alert, Button, Field, Input, LoadError, PageHeader, Select, Spinner, Textarea } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { dateFmt, PAYMENT_TONE, taka, TestModeBadge } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { DayChart } from "@/components/staff/charts";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/vengeance/dialog";
import { Switch } from "@/components/vengeance/switch";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { AdminPayment, PaymentStatus, PlanAdmin, RevenueOverview } from "@/lib/types";
import type { LucideIcon } from "lucide-react";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

export default function AdminBillingPage() {
  const overview = useApi<RevenueOverview>("/admin/revenue/overview");
  const plans = useApi<PlanAdmin[]>("/admin/plans");
  const [status, setStatus] = useState<PaymentStatus | "">("");
  const payments = useApi<AdminPayment[]>(`/admin/payments?limit=50${status ? `&status=${status}` : ""}`);
  const [editing, setEditing] = useState<PlanAdmin | "new" | null>(null);
  const [refunding, setRefunding] = useState<AdminPayment | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  if (overview.error) return <LoadError message={overview.error.message} onRetry={overview.reload} />;
  if (!overview.data) return <Spinner label="Loading revenue…" />;
  const o = overview.data;

  return (
    <div className="space-y-6">
      <PageHeader title="Revenue" subtitle="Subscriptions, payments and plans. Financial data only: no student learning records here.">
        {o.test_mode && <TestModeBadge className="self-start sm:self-auto" />}
      </PageHeader>
      <AdminBillingNav />
      {notice && <Alert tone="info">{notice}</Alert>}

      <section aria-label="Key numbers" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi i={0} icon={Banknote} label="Total revenue" value={o.total_revenue} money note={`${taka(o.revenue_30d)} in the last 30 days`} />
        <Kpi i={1} icon={Repeat} label="Monthly recurring (MRR)" value={o.mrr} money note={`ARR ${taka(o.arr)}${o.institution_mrr ? ` · ${taka(o.institution_mrr)} institutions` : ""}`} />
        <Kpi i={2} icon={Users} label="Paying subscribers" value={o.paying_subscribers}
          note={`ARPU ${taka(o.arpu)} a month${o.sponsored_subscribers ? ` · ${o.sponsored_subscribers} on scholarship` : ""}`} />
        <Kpi i={3} icon={Receipt} label="Paid transactions" value={o.paid_transactions}
          note={o.failed_transactions_30d ? `${o.failed_transactions_30d} failed or cancelled in 30 days` : "No failed payments in 30 days"} />
      </section>

      <Card className="animate-enter shadow-card" style={delay(3.5)} size="compact">
        <CardHeader>
          <CardTitle as="h2">Business health</CardTitle>
          <CardDescription>Last 30 days unless noted. Hover a figure for how it&apos;s worked out.</CardDescription>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-3 lg:grid-cols-6">
            <Health label="Conversion" value={o.conversion_rate === null ? "—" : `${o.conversion_rate}%`} hint={`Students who ever paid, of all ${o.students} students`} />
            <Health label="Churn" value={`${o.churn_rate_30d}%`} hint="Paying students whose access ended and who didn't come back" />
            <Health label="LTV" value={o.ltv === null ? "—" : taka(o.ltv)} hint="ARPU ÷ monthly churn. Shown once anyone has churned." />
            <Health label="CAC" value={o.cac_30d === null ? "—" : taka(o.cac_30d)} hint={`Marketing spend ÷ ${o.new_paying_30d} new paying students`} />
            <Health label="Gross profit" value={taka(o.gross_profit_30d)} tone={o.gross_profit_30d < 0 ? "bad" : "good"}
              hint={`Revenue ${taka(o.revenue_30d)} − expenses ${taka(o.expenses_30d)}`} />
            <Health label="AI cost / student" value={o.ai_cost_per_student_30d === null ? "—" : taka(Math.round(o.ai_cost_per_student_30d))}
              hint="AI API expenses ÷ all students" />
          </dl>
          <p className="mt-4 text-xs text-muted">
            MRR is {taka(o.student_mrr)} from students and {taka(o.institution_mrr)} from {o.institutions_active} institution licence{o.institutions_active === 1 ? "" : "s"} ({o.seats_used} of {o.licensed_seats} seats in use
            {o.licenses_unpaid ? `, ${o.licenses_unpaid} unpaid` : ""}). <Link href="/admin/institutions" className="font-medium text-brand-600 hover:underline">Institutions</Link>
          </p>
          {o.one_off_revenue_30d > 0 && (
            <p className="mt-4 text-xs text-muted">
              {taka(o.one_off_revenue_30d)} of the last 30 days&apos; revenue came from one-off sales (academies, verified certificates, evaluations). It isn&apos;t
              part of MRR. <Link href="/admin/billing/products" className="font-medium text-brand-600 hover:underline">Products</Link>
            </p>
          )}
          {(o.refunds_30d > 0 || o.discounts_30d > 0) && (
            <p className="mt-4 text-xs text-muted">
              Refunded {taka(o.refunds_30d)} and gave {taka(o.discounts_30d)} in coupon discounts in the last 30 days.
            </p>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card className="animate-enter shadow-card" style={delay(4)}>
          <CardHeader>
            <CardTitle as="h2" className="flex items-center gap-2"><TrendingUp className="size-4 text-brand-500" aria-hidden /> Revenue, last 30 days</CardTitle>
            <CardDescription>Paid amounts by day (Bangladesh time), in BDT.</CardDescription>
          </CardHeader>
          <CardContent>
            <DayChart label="Revenue (৳)" data={o.daily_revenue.map((d) => ({ day: d.date, count: d.amount }))} />
          </CardContent>
        </Card>

        <Card className="animate-enter shadow-card" style={delay(4.5)}>
          <CardHeader>
            <CardTitle as="h2">Subscribers by plan</CardTitle>
            <CardDescription>Active now, with their monthly value.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="divide-y divide-line">
              {o.plans.map((p) => {
                const share = o.active_subscribers ? p.active_subscribers / o.active_subscribers : 0;
                return (
                  <li key={p.slug} className="py-2.5">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="font-medium text-ink">{p.name}</span>
                      <span className="tabular-nums text-muted">{p.active_subscribers} · {taka(p.mrr)}/mo</span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted-bg">
                      <div className="h-full rounded-full bg-brand-500 transition-[width] duration-500" style={{ width: `${share * 100}%` }} />
                    </div>
                  </li>
                );
              })}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card className="animate-enter shadow-card" style={delay(5)}>
        <CardHeader>
          <CardTitle as="h2">Plans</CardTitle>
          <CardDescription>Price changes apply to new purchases. Paid periods keep the price they were bought at.</CardDescription>
          <CardAction>
            <Button size="sm" variant="secondary" onClick={() => setEditing("new")}><Plus className="size-4" aria-hidden /> New plan</Button>
          </CardAction>
        </CardHeader>
        <CardContent>
          {plans.error ? (
            <LoadError message={plans.error.message} onRetry={plans.reload} />
          ) : !plans.data ? (
            <Spinner />
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Plan</TableHead>
                  <TableHead className="text-right">Monthly</TableHead>
                  <TableHead className="text-right">Yearly</TableHead>
                  <TableHead className="text-right">AI/day</TableHead>
                  <TableHead className="text-right">Active</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead><span className="sr-only">Edit</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {plans.data.map((p) => (
                  <TableRow key={p.id}>
                    <TableCell>
                      <span className="font-medium text-ink">{p.name}</span> <span className="text-muted">· {p.slug}</span>
                    </TableCell>
                    <TableCell className="text-right tabular-nums">{p.contact_sales ? "Custom" : taka(p.price_monthly)}</TableCell>
                    <TableCell className="text-right tabular-nums">{p.contact_sales ? "Custom" : taka(p.price_yearly)}</TableCell>
                    <TableCell className="text-right tabular-nums">{p.limits.ai_messages_per_day ?? "—"}</TableCell>
                    <TableCell className="text-right tabular-nums">{p.active_subscribers}</TableCell>
                    <TableCell>
                      <AnimatedBadge size="sm" status={p.is_active ? (p.is_public ? "success" : "info") : "neutral"} pulse={false}>
                        {p.is_active ? (p.is_public ? "Live" : "Hidden") : "Off"}
                      </AnimatedBadge>
                    </TableCell>
                    <TableCell className="text-right">
                      <Button size="sm" variant="ghost" onClick={() => setEditing(p)} aria-label={`Edit ${p.name}`}>
                        <Pencil className="size-4" aria-hidden />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card className="animate-enter shadow-card" style={delay(6)}>
        <CardHeader>
          <CardTitle as="h2">Payments</CardTitle>
          <CardDescription>The latest 50 checkouts.</CardDescription>
          <CardAction>
            <Select aria-label="Filter by status" value={status} onChange={(e) => setStatus(e.target.value as PaymentStatus | "")} className="h-9 w-36">
              <option value="">All</option>
              <option value="paid">Paid</option>
              <option value="initiated">Pending</option>
              <option value="failed">Failed</option>
              <option value="canceled">Cancelled</option>
            </Select>
          </CardAction>
        </CardHeader>
        <CardContent>
          {payments.error ? (
            <LoadError message={payments.error.message} onRetry={payments.reload} />
          ) : !payments.data ? (
            <Spinner />
          ) : payments.data.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">No payments{status ? " with this status" : " yet"}.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Student</TableHead>
                  <TableHead>Plan</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="hidden lg:table-cell">Transaction</TableHead>
                  <TableHead className="text-right">Invoice</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {payments.data.map((p) => (
                  <TableRow key={p.id}>
                    <TableCell className="whitespace-nowrap">{dateFmt.format(new Date(p.created_at))}</TableCell>
                    <TableCell>
                      <span className="block font-medium text-ink">{p.user_name}</span>
                      <span className="block text-xs text-muted">{p.user_email}</span>
                    </TableCell>
                    <TableCell>{p.plan_name} <span className="text-muted">· {p.billing_cycle ?? "one-off"}</span></TableCell>
                    <TableCell className="text-right tabular-nums">
                      {taka(p.amount)}
                      {p.discount_amount > 0 && <span className="block text-xs text-success">{p.coupon_code}</span>}
                    </TableCell>
                    <TableCell>
                      <AnimatedBadge size="sm" status={PAYMENT_TONE[p.status].status} pulse={false}>{PAYMENT_TONE[p.status].label}</AnimatedBadge>
                    </TableCell>
                    <TableCell className="hidden font-mono text-xs text-muted lg:table-cell">{p.tran_id}</TableCell>
                    <TableCell className="text-right whitespace-nowrap">
                      {p.invoice_id ? <Link href={`/billing/invoices/${p.invoice_id}`} className="align-middle font-medium text-brand-600 hover:text-brand-700">View</Link> : <span className="text-muted">—</span>}
                      {p.status === "paid" && (
                        <Button size="sm" variant="ghost" className="ml-1 align-middle" onClick={() => setRefunding(p)} aria-label={`Refund ${p.tran_id}`}>
                          <RotateCcw className="size-4" aria-hidden />
                        </Button>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {refunding && (
        <RefundDialog
          payment={refunding}
          onClose={() => setRefunding(null)}
          onDone={(manual) => {
            setRefunding(null);
            setNotice(manual
              ? "Refund recorded and access removed. Return the money in the gateway's merchant panel too."
              : "Refund recorded and access removed. Test payment, so no money needs returning.");
            payments.reload();
            overview.reload();
          }}
        />
      )}

      {editing && (
        <PlanDialog
          plan={editing === "new" ? null : editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            plans.reload();
            overview.reload();
          }}
        />
      )}
    </div>
  );
}

function Kpi({ i, icon: Icon, label, value, note, money }: { i: number; icon: LucideIcon; label: string; value: number; note: string; money?: boolean }) {
  return (
    <Card size="compact" className="animate-enter gap-3 shadow-card" style={delay(i)}>
      <CardContent className="flex items-center gap-2 text-[13px] font-medium text-muted">
        <span className="grid size-7 place-items-center rounded-lg bg-brand-50 text-brand-600">
          <Icon className="size-4" strokeWidth={1.9} aria-hidden />
        </span>
        {label}
      </CardContent>
      <CardContent>
        <p className="text-3xl font-semibold tracking-tight text-ink">
          {money && <span className="mr-0.5 text-2xl text-muted">৳</span>}
          <Digits value={value} delay={420 + i * 70} />
        </p>
        <p className="mt-1 text-xs text-muted">{note}</p>
      </CardContent>
    </Card>
  );
}

function Health({ label, value, hint, tone }: { label: string; value: string; hint: string; tone?: "good" | "bad" }) {
  return (
    <div title={hint}>
      <dt className="text-xs font-medium text-muted">{label}</dt>
      <dd className={`mt-1 text-xl font-semibold tabular-nums tracking-tight ${tone === "bad" ? "text-danger" : "text-ink"}`}>{value}</dd>
    </div>
  );
}

function RefundDialog({ payment, onClose, onDone }: { payment: AdminPayment; onClose: () => void; onDone: (manual: boolean) => void }) {
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function submit() {
    setSaving(true);
    setError(null);
    try {
      const r = await api<{ manual_refund_required: boolean }>(`/admin/payments/${payment.id}/refund`, { method: "POST", body: { reason } });
      onDone(r.manual_refund_required);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not refund this payment.");
      setSaving(false);
    }
  }
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Refund {taka(payment.amount)}?</DialogTitle>
          <DialogDescription>
            {payment.billing_cycle
              ? `${payment.user_name} loses the ${payment.billing_cycle === "yearly" ? "year" : "month"} of ${payment.plan_name} this payment bought.`
              : `${payment.user_name} loses access to ${payment.plan_name}. Certificates already earned stay.`}
            The student is notified and this is written to the audit log.
          </DialogDescription>
        </DialogHeader>
        {error && <Alert>{error}</Alert>}
        <Field label="Reason" htmlFor="refund-reason" hint="Kept with the payment for support and audits.">
          <Input id="refund-reason" value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Bought by mistake" />
        </Field>
        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>Keep payment</Button>
          <Button variant="danger" onClick={submit} loading={saving} disabled={reason.trim().length < 3}>Refund</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

/** Features are one per line; start a line with "Soon:" for a feature that hasn't shipped. */
const toLines = (p: PlanAdmin | null) => (p?.features ?? []).map((f) => (f.soon ? `Soon: ${f.label}` : f.label)).join("\n");
const fromLines = (text: string) =>
  text.split("\n").map((l) => l.trim()).filter(Boolean).map((l) => {
    const soon = /^soon:\s*/i.test(l);
    return { label: l.replace(/^soon:\s*/i, ""), soon };
  });

function PlanDialog({ plan, onClose, onSaved }: { plan: PlanAdmin | null; onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({
    slug: plan?.slug ?? "",
    name: plan?.name ?? "",
    tagline: plan?.tagline ?? "",
    price_monthly: String(plan?.price_monthly ?? 0),
    price_yearly: String(plan?.price_yearly ?? 0),
    ai: String(plan?.limits.ai_messages_per_day ?? ""),
    features: toLines(plan),
    is_active: plan?.is_active ?? true,
    is_public: plan?.is_public ?? true,
    highlight: plan?.highlight ?? false,
    contact_sales: plan?.contact_sales ?? false,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const set = (k: keyof typeof form) => (v: string | boolean) => setForm((f) => ({ ...f, [k]: v }));

  async function save() {
    setSaving(true);
    setError(null);
    setErrors({});
    const body = {
      name: form.name, tagline: form.tagline,
      price_monthly: Number(form.price_monthly) || 0, price_yearly: Number(form.price_yearly) || 0,
      limits: { ai_messages_per_day: form.ai ? Number(form.ai) : null },
      features: fromLines(form.features),
      is_active: form.is_active, is_public: form.is_public, highlight: form.highlight, contact_sales: form.contact_sales,
    };
    try {
      if (plan) await api(`/admin/plans/${plan.id}`, { method: "PATCH", body });
      else await api("/admin/plans", { method: "POST", body: { ...body, slug: form.slug } });
      onSaved();
    } catch (e) {
      if (e instanceof ApiError) {
        setErrors(e.fieldErrors());
        setError(e.message);
      } else setError("Could not save the plan.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{plan ? `Edit ${plan.name}` : "New plan"}</DialogTitle>
          <DialogDescription>Changes are written to the audit log.</DialogDescription>
        </DialogHeader>
        <div className="space-y-4">
          {error && <Alert>{error}</Alert>}
          {!plan && (
            <Field label="Slug" htmlFor="plan-slug" hint="Lowercase letters, numbers and dashes. Can't be changed later." error={errors.slug}>
              <Input id="plan-slug" value={form.slug} onChange={(e) => set("slug")(e.target.value)} invalid={!!errors.slug} />
            </Field>
          )}
          <Field label="Name" htmlFor="plan-name" error={errors.name}>
            <Input id="plan-name" value={form.name} onChange={(e) => set("name")(e.target.value)} invalid={!!errors.name} />
          </Field>
          <Field label="Tagline" htmlFor="plan-tagline" optional error={errors.tagline}>
            <Input id="plan-tagline" value={form.tagline} onChange={(e) => set("tagline")(e.target.value)} />
          </Field>
          <div className="grid grid-cols-3 gap-3">
            <Field label="Monthly ৳" htmlFor="plan-pm" error={errors.price_monthly}>
              <Input id="plan-pm" inputMode="numeric" value={form.price_monthly} onChange={(e) => set("price_monthly")(e.target.value.replace(/\D/g, ""))} />
            </Field>
            <Field label="Yearly ৳" htmlFor="plan-py" error={errors.price_yearly}>
              <Input id="plan-py" inputMode="numeric" value={form.price_yearly} onChange={(e) => set("price_yearly")(e.target.value.replace(/\D/g, ""))} />
            </Field>
            <Field label="AI msgs/day" htmlFor="plan-ai" optional>
              <Input id="plan-ai" inputMode="numeric" value={form.ai} onChange={(e) => set("ai")(e.target.value.replace(/\D/g, ""))} />
            </Field>
          </div>
          <Field label="Features" htmlFor="plan-features" hint='One per line. Start with "Soon:" for features that have not shipped.'>
            <Textarea id="plan-features" rows={6} value={form.features} onChange={(e) => set("features")(e.target.value)} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            {([["is_active", "Can be bought"], ["is_public", "Shown on pricing"], ["highlight", "Most popular"], ["contact_sales", "Custom pricing"]] as const).map(([k, label]) => (
              <label key={k} className="flex items-center justify-between gap-2 rounded-xl border border-line p-3 text-sm">
                {label}
                <Switch checked={form[k]} onCheckedChange={(v) => set(k)(v)} />
              </label>
            ))}
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button onClick={save} loading={saving}>Save plan</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
