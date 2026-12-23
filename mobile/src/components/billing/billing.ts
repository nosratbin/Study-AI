/** Pure helpers for the billing screens. */
import type { BillingCycle, BillingMe, PaymentStatus, Plan } from "@/lib/types";

export const taka = (n: number) => `৳${n.toLocaleString("en-IN")}`;

export const PAYMENT_LABEL: Record<PaymentStatus, { label: string; tone: "success" | "danger" | "neutral" | "brand" }> = {
  paid: { label: "Paid", tone: "success" },
  initiated: { label: "Pending", tone: "brand" },
  failed: { label: "Failed", tone: "danger" },
  canceled: { label: "Cancelled", tone: "neutral" },
  refunded: { label: "Refunded", tone: "neutral" },
};

export const listPrice = (p: Plan, cycle: BillingCycle) => (cycle === "yearly" ? p.price_yearly : p.price_monthly);

/** Plans a student can pay for in the app: not Free, not "contact us", and priced for this period. */
export const buyablePlans = (plans: Plan[], cycle: BillingCycle) => plans.filter((p) => p.slug !== "free" && !p.contact_sales && listPrice(p, cycle) > 0);

/** The largest yearly saving against twelve months, in whole percent. */
export function yearlySaving(plans: Plan[]): number {
  return Math.max(0, ...plans.map((p) => (p.price_monthly && p.price_yearly ? Math.round((1 - p.price_yearly / (p.price_monthly * 12)) * 100) : 0)));
}

export function periodLabel(cycle: BillingCycle | null): string {
  return cycle === "yearly" ? "1 year" : cycle === "monthly" ? "1 month" : "one-off";
}

/** Verb for the main button: renewing extends the current plan, switching replaces it today. */
export function buyVerb(me: BillingMe, plan: Plan): string {
  const current = me.plan?.slug;
  if (!me.subscription) return `Get ${plan.name}`;
  return current === plan.slug ? "Renew" : `Switch to ${plan.name}`;
}
