"use client";

import { useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { CreditCard, Lock, ShieldCheck, Smartphone, Wallet } from "lucide-react";
import { Alert, Button, ButtonLink, LoadError, Logo, Spinner } from "@/components/ui";
import { StatefulButton, type ButtonState } from "@/components/beui/button/stateful";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/beui/card";
import { taka, TestModeBadge } from "@/components/billing/plan-cards";
import { Digits } from "@/components/obsidian/digits";
import { api, ApiError } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import type { Payment } from "@/lib/types";
import { cn } from "@/lib/utils";

const METHODS = [
  { id: "bkash", label: "bKash", icon: Smartphone },
  { id: "nagad", label: "Nagad", icon: Wallet },
  { id: "card", label: "Card", icon: CreditCard },
] as const;

/**
 * The built-in test gateway. It stands in for a real gateway so the whole purchase flow can be tried without money:
 * the student picks an outcome and the API records it exactly like a gateway confirmation.
 */
export default function TestCheckoutPage() {
  const { tran } = useParams<{ tran: string }>();
  const router = useRouter();
  const payment = useApi<Payment>(`/payments/${encodeURIComponent(tran)}`);
  const [method, setMethod] = useState<(typeof METHODS)[number]["id"]>("bkash");
  const [state, setState] = useState<ButtonState>("idle");
  const [other, setOther] = useState<"failed" | "canceled" | null>(null);
  const [error, setError] = useState<string | null>(null);

  if (payment.error) return <LoadError message={payment.error.message} onRetry={payment.reload} />;
  if (!payment.data) return <Spinner label="Opening checkout…" />;
  const p = payment.data;
  // An academy purchase returns to its academy; everything else to billing, which shows the payment's outcome.
  const academy = p.product_slug?.startsWith("academy-") ? p.product_slug.slice("academy-".length) : null;
  const back = academy ? `/academies/${academy}` : `/billing?payment=${encodeURIComponent(p.tran_id)}`;

  async function complete(outcome: "paid" | "failed" | "canceled") {
    setError(null);
    if (outcome === "paid") setState("loading");
    else setOther(outcome);
    try {
      await api(`/payments/${encodeURIComponent(p.tran_id)}/test-complete`, { method: "POST", body: { outcome } });
      if (outcome === "paid") setState("success");
      setTimeout(() => router.replace(back), outcome === "paid" ? 600 : 0);
    } catch (e) {
      setState(outcome === "paid" ? "error" : "idle");
      setOther(null);
      setError(e instanceof ApiError ? e.message : "Could not complete the payment.");
    }
  }

  if (p.status !== "initiated")
    return (
      <div className="mx-auto max-w-md space-y-4">
        <Alert tone={p.status === "paid" ? "success" : "info"}>This payment is already {p.status === "paid" ? "paid" : "closed"}.</Alert>
        <ButtonLink href={back} variant="secondary">{academy ? "Back to the academy" : "Back to billing"}</ButtonLink>
      </div>
    );

  return (
    <div className="mx-auto max-w-md py-4">
      <Card className="animate-enter shadow-card">
        <CardHeader>
          <div className="flex items-center justify-between gap-3">
            <Logo className="h-7" />
            <TestModeBadge />
          </div>
          <CardDescription className="pt-2">Test checkout · {p.tran_id}</CardDescription>
          <CardTitle as="h2" className="text-lg">{p.plan_name}{p.billing_cycle ? ` · ${p.billing_cycle === "yearly" ? "1 year" : "1 month"}` : " · one-off"}</CardTitle>
        </CardHeader>

        <CardContent className="space-y-5">
          <div className="rounded-xl border border-line bg-muted-bg/60 p-4">
            <p className="text-xs font-medium uppercase tracking-wider text-muted">Amount</p>
            <Digits value={p.amount} delay={250} className="mt-1 text-4xl font-semibold tracking-tight text-ink" />
            <span className="ml-1 text-sm text-muted">BDT</span>
          </div>

          <fieldset>
            <legend className="mb-2 text-sm font-medium">Pay with</legend>
            <div className="grid grid-cols-3 gap-2" role="radiogroup">
              {METHODS.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  type="button"
                  role="radio"
                  aria-checked={method === id}
                  onClick={() => setMethod(id)}
                  className={cn(
                    "flex flex-col items-center gap-1.5 rounded-xl border p-3 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-brand-500",
                    method === id ? "border-brand-500 bg-brand-50 text-brand-700" : "border-line bg-card hover:border-brand-200",
                  )}
                >
                  <Icon className="size-5" aria-hidden />
                  {label}
                </button>
              ))}
            </div>
          </fieldset>

          <p className="flex items-start gap-2 text-xs text-muted">
            <ShieldCheck className="mt-0.5 size-4 shrink-0 text-success" aria-hidden />
            This is the IccheGhuri test gateway. No money moves and nothing is charged. Choose what should happen to try each case.
          </p>
          {error && <Alert>{error}</Alert>}
        </CardContent>

        <CardFooter className="flex-col items-stretch gap-2">
          <StatefulButton
            size="lg"
            state={state}
            disabled={!!other}
            onClick={() => complete("paid")}
            loadingText="Processing"
            successText="Paid"
            icon={<Lock className="size-4" aria-hidden />}
          >
            Pay {taka(p.amount)}
          </StatefulButton>
          <div className="grid grid-cols-2 gap-2">
            <Button variant="secondary" size="sm" loading={other === "failed"} disabled={state !== "idle" || !!other} onClick={() => complete("failed")}>
              Simulate failure
            </Button>
            <Button variant="ghost" size="sm" loading={other === "canceled"} disabled={state !== "idle" || !!other} onClick={() => complete("canceled")}>
              Cancel
            </Button>
          </div>
        </CardFooter>
      </Card>
    </div>
  );
}
