"use client";

import type { CSSProperties } from "react";
import { ArrowDownRight, ArrowUpRight, Repeat, UserMinus, UserPlus } from "lucide-react";
import { LoadError, PageHeader, Spinner } from "@/components/ui";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { MovementChart } from "@/components/billing/bi-charts";
import { taka } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { useApi } from "@/lib/use-api";
import type { SubscriptionAnalytics } from "@/lib/types";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

export default function SubscriptionsPage() {
  const res = useApi<SubscriptionAnalytics>("/admin/revenue/subscriptions");
  if (res.error) return <LoadError message={res.error.message} onRetry={res.reload} />;
  if (!res.data) return <Spinner label="Loading subscriptions…" />;
  const { months, cohorts, mix } = res.data;
  const last3 = months.filter((m) => !m.partial).slice(-3);
  const sum = (k: keyof (typeof months)[number]) => last3.reduce((s, m) => s + Number(m[k]), 0);
  const recent = months.filter((m) => m.new || m.reactivated || m.renewals || m.upgrades || m.downgrades || m.churned || m.paying_end);
  const totalMix = mix.plans.reduce((s, p) => s + p.subscribers, 0);

  return (
    <div className="space-y-6">
      <PageHeader title="Subscriptions" subtitle="Who joins, upgrades, renews and leaves, month by month. Scholarships aren't counted." />
      <AdminBillingNav />

      <p className="-mb-3 text-sm text-muted">Last three full months. This month so far is in the chart.</p>
      <section aria-label="Last three full months" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat i={0} icon={UserPlus} label="New & returning" value={sum("new") + sum("reactivated")} note={`${sum("reactivated")} came back`} />
        <Stat i={1} icon={ArrowUpRight} label="Upgrades" value={sum("upgrades")} note={`+${taka(sum("expansion_mrr"))} MRR`} />
        <Stat i={2} icon={UserMinus} label="Churned" value={sum("churned")} note={`−${taka(sum("churned_mrr"))} MRR`} />
        <Stat i={3} icon={Repeat} label="Renewals" value={sum("renewals")} note={`${sum("downgrades")} downgraded`} />
      </section>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card className="animate-enter shadow-card" style={delay(4)}>
          <CardHeader>
            <CardTitle as="h2">Gained and lost</CardTitle>
            <CardDescription>Paying students each month (Bangladesh time). * is the month in progress.</CardDescription>
          </CardHeader>
          <CardContent><MovementChart months={months} /></CardContent>
        </Card>

        <Card className="animate-enter shadow-card" style={delay(5)}>
          <CardHeader>
            <CardTitle as="h2">Plan mix</CardTitle>
            <CardDescription>Paying subscribers now.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {mix.plans.length === 0 ? <p className="text-sm text-muted">No paying subscribers yet.</p> : (
              <ul className="space-y-3">
                {mix.plans.map((p) => {
                  const share = totalMix ? Math.round((100 * p.subscribers) / totalMix) : 0;
                  return (
                    <li key={p.plan}>
                      <div className="flex justify-between text-sm"><span className="font-medium text-ink">{p.plan}</span><span className="tabular-nums text-muted">{p.subscribers} · {taka(p.mrr)}/mo</span></div>
                      <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-muted-bg"><div className="h-full rounded-full bg-brand-500" style={{ width: `${share}%` }} /></div>
                    </li>
                  );
                })}
              </ul>
            )}
            <dl className="grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm">
              <div><dt className="text-muted">Monthly / yearly</dt><dd className="font-medium tabular-nums">{mix.cycles.monthly} / {mix.cycles.yearly}</dd></div>
              <div><dt className="text-muted">Paid with a coupon</dt><dd className="font-medium tabular-nums">{mix.coupon_share_90d === null ? "—" : `${mix.coupon_share_90d}%`}</dd></div>
              <div className="col-span-2"><dt className="text-muted">Average coupon discount (90 days)</dt><dd className="font-medium tabular-nums">{mix.avg_discount_90d === null ? "—" : taka(mix.avg_discount_90d)}</dd></div>
            </dl>
          </CardContent>
        </Card>
      </div>

      <Card className="animate-enter shadow-card" style={delay(6)}>
        <CardHeader>
          <CardTitle as="h2">Monthly movement</CardTitle>
          <CardDescription>Net new MRR = new + upgrades − downgrades − churned. Churn is churned ÷ (paying at the start + new).</CardDescription>
        </CardHeader>
        <CardContent>
          {recent.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No paid subscriptions in the last 12 months.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Month</TableHead>
                  <TableHead className="text-right">New</TableHead>
                  <TableHead className="hidden text-right sm:table-cell">Back</TableHead>
                  <TableHead className="hidden text-right md:table-cell">Renewed</TableHead>
                  <TableHead className="text-right">Up / down</TableHead>
                  <TableHead className="text-right">Churned</TableHead>
                  <TableHead className="hidden text-right lg:table-cell">Churn</TableHead>
                  <TableHead className="text-right">Net new MRR</TableHead>
                  <TableHead className="hidden text-right sm:table-cell">Paying</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {recent.map((m) => (
                  <TableRow key={m.month}>
                    <TableCell className="font-medium text-ink">{m.label}{m.partial ? " *" : ""}</TableCell>
                    <TableCell className="text-right tabular-nums">{m.new}</TableCell>
                    <TableCell className="hidden text-right tabular-nums sm:table-cell">{m.reactivated}</TableCell>
                    <TableCell className="hidden text-right tabular-nums md:table-cell">{m.renewals}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      <span className="inline-flex items-center gap-0.5 text-success"><ArrowUpRight className="size-3" aria-hidden />{m.upgrades}</span>{" "}
                      <span className="inline-flex items-center gap-0.5 text-muted"><ArrowDownRight className="size-3" aria-hidden />{m.downgrades}</span>
                    </TableCell>
                    <TableCell className="text-right tabular-nums">{m.churned}</TableCell>
                    <TableCell className="hidden text-right tabular-nums text-muted lg:table-cell">{m.churn_rate}%</TableCell>
                    <TableCell className={`text-right font-medium tabular-nums ${m.net_new_mrr < 0 ? "text-danger" : "text-ink"}`}>{m.net_new_mrr < 0 ? "−" : ""}{taka(Math.abs(m.net_new_mrr))}</TableCell>
                    <TableCell className="hidden text-right tabular-nums sm:table-cell">{m.paying_end}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card className="animate-enter shadow-card" style={delay(7)}>
        <CardHeader>
          <CardTitle as="h2">Retention by first-payment month</CardTitle>
          <CardDescription>The share of each group still paying at the end of each later month.</CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-sm">
            <thead>
              <tr className="text-left text-muted">
                <th className="py-2 font-medium">First paid</th>
                <th className="py-2 text-right font-medium">Students</th>
                {Array.from({ length: 6 }, (_, k) => <th key={k} className="py-2 text-center font-medium">Month {k}</th>)}
              </tr>
            </thead>
            <tbody>
              {cohorts.map((c) => (
                <tr key={c.month} className="border-t border-line">
                  <td className="py-2 font-medium text-ink">{c.label}</td>
                  <td className="py-2 text-right tabular-nums">{c.students}</td>
                  {Array.from({ length: 6 }, (_, k) => {
                    const v = c.students ? c.retention[k] : null;
                    return (
                      <td key={k} className="p-1 text-center">
                        {v === null || v === undefined ? <span className="text-muted">·</span> : (
                          <span className="block rounded-md py-1 tabular-nums" style={{ background: `color-mix(in oklab, var(--chart-1) ${Math.round(v * 0.6)}%, transparent)` }}>{Math.round(v)}%</span>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>
    </div>
  );
}

function Stat({ i, icon: Icon, label, value, note }: { i: number; icon: typeof UserPlus; label: string; value: number; note: string }) {
  return (
    <Card size="compact" className="animate-enter shadow-card" style={delay(i)}>
      <CardContent className="space-y-1.5">
        <Icon className="size-4 text-brand-500" aria-hidden />
        <p className="text-2xl font-semibold tracking-tight tabular-nums"><Digits value={value} delay={i * 70} /></p>
        <p className="text-sm font-medium text-ink">{label}</p>
        <p className="text-xs text-muted">{note}</p>
      </CardContent>
    </Card>
  );
}
