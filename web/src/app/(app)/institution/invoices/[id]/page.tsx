"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Printer } from "lucide-react";
import { Button, LoadError, Logo, Spinner } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { useAuth } from "@/lib/auth";
import { Card, CardContent, CardFooter, CardHeader } from "@/components/beui/card";
import { dateFmt, taka } from "@/components/billing/plan-cards";
import { day, methodLabel } from "@/components/institutions/shared";
import { useApi } from "@/lib/use-api";
import type { LicenseInvoice } from "@/lib/types";

/** A printable licence invoice, for the institution's admins and IccheGhuri admins. */
export default function LicenseInvoicePage() {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const inv = useApi<LicenseInvoice>(`/institution/licenses/${encodeURIComponent(id)}/invoice`);
  if (inv.error) return <LoadError message={inv.error.message} onRetry={inv.reload} />;
  if (!inv.data) return <Spinner label="Loading invoice…" />;
  const { license: l, institution: i } = inv.data;
  const back = user?.role === "admin" ? { href: `/admin/institutions/${i.id}`, label: i.name } : { href: "/institution", label: "Institution portal" };
  const perSeat = l.seats ? l.amount / l.seats : 0;

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-center justify-between print:hidden">
        <Link href={back.href} className="inline-flex items-center gap-1 text-sm font-medium text-muted hover:text-ink">
          <ArrowLeft className="size-4" aria-hidden /> {back.label}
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
              <h1 className="font-semibold tabular-nums">{l.invoice_number}</h1>
              {l.paid_at && <p className="text-sm text-muted">Issued {dateFmt.format(new Date(l.paid_at))}</p>}
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-muted">Billed to</p>
              <p className="mt-1 font-medium">{i.name}</p>
              {inv.data.billed_to && inv.data.billed_to !== i.name && <p className="text-muted">Attn: {inv.data.billed_to}</p>}
              {inv.data.billed_email && <p className="text-muted">{inv.data.billed_email}</p>}
              {i.district && <p className="text-muted">{i.district}</p>}
            </div>
            <div className="sm:text-right">
              <p className="text-xs font-medium uppercase tracking-wider text-muted">Payment</p>
              <p className="mt-1 font-medium">{methodLabel(l.payment_method)}</p>
              {l.payment_ref && <p className="text-muted tabular-nums">Ref {l.payment_ref}</p>}
              {l.contract_ref && <p className="text-muted">Contract {l.contract_ref}</p>}
            </div>
          </div>

          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-muted">
                <th className="py-2 font-medium">Description</th>
                <th className="py-2 text-right font-medium">Qty</th>
                <th className="py-2 text-right font-medium">Amount</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-line">
                <td className="py-3">
                  <p className="font-medium">IccheGhuri institutional licence · {l.plan_name}</p>
                  <p className="text-muted">{day(l.starts_on)} to {day(l.ends_on)}{perSeat ? ` · ${taka(Math.round(perSeat))} a seat` : ""}</p>
                </td>
                <td className="py-3 text-right tabular-nums">{l.seats} seats</td>
                <td className="py-3 text-right tabular-nums">{taka(l.amount)}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr>
                <td colSpan={2} className="pt-3 text-right font-semibold">Total paid</td>
                <td className="pt-3 text-right text-lg font-semibold tabular-nums">{taka(l.amount)} {l.currency}</td>
              </tr>
            </tfoot>
          </table>
        </CardContent>

        <CardFooter className="justify-between gap-3">
          <AnimatedBadge status="success" size="sm">Paid</AnimatedBadge>
          {l.payment_method === "test" && <p className="text-xs text-muted">Test payment: no money was taken.</p>}
        </CardFooter>
      </Card>
    </div>
  );
}
