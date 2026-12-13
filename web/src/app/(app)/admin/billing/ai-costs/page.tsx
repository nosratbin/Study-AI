"use client";

import { useState, type CSSProperties } from "react";
import Link from "next/link";
import { Bot, Coins, MessageSquare, Users } from "lucide-react";
import { Alert, Field, Input, LoadError, PageHeader, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { UsageChart } from "@/components/billing/bi-charts";
import { taka } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { useApi } from "@/lib/use-api";
import type { AiCosts } from "@/lib/types";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });
const money = (n: number | null, digits = 2) => (n === null ? "—" : `৳${n.toLocaleString("en-IN", { maximumFractionDigits: digits })}`);

export default function AiCostsPage() {
  const [days, setDays] = useState("30");
  const [rate, setRate] = useState("");
  const valid = rate === "" || (Number(rate) >= 0 && Number(rate) <= 1_000_000);
  const q = `/admin/revenue/ai-costs?days=${days}${valid && rate ? `&rate=${Number(rate)}` : ""}`;
  const res = useApi<AiCosts>(q);
  const d = res.data;


  return (
    <div className="space-y-6">
      <PageHeader title="AI costs" subtitle="What the AI Tutor costs to run, by plan. Students only; usage is counted, never read." />
      <AdminBillingNav />

      <div className="flex flex-wrap items-end justify-between gap-4">
        <Tabs value={days} onValueChange={setDays} variant="pill">
          <TabsList aria-label="Window">
            <TabsTrigger value="7">7 days</TabsTrigger>
            <TabsTrigger value="30">30 days</TabsTrigger>
            <TabsTrigger value="90">90 days</TabsTrigger>
          </TabsList>
        </Tabs>
        <Field label="Estimated rate (৳ per 1M tokens)" htmlFor="rate" optional error={valid ? undefined : "Enter 0 to 1,000,000"}
          hint="Used only when no AI API expenses are recorded.">
          <Input id="rate" inputMode="decimal" value={rate} invalid={!valid} onChange={(e) => setRate(e.target.value.trim())} placeholder="e.g. 50" className="w-56" />
        </Field>
      </div>

      {res.error ? <LoadError message={res.error.message} onRetry={res.reload} /> : !d ? <Spinner label="Counting usage…" /> : (
        <>
          {d.cost_source === "none" && (
            <Alert tone="info">
              No AI API bills are recorded for this window, so costs aren&apos;t shown. <Link href="/admin/billing/expenses" className="font-medium underline">Record AI API expenses</Link> or set an estimated rate above.
            </Alert>
          )}

          <section aria-label="Totals" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat i={0} icon={MessageSquare} label="AI replies" value={d.messages} note={`${d.tokens_per_message ?? 0} tokens each on average`} />
            <Stat i={1} icon={Bot} label="Tokens" value={d.tokens} note={`Last ${d.days} days`} />
            <Stat i={2} icon={Users} label="Students using AI" value={d.active_students} note={`of ${d.students.toLocaleString("en-IN")} · ${d.messages_per_active_student ?? 0} replies each`} />
            <Card size="compact" className="animate-enter shadow-card" style={delay(3)}>
              <CardContent className="space-y-1.5">
                <Coins className="size-4 text-brand-500" aria-hidden />
                <p className="text-2xl font-semibold tracking-tight tabular-nums">{money(d.cost)}</p>
                <p className="flex items-center gap-2 text-sm font-medium text-ink">
                  Cost
                  {d.cost_source !== "none" && <AnimatedBadge size="sm" pulse={false} status={d.cost_source === "expenses" ? "success" : "warning"}>{d.cost_source === "expenses" ? "Actual" : "Estimate"}</AnimatedBadge>}
                </p>
                <p className="text-xs text-muted">{d.cost_share_of_revenue === null ? "Share of revenue: —" : `${d.cost_share_of_revenue}% of ${taka(d.revenue)} revenue`}</p>
              </CardContent>
            </Card>
          </section>

          <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
            <Card className="animate-enter shadow-card" style={delay(4)}>
              <CardHeader>
                <CardTitle as="h2">Daily usage</CardTitle>
                <CardDescription>AI Tutor replies to students and the tokens they used (Bangladesh time).</CardDescription>
              </CardHeader>
              <CardContent><UsageChart daily={d.daily} /></CardContent>
            </Card>
            <Card className="animate-enter shadow-card" style={delay(5)}>
              <CardHeader>
                <CardTitle as="h2">Unit costs</CardTitle>
                <CardDescription>{d.cost_source === "expenses" ? `From ${taka(d.ai_expenses)} of AI API bills.` : d.cost_source === "estimate" ? `At ৳${d.rate_per_million} per million tokens.` : "Add a cost source to see these."}</CardDescription>
              </CardHeader>
              <CardContent>
                <dl className="divide-y divide-line text-sm">
                  {[
                    ["Per million tokens", money(d.cost_per_million_tokens)],
                    ["Per reply", money(d.cost_per_message, 3)],
                    ["Per student using AI", money(d.cost_per_active_student)],
                    ["Per student (all)", money(d.cost_per_student)],
                  ].map(([k, v]) => (
                    <div key={k} className="flex justify-between py-2.5"><dt className="text-muted">{k}</dt><dd className="font-medium tabular-nums">{v}</dd></div>
                  ))}
                </dl>
              </CardContent>
            </Card>
          </div>

          <Card className="animate-enter shadow-card" style={delay(6)}>
            <CardHeader>
              <CardTitle as="h2">By plan</CardTitle>
              <CardDescription>Each student counts under the plan they have today, including institution licences. &ldquo;At limit&rdquo; means they asked as many questions as their daily allowance on at least one day.</CardDescription>
              <CardAction><span className="text-xs text-muted">Monthly cost scales the window to 30 days</span></CardAction>
            </CardHeader>
            <CardContent>
              {d.plans.length === 0 ? (
                <p className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No students used the AI Tutor in this window.</p>
              ) : (
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Plan</TableHead>
                      <TableHead className="text-right">Students</TableHead>
                      <TableHead className="hidden text-right sm:table-cell">Replies</TableHead>
                      <TableHead className="text-right">Tokens</TableHead>
                      <TableHead className="hidden text-right md:table-cell">Cost</TableHead>
                      <TableHead className="text-right">Per student / month</TableHead>
                      <TableHead className="hidden text-right lg:table-cell">Of price</TableHead>
                      <TableHead className="text-right">At limit</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {d.plans.map((p) => (
                      <TableRow key={p.plan}>
                        <TableCell className="font-medium text-ink">{p.plan}<span className="block text-xs font-normal text-muted">{p.price_monthly ? `${taka(p.price_monthly)}/mo` : "Free"}{p.daily_limit ? ` · ${p.daily_limit} a day` : ""}</span></TableCell>
                        <TableCell className="text-right tabular-nums">{p.students}</TableCell>
                        <TableCell className="hidden text-right tabular-nums sm:table-cell">{p.messages}<span className="block text-xs text-muted">{p.messages_per_student} each</span></TableCell>
                        <TableCell className="text-right tabular-nums">{p.tokens.toLocaleString("en-IN")}<span className="block text-xs text-muted">{p.share ?? 0}%</span></TableCell>
                        <TableCell className="hidden text-right tabular-nums md:table-cell">{money(p.cost)}</TableCell>
                        <TableCell className="text-right tabular-nums">{money(p.cost_per_student_month)}</TableCell>
                        <TableCell className={`hidden text-right tabular-nums lg:table-cell ${(p.cost_share_of_price ?? 0) >= 50 ? "font-medium text-danger" : ""}`}>{p.cost_share_of_price === null ? "—" : `${p.cost_share_of_price}%`}</TableCell>
                        <TableCell className="text-right tabular-nums">{p.students_at_limit}<span className="block text-xs text-muted">{p.limit_days} day{p.limit_days === 1 ? "" : "s"}</span></TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function Stat({ i, icon: Icon, label, value, note }: { i: number; icon: typeof Bot; label: string; value: number; note: string }) {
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
