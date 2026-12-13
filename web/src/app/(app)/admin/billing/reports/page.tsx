"use client";

import Link from "next/link";

import { useState } from "react";
import { Download, FileBarChart } from "lucide-react";
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts";
import { LoadError, PageHeader, Select, Spinner } from "@/components/ui";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";
import { AdminBillingNav } from "@/components/billing/admin-nav";
import { taka } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/vengeance/chart";
import { Table, TableBody, TableCell, TableFooter, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { useApi } from "@/lib/use-api";
import { EXPENSE_CATEGORIES, type RevenueReport } from "@/lib/types";
import { cn } from "@/lib/utils";

type Kind = RevenueReport["period"];
const THIS_YEAR = new Date().getFullYear();
const YEARS = Array.from({ length: 5 }, (_, i) => THIS_YEAR - i);
const chartConfig = {
  net_revenue: { label: "Net revenue", color: "var(--chart-1)" },
  total_expenses: { label: "Expenses", color: "var(--chart-3)" },
} satisfies ChartConfig;

export default function ReportsPage() {
  const [kind, setKind] = useState<Kind>("monthly");
  const [year, setYear] = useState(THIS_YEAR);
  const query = `period=${kind}&year=${year}`;
  const report = useApi<RevenueReport>(`/admin/revenue/reports?${query}`);
  const r = report.data;

  return (
    <div className="space-y-6">
      <PageHeader title="Financial reports" subtitle="Profit and loss by month, quarter or year, in Bangladesh time. Amounts in BDT.">
        <Link href="/admin/billing/performance" className="inline-flex h-10 items-center gap-2 self-start rounded-xl border border-line px-4 text-sm font-medium hover:bg-muted-bg sm:self-auto">
          <FileBarChart className="size-4" aria-hidden /> Performance report
        </Link>
      </PageHeader>
      <AdminBillingNav />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <Tabs value={kind} onValueChange={(v) => setKind(v as Kind)} variant="segment">
          <TabsList aria-label="Report period">
            <TabsTrigger value="monthly">Monthly</TabsTrigger>
            <TabsTrigger value="quarterly">Quarterly</TabsTrigger>
            <TabsTrigger value="annual">Annual</TabsTrigger>
          </TabsList>
        </Tabs>
        <div className="flex items-center gap-2">
          <Select aria-label={kind === "annual" ? "Last year shown" : "Year"} value={year} onChange={(e) => setYear(Number(e.target.value))} className="h-9 w-28">
            {YEARS.map((y) => <option key={y} value={y}>{y}</option>)}
          </Select>
          <a
            href={`/api/admin/revenue/reports.csv?${query}`}
            className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-line bg-card px-3 text-sm font-medium text-ink transition-colors hover:bg-muted-bg focus-visible:outline-2 focus-visible:outline-brand-500"
          >
            <Download className="size-4" aria-hidden /> CSV
          </a>
        </div>
      </div>

      {report.error ? (
        <LoadError message={report.error.message} onRetry={report.reload} />
      ) : !r ? (
        <Spinner label="Building report…" />
      ) : (
        <>
          <section aria-label="Totals" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Total i={0} label="Net revenue" value={r.totals.net_revenue} note={`${taka(r.totals.gross_revenue)} gross${r.totals.institution_revenue ? ` (${taka(r.totals.institution_revenue)} institutions)` : ""}${r.totals.one_off_revenue ? ` (${taka(r.totals.one_off_revenue)} one-off sales)` : ""} · ${taka(r.totals.refunds)} refunded`} />
            <Total i={1} label="Expenses" value={r.totals.total_expenses} note={`${taka(r.totals.discounts)} given in coupon discounts`} />
            <Total i={2} label="Profit" value={r.totals.profit} note={r.totals.margin === null ? "No revenue yet" : `${r.totals.margin}% margin`} negative={r.totals.profit < 0} />
            <Total i={3} label="New paying students" value={r.totals.new_paying_students} note={`${r.totals.transactions} paid transactions`} plain />
          </section>

          <Card className="animate-enter shadow-card [animation-delay:280ms]">
            <CardHeader>
              <CardTitle as="h2">Revenue and expenses</CardTitle>
              <CardDescription>Net revenue (after refunds) against spending, per {kind === "monthly" ? "month" : kind === "quarterly" ? "quarter" : "year"}.</CardDescription>
            </CardHeader>
            <CardContent>
              <figure>
                <ChartContainer config={chartConfig} className="aspect-auto h-64 w-full" aria-hidden>
                  <BarChart data={r.rows} margin={{ left: -8, right: 8, top: 8 }}>
                    <CartesianGrid vertical={false} strokeDasharray="3 3" />
                    <XAxis dataKey="label" tickLine={false} axisLine={false} tickFormatter={(v: string) => (kind === "monthly" ? v.slice(0, 3) : v.split(" ")[0])} />
                    <YAxis tickLine={false} axisLine={false} width={56} tickFormatter={(v: number) => `৳${v.toLocaleString("en-IN")}`} />
                    <ChartTooltip content={<ChartTooltipContent formatter={(v, n) => `${chartConfig[n as keyof typeof chartConfig]?.label ?? n}: ${taka(Number(v))}`} />} />
                    <ChartLegend content={<ChartLegendContent />} />
                    <Bar dataKey="net_revenue" fill="var(--color-net_revenue)" radius={4} />
                    <Bar dataKey="total_expenses" fill="var(--color-total_expenses)" radius={4} />
                  </BarChart>
                </ChartContainer>
                <figcaption className="sr-only">
                  {r.rows.map((x) => `${x.label}: revenue ${x.net_revenue}, expenses ${x.total_expenses}`).join("; ")}
                </figcaption>
              </figure>
            </CardContent>
          </Card>

          <Card className="animate-enter shadow-card [animation-delay:350ms]">
            <CardHeader>
              <CardTitle as="h2">Profit and loss</CardTitle>
              <CardDescription>Refunds count in the period they happen. Expenses count on the day they were incurred.</CardDescription>
              <CardAction>
                <span className="text-xs text-muted">{r.rows[0]?.start} to {r.rows[r.rows.length - 1]?.end}</span>
              </CardAction>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Period</TableHead>
                    <TableHead className="text-right">Gross</TableHead>
                    <TableHead className="hidden text-right lg:table-cell">of which institutions</TableHead>
                    <TableHead className="hidden text-right lg:table-cell">of which one-off</TableHead>
                    <TableHead className="text-right">Refunds</TableHead>
                    <TableHead className="text-right">Net</TableHead>
                    {EXPENSE_CATEGORIES.map((c) => (
                      <TableHead key={c.value} className="hidden text-right xl:table-cell">{c.label}</TableHead>
                    ))}
                    <TableHead className="text-right">Expenses</TableHead>
                    <TableHead className="text-right">Profit</TableHead>
                    <TableHead className="hidden text-right sm:table-cell">Margin</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {r.rows.map((x) => (
                    <TableRow key={x.label}>
                      <TableCell className="font-medium text-ink">{x.label}</TableCell>
                      <TableCell className="text-right tabular-nums">{taka(x.gross_revenue)}</TableCell>
                      <TableCell className="hidden text-right tabular-nums text-muted lg:table-cell">{x.institution_revenue ? taka(x.institution_revenue) : "—"}</TableCell>
                      <TableCell className="hidden text-right tabular-nums text-muted lg:table-cell">{x.one_off_revenue ? taka(x.one_off_revenue) : "—"}</TableCell>
                      <TableCell className="text-right tabular-nums text-muted">{x.refunds ? `−${taka(x.refunds)}` : "—"}</TableCell>
                      <TableCell className="text-right tabular-nums">{taka(x.net_revenue)}</TableCell>
                      {EXPENSE_CATEGORIES.map((c) => (
                        <TableCell key={c.value} className="hidden text-right tabular-nums text-muted xl:table-cell">{x.expenses[c.value] ? taka(x.expenses[c.value]) : "—"}</TableCell>
                      ))}
                      <TableCell className="text-right tabular-nums">{taka(x.total_expenses)}</TableCell>
                      <TableCell className={cn("text-right font-medium tabular-nums", x.profit < 0 ? "text-danger" : "text-ink")}>{taka(x.profit)}</TableCell>
                      <TableCell className="hidden text-right tabular-nums text-muted sm:table-cell">{x.margin === null ? "—" : `${x.margin}%`}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
                <TableFooter>
                  <TableRow>
                    <TableCell className="font-semibold">Total</TableCell>
                    <TableCell className="text-right tabular-nums">{taka(r.totals.gross_revenue)}</TableCell>
                    <TableCell className="hidden text-right tabular-nums lg:table-cell">{taka(r.totals.institution_revenue)}</TableCell>
                    <TableCell className="hidden text-right tabular-nums lg:table-cell">{taka(r.totals.one_off_revenue)}</TableCell>
                    <TableCell className="text-right tabular-nums">{r.totals.refunds ? `−${taka(r.totals.refunds)}` : "—"}</TableCell>
                    <TableCell className="text-right tabular-nums">{taka(r.totals.net_revenue)}</TableCell>
                    {EXPENSE_CATEGORIES.map((c) => (
                      <TableCell key={c.value} className="hidden text-right tabular-nums xl:table-cell">{taka(r.totals.expenses[c.value])}</TableCell>
                    ))}
                    <TableCell className="text-right tabular-nums">{taka(r.totals.total_expenses)}</TableCell>
                    <TableCell className={cn("text-right font-semibold tabular-nums", r.totals.profit < 0 && "text-danger")}>{taka(r.totals.profit)}</TableCell>
                    <TableCell className="hidden text-right tabular-nums sm:table-cell">{r.totals.margin === null ? "—" : `${r.totals.margin}%`}</TableCell>
                  </TableRow>
                </TableFooter>
              </Table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

function Total({ i, label, value, note, negative, plain }: { i: number; label: string; value: number; note: string; negative?: boolean; plain?: boolean }) {
  return (
    <Card size="compact" className="animate-enter gap-2 shadow-card" style={{ animationDelay: `${i * 70}ms` }}>
      <CardContent className="text-[13px] font-medium text-muted">{label}</CardContent>
      <CardContent>
        <p className={cn("text-3xl font-semibold tracking-tight", negative ? "text-danger" : "text-ink")}>
          {!plain && <span className="mr-0.5 text-2xl text-muted">{negative ? "−৳" : "৳"}</span>}
          <Digits value={Math.abs(value)} delay={300 + i * 70} />
        </p>
        <p className="mt-1 text-xs text-muted">{note}</p>
      </CardContent>
    </Card>
  );
}
