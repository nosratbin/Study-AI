"use client";

import { useState, type CSSProperties } from "react";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Eye, FileBarChart, Info, Lightbulb, Sparkles, TrendingUp } from "lucide-react";
import { Alert, LoadError, PageHeader, Select, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { StatefulButton, type ButtonState } from "@/components/beui/button";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { ForecastChart } from "@/components/billing/bi-charts";
import { taka } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { timeAgo, type AiInsight, type Forecast, type InsightsOut, type Tone } from "@/lib/types";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

const TONE: Record<Tone, { icon: typeof Info; badge: "danger" | "warning" | "success" | "info"; label: string; color: string }> = {
  risk: { icon: AlertTriangle, badge: "danger", label: "Risk", color: "text-danger" },
  watch: { icon: Eye, badge: "warning", label: "Watch", color: "text-amber-600" },
  positive: { icon: CheckCircle2, badge: "success", label: "Good", color: "text-success" },
  info: { icon: Info, badge: "info", label: "Note", color: "text-muted" },
};

export default function InsightsPage() {
  const fc = useApi<Forecast>("/admin/revenue/forecast");
  const ins = useApi<InsightsOut>("/admin/insights");

  return (
    <div className="space-y-6">
      <PageHeader title="Forecast & insights" subtitle="Where revenue is heading, and what to do about it. Built from aggregate figures only.">
        <Link href="/admin/billing/performance" className="inline-flex h-10 items-center gap-2 self-start rounded-xl border border-line px-4 text-sm font-medium hover:bg-muted-bg sm:self-auto">
          <FileBarChart className="size-4" aria-hidden /> Performance report
        </Link>
      </PageHeader>
      <AdminBillingNav />

      {ins.error ? <LoadError message={ins.error.message} onRetry={ins.reload} /> : !ins.data ? <Spinner /> : (
        <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
          <AiSummary data={ins.data} onNew={ins.reload} />
          <Card className="animate-enter shadow-card" style={delay(1)}>
            <CardHeader>
              <CardTitle as="h2" className="flex items-center gap-2"><Lightbulb className="size-4 text-brand-500" aria-hidden /> Checks</CardTitle>
              <CardDescription>Fixed rules run on every load. No AI involved.</CardDescription>
            </CardHeader>
            <CardContent>
              {ins.data.rules.length === 0 ? (
                <p className="text-sm text-muted">Nothing flagged right now.</p>
              ) : (
                <ul className="space-y-3">
                  {ins.data.rules.map((r) => {
                    const t = TONE[r.tone];
                    return (
                      <li key={r.key} className="flex gap-3">
                        <t.icon className={`mt-0.5 size-4 shrink-0 ${t.color}`} aria-label={t.label} />
                        <span>
                          <span className="block text-sm font-medium text-ink">{r.title}</span>
                          <span className="block text-sm text-muted">{r.detail}</span>
                        </span>
                      </li>
                    );
                  })}
                </ul>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {fc.error ? <LoadError message={fc.error.message} onRetry={fc.reload} /> : !fc.data ? <Spinner label="Forecasting…" /> : <ForecastView f={fc.data} />}
    </div>
  );
}

function AiSummary({ data, onNew }: { data: InsightsOut; onNew: () => void }) {
  const [state, setState] = useState<ButtonState>("idle");
  const [error, setError] = useState<string | null>(null);
  const [picked, setPicked] = useState<AiInsight | null>(null);
  const shown = picked ?? data.latest;

  async function generate() {
    setState("loading");
    setError(null);
    try {
      const row = await api<AiInsight>("/admin/insights", { method: "POST" });
      setPicked(row);
      setState("success");
      onNew();
      setTimeout(() => setState("idle"), 1200);
    } catch (e) {
      setState("error");
      setError(e instanceof ApiError ? e.message : "Could not write a summary.");
    }
  }
  async function open(id: string) {
    setError(null);
    try {
      setPicked(await api<AiInsight>(`/admin/insights/${id}`));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not open that review.");
    }
  }

  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2" className="flex items-center gap-2"><Sparkles className="size-4 text-brand-500" aria-hidden /> AI business review</CardTitle>
        <CardDescription>Written by the AI model from this page&apos;s numbers. It sees no names, emails or messages. Check figures before acting.</CardDescription>
        <CardAction>
          <StatefulButton size="sm" state={state} onClick={generate} disabled={!data.ai_available} loadingText="Writing" successText="Done"
            icon={<Sparkles className="size-4" aria-hidden />}>
            {data.latest ? "New review" : "Write review"}
          </StatefulButton>
        </CardAction>
      </CardHeader>
      <CardContent className="space-y-4">
        {error && <Alert>{error}</Alert>}
        {!data.ai_available && <Alert tone="info">AI isn&apos;t configured on this server, so only the checks are available.</Alert>}
        {!shown ? (
          <p className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No review yet. Write one to get a plain-English summary and next steps.</p>
        ) : !shown.insights ? <Spinner /> : (
          <>
            <p className="text-lg font-semibold tracking-tight text-ink">{shown.headline}</p>
            <ul className="space-y-3">
              {shown.insights.map((i, n) => (
                <li key={n} className="flex items-start gap-3">
                  <AnimatedBadge size="sm" status={TONE[i.tone].badge} pulse={false} className="mt-0.5 shrink-0">{TONE[i.tone].label}</AnimatedBadge>
                  <span>
                    <span className="block text-sm font-medium text-ink">{i.title}</span>
                    <span className="block text-sm text-muted">{i.detail}</span>
                  </span>
                </li>
              ))}
            </ul>
            {shown.actions && shown.actions.length > 0 && (
              <div className="rounded-xl bg-muted-bg/60 p-4">
                <p className="text-xs font-medium uppercase tracking-wider text-muted">This month</p>
                <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm">
                  {shown.actions.map((a, n) => <li key={n}>{a}</li>)}
                </ol>
              </div>
            )}
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
              <span>Written {timeAgo(shown.created_at)}{shown.provider ? ` · ${shown.provider}` : ""}</span>
              {data.history.length > 1 && (
                <Select aria-label="Earlier reviews" value={shown.id} onChange={(e) => open(e.target.value)} className="h-8 w-48 text-xs">
                  {data.history.map((h) => <option key={h.id} value={h.id}>{new Date(h.created_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Dhaka" })}</option>)}
                </Select>
              )}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

const CONFIDENCE = { low: "warning", medium: "info", high: "success" } as const;

function ForecastView({ f }: { f: Forecast }) {
  const a = f.assumptions;
  return (
    <>
      <section aria-label="Six-month outlook" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Kpi i={2} label="Revenue, next 6 months" value={f.totals.revenue} note={f.totals.renewal_upside ? `+ ${taka(f.totals.renewal_upside)} if licences renew` : "Recurring plus signed licences"} />
        <Kpi i={3} label="Expenses, next 6 months" value={f.totals.expenses} note={`${taka(a.expenses_per_month)} a month (recent average)`} />
        <Kpi i={4} label="Profit, next 6 months" value={f.totals.profit} note={f.totals.profit < 0 ? "A loss at this pace" : "If the pace holds"} />
        <Kpi i={5} label="MRR change" value={f.totals.mrr_change} note={`Ends near ${taka(f.forecast.at(-1)?.mrr ?? 0)} a month`} />
      </section>

      <Card className="animate-enter shadow-card" style={delay(6)}>
        <CardHeader>
          <CardTitle as="h2" className="flex items-center gap-2"><TrendingUp className="size-4 text-brand-500" aria-hidden /> Revenue forecast</CardTitle>
          <CardDescription>Last six months, then the next six. The shaded band is the likely range; * marks the month in progress.</CardDescription>
          <CardAction>
            <AnimatedBadge size="sm" status={CONFIDENCE[f.confidence]} pulse={false}>
              {f.confidence === "low" ? "Low confidence" : f.confidence === "medium" ? "Medium confidence" : "High confidence"}
            </AnimatedBadge>
          </CardAction>
        </CardHeader>
        <CardContent className="space-y-5">
          <ForecastChart data={f} />
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Month</TableHead>
                <TableHead className="text-right">MRR</TableHead>
                <TableHead className="hidden text-right sm:table-cell">Paying</TableHead>
                <TableHead className="text-right">Revenue</TableHead>
                <TableHead className="hidden text-right md:table-cell">Range</TableHead>
                <TableHead className="hidden text-right lg:table-cell">Expenses</TableHead>
                <TableHead className="text-right">Profit</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {f.forecast.map((r) => (
                <TableRow key={r.month}>
                  <TableCell className="font-medium text-ink">{r.label}</TableCell>
                  <TableCell className="text-right tabular-nums">{taka(r.mrr)}</TableCell>
                  <TableCell className="hidden text-right tabular-nums sm:table-cell">{r.paying}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {taka(r.revenue)}
                    {r.contracted_licences > 0 && <span className="block text-xs text-muted">incl. {taka(r.contracted_licences)} licences</span>}
                  </TableCell>
                  <TableCell className="hidden text-right text-xs tabular-nums text-muted md:table-cell">{taka(r.revenue_low)} – {taka(r.revenue_high)}</TableCell>
                  <TableCell className="hidden text-right tabular-nums text-muted lg:table-cell">{taka(r.expenses)}</TableCell>
                  <TableCell className={`text-right font-medium tabular-nums ${r.profit < 0 ? "text-danger" : "text-ink"}`}>{taka(r.profit)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="rounded-xl border border-line p-4 text-sm">
            <p className="font-medium text-ink">How this is worked out</p>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-muted">
              <li>Each month keeps {100 - a.monthly_churn}% of student MRR (churn {a.monthly_churn}%) and adds {taka(a.net_new_mrr_per_month)} of new and upgraded MRR{a.based_on_months.length ? `, the average of ${a.based_on_months.join(", ")}` : ""}.</li>
              <li>Institution MRR follows licences already paid; unpaid signed licences count in the month they start, or next month if already running. Renewals aren&apos;t counted until signed.</li>
              <li>Expenses repeat the average of the last three full months, counted from the first recorded expense. Based on {f.data_months} month{f.data_months === 1 ? "" : "s"} of paid activity{f.data_months < 3 ? ", so treat it as a rough guide" : ""}.</li>
            </ul>
          </div>
        </CardContent>
      </Card>
    </>
  );
}

function Kpi({ i, label, value, note }: { i: number; label: string; value: number; note: string }) {
  return (
    <Card size="compact" className="animate-enter shadow-card" style={delay(i)}>
      <CardContent className="space-y-1.5">
        <p className={`text-2xl font-semibold tracking-tight tabular-nums ${value < 0 ? "text-danger" : ""}`}>
          {value < 0 ? "−" : ""}৳<Digits value={Math.abs(value)} delay={i * 70} />
        </p>
        <p className="text-sm font-medium text-ink">{label}</p>
        <p className="text-xs text-muted">{note}</p>
      </CardContent>
    </Card>
  );
}
