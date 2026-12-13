"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { ArrowLeft, Printer, Sparkles } from "lucide-react";
import { Button, LoadError, Logo, Select, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardContent, CardDescription, CardHeader } from "@/components/beui/card";
import { taka } from "@/components/billing/plan-cards";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { useApi } from "@/lib/use-api";
import { EXPENSE_CATEGORIES, timeAgo, type Performance } from "@/lib/types";

/** The last 12 months and last 4 quarters, newest first (Bangladesh calendar). */
function periods(): { value: string; label: string }[] {
  const now = new Date(new Date().toLocaleString("en-US", { timeZone: "Asia/Dhaka" }));
  const out: { value: string; label: string }[] = [];
  for (let k = 0; k < 12; k++) {
    const d = new Date(now.getFullYear(), now.getMonth() - k, 1);
    out.push({ value: `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`, label: d.toLocaleString("en-GB", { month: "long", year: "numeric" }) + (k === 0 ? " (so far)" : "") });
  }
  const q = Math.floor(now.getMonth() / 3);
  for (let k = 0; k < 4; k++) {
    const qi = q - k, year = now.getFullYear() + Math.floor(qi / 4), qq = ((qi % 4) + 4) % 4 + 1;
    out.push({ value: `${year}-Q${qq}`, label: `Q${qq} ${year}${k === 0 ? " (so far)" : ""}` });
  }
  return out;
}

function Change({ value, inverse = false }: { value: number | null; inverse?: boolean }) {
  if (value === null) return <span className="text-muted">—</span>;
  const good = inverse ? value <= 0 : value >= 0;
  return <span className={good ? "text-success" : "text-danger"}>{value > 0 ? "+" : ""}{value}%</span>;
}

export default function PerformancePage() {
  const options = periods();
  const [period, setPeriod] = useState(options[1].value);
  const res = useApi<Performance>(`/admin/revenue/performance?period=${period}`);
  const p = res.data;

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 print:hidden">
        <Link href="/admin/billing/reports" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink"><ArrowLeft className="size-4" aria-hidden /> Reports</Link>
        <div className="flex items-center gap-2">
          <Select aria-label="Period" value={period} onChange={(e) => setPeriod(e.target.value)} className="h-10 w-56">
            <optgroup label="Months">{options.slice(0, 12).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</optgroup>
            <optgroup label="Quarters">{options.slice(12).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</optgroup>
          </Select>
          <Button variant="secondary" onClick={() => window.print()} disabled={!p}><Printer className="size-4" aria-hidden /> Print or save PDF</Button>
        </div>
      </div>

      {res.error ? <LoadError message={res.error.message} onRetry={res.reload} /> : !p ? <Spinner label="Building report…" /> : (
        <Card className="animate-enter shadow-card print:border-0 print:shadow-none">
          <CardHeader>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h1 className="text-2xl font-semibold tracking-tight text-ink">Business performance: {p.label}</h1>
                <CardDescription>
                  {new Date(p.start).toLocaleDateString("en-GB", { dateStyle: "medium" })} to {new Date(p.end).toLocaleDateString("en-GB", { dateStyle: "medium" })} · compared with the previous {p.period.includes("Q") ? "quarter" : "month"}
                </CardDescription>
              </div>
              <div className="flex flex-col items-end gap-2">
                <Logo className="h-6 w-auto" />
                {!p.complete && <AnimatedBadge size="sm" status="warning" pulse={false}>In progress</AnimatedBadge>}
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-8">
            <section aria-label="Headline figures" className="grid grid-cols-2 gap-4 sm:grid-cols-4">
              <Figure label="Net revenue" value={taka(p.pnl.net_revenue)} change={<Change value={p.changes.net_revenue} />} />
              <Figure label="Expenses" value={taka(p.pnl.total_expenses)} change={<Change value={p.changes.total_expenses} inverse />} />
              <Figure label="Profit" value={`${p.pnl.profit < 0 ? "−" : ""}${taka(Math.abs(p.pnl.profit))}`} change={<Change value={p.changes.profit} />} danger={p.pnl.profit < 0} />
              <Figure label="MRR at end" value={taka(p.mrr.end)} change={<Change value={p.mrr.change} />} />
            </section>

            <Section title="Profit and loss">
              <Table>
                <TableHeader>
                  <TableRow><TableHead>Line</TableHead><TableHead className="text-right">{p.label}</TableHead><TableHead className="text-right">Previous</TableHead></TableRow>
                </TableHeader>
                <TableBody>
                  <Line label="Student payments" a={p.pnl.gross_revenue - p.pnl.institution_revenue} b={p.previous.gross_revenue - p.previous.institution_revenue} />
                  <Line label="Institution licences" a={p.pnl.institution_revenue} b={p.previous.institution_revenue} />
                  <Line label="Refunds" a={-p.pnl.refunds} b={-p.previous.refunds} />
                  <Line label="Net revenue" a={p.pnl.net_revenue} b={p.previous.net_revenue} bold />
                  {EXPENSE_CATEGORIES.filter((c) => p.pnl.expenses[c.value] || p.previous.expenses[c.value]).map((c) => (
                    <Line key={c.value} label={c.label} a={-p.pnl.expenses[c.value]} b={-p.previous.expenses[c.value]} />
                  ))}
                  <Line label="Total expenses" a={-p.pnl.total_expenses} b={-p.previous.total_expenses} />
                  <Line label="Profit" a={p.pnl.profit} b={p.previous.profit} bold />
                </TableBody>
              </Table>
              <p className="mt-2 text-xs text-muted">Coupon discounts given: {taka(p.pnl.discounts)} · Margin: {p.pnl.margin === null ? "—" : `${p.pnl.margin}%`}</p>
            </Section>

            <div className="grid gap-8 sm:grid-cols-2">
              <Section title="Subscriptions">
                <Facts rows={[
                  ["Paying at start → end", `${p.subscriptions.paying_start} → ${p.subscriptions.paying_end}`],
                  ["New / came back", `${p.subscriptions.new} / ${p.subscriptions.reactivated}`],
                  ["Renewed", p.subscriptions.renewals],
                  ["Upgraded / downgraded", `${p.subscriptions.upgrades} / ${p.subscriptions.downgrades}`],
                  ["Churned", `${p.subscriptions.churned} (−${taka(p.subscriptions.churned_mrr)} MRR)`],
                  ["New paying students", `${p.pnl.new_paying_students}`],
                  ["New student sign-ups", p.students.new],
                ]} />
              </Section>
              <div className="space-y-8">
                <Section title="AI Tutor">
                  <Facts rows={[
                    ["Replies to students", p.ai.messages.toLocaleString("en-IN")],
                    ["Tokens", p.ai.tokens.toLocaleString("en-IN")],
                    ["Students using AI", p.ai.active_students],
                    ["AI API spend", p.ai.spend ? taka(p.ai.spend) : "None recorded"],
                    ["Cost per reply", p.ai.cost_per_message === null ? "—" : `৳${p.ai.cost_per_message}`],
                  ]} />
                </Section>
                <Section title="Institutions">
                  <Facts rows={[
                    ["Licences paid", p.institutions.licences_paid],
                    ["Licence revenue", taka(p.institutions.licence_revenue)],
                    ["Active partners", p.institutions.partners_active],
                  ]} />
                </Section>
              </div>
            </div>

            {p.insight && (
              <Section title="Latest AI review">
                <p className="flex items-start gap-2 text-sm"><Sparkles className="mt-0.5 size-4 shrink-0 text-brand-500" aria-hidden />{p.insight.headline}</p>
                <p className="mt-1 text-xs text-muted">Written {timeAgo(p.insight.created_at)}. <Link href="/admin/billing/insights" className="underline print:no-underline">Full review</Link></p>
              </Section>
            )}

            <p className="border-t border-line pt-4 text-xs text-muted">
              Amounts in BDT. Revenue counts on the day it is paid. Scholarships aren&apos;t revenue. Generated {new Date(p.generated_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Dhaka" })}.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Figure({ label, value, change, danger }: { label: string; value: string; change: ReactNode; danger?: boolean }) {
  return (
    <div className="rounded-xl border border-line p-4">
      <p className="text-xs text-muted">{label}</p>
      <p className={`mt-1 text-xl font-semibold tracking-tight tabular-nums ${danger ? "text-danger" : "text-ink"}`}>{value}</p>
      <p className="mt-0.5 text-xs tabular-nums">{change} <span className="text-muted">vs previous</span></p>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="break-inside-avoid">
      <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-muted">{title}</h2>
      {children}
    </section>
  );
}

function Line({ label, a, b, bold }: { label: string; a: number; b: number; bold?: boolean }) {
  const fmt = (n: number) => (n < 0 ? `−${taka(-n)}` : taka(n));
  return (
    <TableRow className={bold ? "font-semibold text-ink" : undefined}>
      <TableCell>{label}</TableCell>
      <TableCell className="text-right tabular-nums">{fmt(a)}</TableCell>
      <TableCell className="text-right tabular-nums text-muted">{fmt(b)}</TableCell>
    </TableRow>
  );
}

function Facts({ rows }: { rows: [string, ReactNode][] }) {
  return (
    <dl className="divide-y divide-line text-sm">
      {rows.map(([k, v]) => <div key={k} className="flex justify-between gap-4 py-2"><dt className="text-muted">{k}</dt><dd className="font-medium tabular-nums">{v}</dd></div>)}
    </dl>
  );
}
