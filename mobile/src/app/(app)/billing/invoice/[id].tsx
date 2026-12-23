/** One invoice. Printing and PDF stay on the web. */
import { RefreshControl } from "react-native";
import { Stack, useLocalSearchParams } from "expo-router";
import { periodLabel, taka } from "@/components/billing/billing";
import { useInvoice } from "@/components/billing/hooks";
import { Line, TestBadge } from "@/components/billing/parts";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { Badge, Divider, ErrorState } from "@/components/ui";
import { formatDay } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { ScrollView, Text, View } from "@/tw";

export default function InvoiceScreen() {
  const c = useColors();
  const { id } = useLocalSearchParams<{ id: string }>();
  const invoice = useInvoice(id);
  const { refreshing, onRefresh } = usePullRefresh(invoice.refetch);
  const d = invoice.data;
  return (
    <ScrollView
      className="flex-1 bg-surface"
      contentContainerClassName="gap-4 px-4 pb-12 pt-2"
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
    >
      <Stack.Screen options={{ title: "Invoice" }} />
      {d ? (
        <View className="gap-4 rounded-2xl bg-card p-4">
          <View className="flex-row flex-wrap gap-2">
            {d.status === "refunded" ? <Badge>{d.refunded_at ? `Refunded ${formatDay(d.refunded_at)}` : "Refunded"}</Badge> : <Badge tone="success">Paid</Badge>}
            <TestBadge show={d.provider === "test"} />
          </View>
          <View className="gap-1">
            <Text className="type-title text-ink" accessibilityRole="header" selectable>
              {d.number}
            </Text>
            <Text className="type-body text-muted">{`Issued ${formatDay(d.issued_at)}`}</Text>
          </View>
          <View className="gap-2">
            <Line label="Billed to" value={`${d.billed_name}\n${d.billed_email}`} />
            <Line label="Item" value={`${d.plan_name}, ${periodLabel(d.billing_cycle)}`} />
            {d.billing_cycle ? <Line label="Period" value={`${formatDay(d.period_start)} to ${formatDay(d.period_end)}`} /> : null}
            <Line label="Reference" value={d.tran_id} />
          </View>
          <Divider />
          <View className="gap-2">
            <Line label="Price" value={taka(d.list_amount)} />
            {d.discount_amount > 0 ? <Line label={`Coupon ${d.coupon_code ?? ""}`.trim()} value={`−${taka(d.discount_amount)}`} tone="success" /> : null}
            <Line label="Total" value={`${taka(d.amount)} ${d.currency}`} strong />
          </View>
          {d.note ? <Text className="type-callout text-muted">{d.note}</Text> : null}
        </View>
      ) : invoice.error ? (
        <ErrorState error={invoice.error} onRetry={() => invoice.refetch()} />
      ) : (
        <Skeleton className="h-80 w-full rounded-2xl" />
      )}
    </ScrollView>
  );
}
