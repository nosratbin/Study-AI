"use client";

import { useParams } from "next/navigation";
import { ArrowLeft, Printer } from "lucide-react";
import Link from "next/link";
import { Button, LoadError, Logo, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/beui/card";
import { dateFmt, taka } from "@/components/billing/plan-cards";
import { useApi } from "@/lib/use-api";
import type { Invoice } from "@/lib/types";

/** A printable invoice. `print:` utilities drop the app chrome-only bits when printed or saved as PDF. */
export default function InvoicePage() {
  const { id } = useParams<{ id: string }>();
  const inv = useApi<Invoice>(`/billing/invoices/${encodeURIComponent(id)}`);
  if (inv.error) return <LoadError message={inv.error.message} onRetry={inv.reload} />;
  if (!inv.data) return <Spinner label="Loading invoice…" />;
  const d = inv.data;
  const fmt = (s: string) => dateFmt.format(new Date(s));

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between print:hidden">
        <Link href="/billing" className="inline-flex items-center gap-1 text-sm font-medium text-muted hover:text-ink">
          <ArrowLeft className="size-4" aria-hidden /> Billing
        </Link>
        <Button variant="secondary" size="sm" onClick={() => window.print()}>
          <Printer className="size-4" aria-hidden /> Print or save PDF
        </Button>
      </div>

      <Card className="animate-enter shadow-card print:border-0 print:shadow-none">
        <CardHeader>
          <div className="flex items-start justify-between gap-4">
            <Logo className="h-8" />
            <div className="text-right">
              <p className="text-xs font-medium uppercase tracking-wider text-muted">Invoice</p>
              <h1 className="font-semibold tabular-nums">{d.number}</h1>
              <p className="text-sm text-muted">Issued {fmt(d.issued_at)}</p>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-muted">Billed to</p>
              <p className="mt-1 font-medium">{d.billed_name}</p>
              <p className="text-muted">{d.billed_email}</p>
            </div>
            <div className="sm:text-right">
              <p className="text-xs font-medium uppercase tracking-wider text-muted">Payment</p>
              <p className="mt-1 font-medium tabular-nums">{d.tran_id}</p>
              <p className="text-muted">{d.method ?? (d.provider === "test" ? "Test gateway" : "SSLCommerz")}</p>
            </div>
          </div>

          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-muted">
                <th className="py-2 font-medium">Description</th>
                <th className="py-2 text-right font-medium">Amount</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-line">
                <td className="py-3">
                  <p className="font-medium">IccheGhuri {d.plan_name}{d.billing_cycle ? ` · ${d.billing_cycle === "yearly" ? "1 year" : "1 month"}` : " · one-off"}</p>
                  <p className="text-muted">{d.billing_cycle ? `${fmt(d.period_start)} to ${fmt(d.period_end)}` : `Bought ${fmt(d.period_start)}`}</p>
                </td>
                <td className="py-3 text-right tabular-nums">{taka(d.list_amount)}</td>
              </tr>
              {d.discount_amount > 0 && (
                <tr className="border-b border-line">
                  <td className="py-3 text-success">Coupon {d.coupon_code}</td>
                  <td className="py-3 text-right tabular-nums text-success">−{taka(d.discount_amount)}</td>
                </tr>
              )}
            </tbody>
            <tfoot>
              <tr>
                <td className="pt-3 text-right font-semibold">Total paid</td>
                <td className="pt-3 text-right text-lg font-semibold tabular-nums">{taka(d.amount)} {d.currency}</td>
              </tr>
            </tfoot>
          </table>
        </CardContent>

        <CardFooter className="justify-between gap-3">
          {d.status === "refunded" ? (
            <AnimatedBadge status="warning" size="sm">Refunded{d.refunded_at ? ` on ${fmt(d.refunded_at)}` : ""}</AnimatedBadge>
          ) : (
            <AnimatedBadge status="success" size="sm">Paid</AnimatedBadge>
          )}
          {d.note && <p className="text-xs text-muted">{d.note}</p>}
        </CardFooter>
      </Card>
    </div>
  );
}
