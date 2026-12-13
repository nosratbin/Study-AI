"use client";

import { Area, Bar, BarChart, CartesianGrid, ComposedChart, Line, ReferenceLine, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartLegend, ChartLegendContent, ChartTooltip, ChartTooltipContent, type ChartConfig } from "@/components/vengeance/chart";
import { taka } from "@/components/billing/plan-cards";
import type { Forecast, MovementMonth } from "@/lib/types";

const short = (n: number) => (Math.abs(n) >= 1000 ? `${Math.round(n / 100) / 10}k` : String(Math.round(n)));

/** Actual monthly revenue (bars) then the forecast (line) with its likely range (band). */
export function ForecastChart({ data }: { data: Forecast }) {
  const config = {
    actual: { label: "Revenue", color: "var(--chart-1)" },
    forecast: { label: "Forecast", color: "var(--chart-3)" },
    band: { label: "Likely range", color: "var(--chart-3)" },
    expenses: { label: "Expenses", color: "var(--chart-4)" },
  } satisfies ChartConfig;
  const past = data.history.slice(-6);
  const rows = [
    ...past.map((h, i) => ({
      name: h.label.replace(/ \d{4}$/, (y) => (i === 0 ? y : "")).trim() + (h.partial ? "*" : ""),
      actual: h.revenue,
      expenses: h.expenses,
      // join the forecast line to the last month
      forecast: i === past.length - 1 ? h.revenue : undefined,
    })),
    ...data.forecast.map((f) => ({ name: f.label.replace(/ \d{4}$/, ""), forecast: f.revenue, band: [f.revenue_low, f.revenue_high], expenses: f.expenses })),
  ];
  return (
    <figure>
      <ChartContainer config={config} className="aspect-auto h-64 w-full" aria-hidden>
        <ComposedChart data={rows} margin={{ left: -8, right: 8, top: 8 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="name" tickLine={false} axisLine={false} interval={0} fontSize={11} />
          <YAxis tickLine={false} axisLine={false} width={44} tickFormatter={short} />
          <ChartTooltip content={<ChartTooltipContent formatter={(v, n) => `${config[n as keyof typeof config]?.label ?? n}: ${Array.isArray(v) ? `${taka(Number(v[0]))} – ${taka(Number(v[1]))}` : taka(Number(v))}`} />} />
          <ChartLegend content={<ChartLegendContent />} />
          <Area dataKey="band" stroke="none" fill="var(--color-band)" fillOpacity={0.15} isAnimationActive={false} />
          <Bar dataKey="actual" fill="var(--color-actual)" radius={[6, 6, 0, 0]} barSize={22} />
          <Line dataKey="expenses" stroke="var(--color-expenses)" strokeWidth={1.5} strokeDasharray="4 4" dot={false} />
          <Line dataKey="forecast" stroke="var(--color-forecast)" strokeWidth={2} dot={{ r: 3 }} connectNulls />
        </ComposedChart>
      </ChartContainer>
      <figcaption className="sr-only">
        Revenue for the last {past.length} months, then a forecast of {data.forecast.map((f) => `${f.label} ${taka(f.revenue)}`).join(", ")}.
      </figcaption>
    </figure>
  );
}

/** Subscribers gained (up) and lost (down) each month. */
export function MovementChart({ months }: { months: MovementMonth[] }) {
  const config = {
    gained: { label: "New & back", color: "var(--chart-1)" },
    upgrades: { label: "Upgrades", color: "var(--chart-2)" },
    churned: { label: "Churned", color: "var(--color-danger)" },
  } satisfies ChartConfig;
  const rows = months.map((m) => ({ name: m.label.split(" ")[0] + (m.partial ? "*" : ""), gained: m.new + m.reactivated, upgrades: m.upgrades, churned: -m.churned }));
  return (
    <figure>
      <ChartContainer config={config} className="aspect-auto h-56 w-full" aria-hidden>
        <BarChart data={rows} stackOffset="sign" margin={{ left: -24, right: 8, top: 8 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="name" tickLine={false} axisLine={false} interval={0} fontSize={11} />
          <YAxis allowDecimals={false} tickLine={false} axisLine={false} width={40} />
          <ReferenceLine y={0} stroke="var(--color-line, #e2e8f0)" />
          <ChartTooltip content={<ChartTooltipContent formatter={(v, n) => `${config[n as keyof typeof config]?.label ?? n}: ${Math.abs(Number(v))}`} />} />
          <ChartLegend content={<ChartLegendContent />} />
          <Bar dataKey="gained" stackId="s" fill="var(--color-gained)" radius={[4, 4, 0, 0]} barSize={18} />
          <Bar dataKey="upgrades" stackId="s" fill="var(--color-upgrades)" barSize={18} />
          <Bar dataKey="churned" stackId="s" fill="var(--color-churned)" radius={[0, 0, 4, 4]} barSize={18} />
        </BarChart>
      </ChartContainer>
      <figcaption className="sr-only">
        {months.map((m) => `${m.label}: ${m.new + m.reactivated} gained, ${m.upgrades} upgraded, ${m.churned} churned`).join("; ")}.
      </figcaption>
    </figure>
  );
}

/** Daily AI tokens (bars) and replies (line). */
export function UsageChart({ daily }: { daily: { day: string; messages: number; tokens: number }[] }) {
  const config = {
    tokens: { label: "Tokens", color: "var(--chart-1)" },
    messages: { label: "Replies", color: "var(--chart-2)" },
  } satisfies ChartConfig;
  const fmt = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "Asia/Dhaka" });
  const rows = daily.map((d) => ({ ...d, name: fmt.format(new Date(`${d.day}T12:00:00+06:00`)) }));
  return (
    <figure>
      <ChartContainer config={config} className="aspect-auto h-56 w-full" aria-hidden>
        <ComposedChart data={rows} margin={{ left: -8, right: 0, top: 8 }}>
          <CartesianGrid vertical={false} strokeDasharray="3 3" />
          <XAxis dataKey="name" tickLine={false} axisLine={false} minTickGap={24} fontSize={11} />
          <YAxis yAxisId="t" tickLine={false} axisLine={false} width={44} tickFormatter={short} />
          <YAxis yAxisId="m" orientation="right" allowDecimals={false} tickLine={false} axisLine={false} width={32} />
          <ChartTooltip content={<ChartTooltipContent />} />
          <ChartLegend content={<ChartLegendContent />} />
          <Bar yAxisId="t" dataKey="tokens" fill="var(--color-tokens)" radius={[4, 4, 0, 0]} />
          <Line yAxisId="m" dataKey="messages" stroke="var(--color-messages)" strokeWidth={2} dot={false} />
        </ComposedChart>
      </ChartContainer>
      <figcaption className="sr-only">
        {daily.reduce((s, d) => s + d.tokens, 0)} tokens over {daily.reduce((s, d) => s + d.messages, 0)} replies in {daily.length} days.
      </figcaption>
    </figure>
  );
}
