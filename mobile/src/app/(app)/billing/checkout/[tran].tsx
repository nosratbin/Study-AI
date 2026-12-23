/**
 * The built-in test checkout. It stands in for a real gateway: the student picks an outcome and the backend records it
 * the way a gateway confirmation would be. No money moves, and the screen says so.
 */
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { router, Stack, useLocalSearchParams } from "expo-router";
import { ScrollView, Text, View } from "@/tw";
import { periodLabel, taka } from "@/components/billing/billing";
import { useCompleteTest, usePayment } from "@/components/billing/hooks";
import { Line, TestBadge } from "@/components/billing/parts";
import { celebrate, Skeleton } from "@/components/motion";
import { Button, ErrorState, FormError, Icon } from "@/components/ui";
import type { Payment } from "@/lib/types";
import { useColors } from "@/theme/colors";

export default function CheckoutScreen() {
  const { tran } = useLocalSearchParams<{ tran: string }>();
  const payment = usePayment(tran);
  const p = payment.data;
  return (
    <>
      <Stack.Screen options={{ title: "Test checkout" }} />
      {p ? (
        p.status === "initiated" ? <Pay p={p} /> : <Result p={p} />
      ) : payment.error ? (
        <View className="flex-1 bg-surface p-4">
          <ErrorState error={payment.error} onRetry={() => payment.refetch()} />
        </View>
      ) : (
        <View className="flex-1 bg-surface px-4 pt-2" accessibilityLabel="Opening checkout" accessibilityState={{ busy: true }}>
          <Skeleton className="h-56 w-full rounded-2xl" />
        </View>
      )}
    </>
  );
}

function Pay({ p }: { p: Payment }) {
  const insets = useSafeAreaInsets();
  const complete = useCompleteTest(p.tran_id);
  const busy = complete.isPending ? complete.variables : null;
  const finish = (outcome: "paid" | "failed" | "canceled") => complete.mutate(outcome, { onSuccess: () => outcome === "paid" && celebrate() });
  return (
    <View className="flex-1 bg-surface">
      <ScrollView className="flex-1" contentContainerClassName="gap-6 px-4 pb-8 pt-2">
        <View className="gap-4 rounded-2xl bg-card p-4">
          <TestBadge show />
          <View className="gap-1">
            <Text className="type-label text-muted">Amount</Text>
            <Text className="type-display text-ink">{taka(p.amount)}</Text>
          </View>
          <View className="gap-2">
            <Line label="Item" value={p.plan_name} />
            <Line label="Period" value={periodLabel(p.billing_cycle)} />
            {p.discount_amount > 0 ? <Line label={`Coupon ${p.coupon_code ?? ""}`.trim()} value={`−${taka(p.discount_amount)}`} tone="success" /> : null}
            <Line label="Reference" value={p.tran_id} />
          </View>
        </View>
        <Text className="type-callout text-muted">This is a test. Nothing is charged and no card or wallet is asked for. Choose what should happen.</Text>
      </ScrollView>
      <View className="gap-3 bg-card px-4 pt-3" style={{ paddingBottom: insets.bottom + 12 }}>
        <FormError message={complete.error?.message} />
        <Button size="lg" icon="lock-closed" loading={busy === "paid"} disabled={!!busy} onPress={() => finish("paid")}>
          {`Pay ${taka(p.amount)} (test)`}
        </Button>
        <View className="flex-row gap-3">
          <Button variant="secondary" className="flex-1" loading={busy === "failed"} disabled={!!busy} onPress={() => finish("failed")}>
            Simulate failure
          </Button>
          <Button variant="secondary" className="flex-1" loading={busy === "canceled"} disabled={!!busy} onPress={() => finish("canceled")}>
            Cancel
          </Button>
        </View>
      </View>
    </View>
  );
}

const CLOSED: Record<Exclude<Payment["status"], "initiated" | "paid">, string> = {
  failed: "The payment didn't go through",
  canceled: "You cancelled the payment",
  refunded: "This payment was refunded",
};

function Result({ p }: { p: Payment }) {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const paid = p.status === "paid";
  return (
    <View className="flex-1 bg-surface">
      <ScrollView className="flex-1" contentContainerClassName="grow items-center justify-center gap-3 px-6 py-12">
        <View className={`h-16 w-16 items-center justify-center rounded-full ${paid ? "bg-success-50" : "bg-muted-bg"}`}>
          <Icon name={paid ? "checkmark" : "close"} size={32} color={paid ? c.success : c.ink} />
        </View>
        <Text className="type-title text-center text-ink" accessibilityRole="header" accessibilityLiveRegion="polite">
          {p.status === "paid" ? `You're on ${p.plan_name}` : p.status === "initiated" ? "" : CLOSED[p.status]}
        </Text>
        <Text className="type-body text-center text-muted">
          {paid ? `Test payment of ${taka(p.amount)} recorded. No money was charged.` : "No money was charged."}
        </Text>
      </ScrollView>
      <View className="gap-3 px-4 pt-3" style={{ paddingBottom: insets.bottom + 12 }}>
        <Button size="lg" onPress={() => router.dismissTo("/billing")}>
          {paid ? "Done" : "Back to plans"}
        </Button>
        {p.invoice_id ? (
          <Button variant="secondary" size="lg" onPress={() => router.replace({ pathname: "/billing/invoice/[id]", params: { id: p.invoice_id! } })}>
            View invoice
          </Button>
        ) : null}
      </View>
    </View>
  );
}
