/** Every checkout the student started (the backend returns the latest 50). A paid one opens its invoice. */
import { FlatList, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { PAYMENT_LABEL, periodLabel, taka } from "@/components/billing/billing";
import { useBillingMe } from "@/components/billing/hooks";
import { TestBadge } from "@/components/billing/parts";
import { go } from "@/components/home/navigation";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { Badge, EmptyState, ErrorState, Icon } from "@/components/ui";
import { formatDay, type Payment } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Pressable, Text, View } from "@/tw";

export default function PaymentsScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const me = useBillingMe();
  const { refreshing, onRefresh } = usePullRefresh(me.refetch);
  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Payments and invoices" }} />
      {me.data ? (
        <FlatList
          data={me.data.payments}
          keyExtractor={(p) => p.id}
          renderItem={({ item }) => <Row p={item} />}
          ListHeaderComponent={me.data.payments.length ? <TestBadge show={me.data.test_mode} /> : undefined}
          ListEmptyComponent={<EmptyState icon="receipt-outline" title="No payments yet" body="Your payments and invoices will show here." />}
          contentContainerStyle={{ padding: 16, gap: 12, paddingBottom: insets.bottom + 24 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
        />
      ) : me.error ? (
        <ErrorState error={me.error} onRetry={() => me.refetch()} />
      ) : (
        <View className="gap-3 p-4" accessibilityLabel="Loading payments" accessibilityState={{ busy: true }}>
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-20 w-full rounded-2xl" />
          ))}
        </View>
      )}
    </View>
  );
}

function Row({ p }: { p: Payment }) {
  const { label, tone } = PAYMENT_LABEL[p.status];
  // An unfinished checkout opens again; a paid or refunded one opens its invoice.
  const route = p.invoice_id ? `/billing/invoice/${p.invoice_id}` : p.status === "initiated" && p.provider === "test" ? `/billing/checkout/${p.tran_id}` : null;
  return (
    <Pressable
      disabled={!route}
      onPress={() => route && go(route)}
      accessibilityRole={route ? "button" : undefined}
      accessibilityLabel={`${p.plan_name}, ${taka(p.amount)}, ${label}, ${formatDay(p.created_at)}`}
      accessibilityHint={p.invoice_id ? "Opens the invoice" : route ? "Opens the checkout" : undefined}
      className="flex-row items-center gap-3 rounded-2xl bg-card p-4 active:opacity-80"
    >
      <View className="flex-1 gap-1">
        <Text className="type-body font-semibold text-ink">{p.plan_name}</Text>
        <Text className="type-callout text-muted">{`${formatDay(p.created_at)} · ${periodLabel(p.billing_cycle)}`}</Text>
      </View>
      <View className="items-end gap-1">
        <Text className="type-body font-semibold text-ink">{taka(p.amount)}</Text>
        <Badge tone={tone}>{label}</Badge>
      </View>
      {route ? <Icon name="chevron-forward" size={18} /> : null}
    </Pressable>
  );
}
