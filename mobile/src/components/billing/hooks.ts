/** Billing queries and mutations (students only). Prices, coupons and who may buy are all decided by the backend. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";
import { useApiQuery } from "@/lib/query";
import type { BillingCycle, BillingMe, Checkout, Invoice, Payment, Plan, Quote, Subscription } from "@/lib/types";

export const billingKeys = {
  all: ["billing"] as const,
  me: ["billing", "me"] as const,
  plans: ["billing", "plans"] as const,
  payment: (tran: string) => ["billing", "payment", tran] as const,
  invoice: (id: string) => ["billing", "invoice", id] as const,
};

export const useBillingMe = () => useApiQuery<BillingMe>(billingKeys.me, "/billing/me");
export const usePlans = () => useApiQuery<Plan[]>(billingKeys.plans, "/plans");
export const usePayment = (tran: string) => useApiQuery<Payment>(billingKeys.payment(tran), tran ? `/payments/${encodeURIComponent(tran)}` : null);
export const useInvoice = (id: string) => useApiQuery<Invoice>(billingKeys.invoice(id), id ? `/billing/invoices/${encodeURIComponent(id)}` : null);

/** The price of one plan with a coupon. Never cached: a coupon can run out. */
export function useQuote(plan: string | undefined, cycle: BillingCycle, coupon: string | null) {
  return useQuery<Quote, ApiError>({
    queryKey: ["billing", "quote", plan, cycle, coupon],
    queryFn: ({ signal }) => api<Quote>("/billing/quote", { method: "POST", body: { plan_slug: plan, billing_cycle: cycle, coupon_code: coupon }, signal }),
    enabled: !!plan && !!coupon,
    staleTime: 0,
    gcTime: 0,
  });
}

export function useStartCheckout() {
  const qc = useQueryClient();
  return useMutation<Checkout, ApiError, { plan_slug: string; billing_cycle: BillingCycle; coupon_code: string | null }>({
    mutationFn: async (body) => {
      const checkout = await api<Checkout>("/subscriptions", { method: "POST", body });
      // This version only has the test checkout; a real gateway needs an app update.
      if (checkout.provider !== "test") throw new ApiError(0, "update_required", "Update the app to pay with this method.");
      return checkout;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: billingKeys.me }),
  });
}

/** Finish a test checkout. A new plan changes limits and locked features everywhere, so every query is refreshed. */
export function useCompleteTest(tran: string) {
  const qc = useQueryClient();
  return useMutation<Payment, ApiError, "paid" | "failed" | "canceled">({
    mutationFn: (outcome) => api<Payment>(`/payments/${encodeURIComponent(tran)}/test-complete`, { method: "POST", body: { outcome } }),
    onSuccess: (p) => {
      qc.setQueryData(billingKeys.payment(tran), p);
      void qc.invalidateQueries({ predicate: (q) => q.queryKey[1] !== "payment" });
    },
    // The request may have gone through before the connection dropped: show the real state.
    onError: () => void qc.invalidateQueries({ queryKey: billingKeys.payment(tran) }),
  });
}

export function useSetCancel() {
  const qc = useQueryClient();
  return useMutation<Subscription, ApiError, boolean>({
    mutationFn: (cancel) => api<Subscription>(`/subscriptions/${cancel ? "cancel" : "resume"}`, { method: "POST" }),
    onSettled: () => qc.invalidateQueries({ queryKey: billingKeys.me }),
  });
}
