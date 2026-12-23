import { Badge } from "@/components/ui";
import { Text, View } from "@/tw";

export function TestBadge({ show }: { show: boolean }) {
  return show ? <Badge tone="brand">Test payment · no real money</Badge> : null;
}

/** Label on the left, value on the right; wraps instead of clipping at large font sizes. */
export function Line({ label, value, strong, tone }: { label: string; value: string; strong?: boolean; tone?: "success" }) {
  const text = tone === "success" ? "text-success" : "text-ink";
  return (
    <View className="flex-row items-start justify-between gap-4" accessible accessibilityLabel={`${label}: ${value}`}>
      <Text className={`type-body ${strong ? "font-semibold text-ink" : tone ? text : "text-muted"}`}>{label}</Text>
      <Text className={`type-body flex-1 text-right ${strong ? "font-semibold" : ""} ${text}`} selectable>
        {value}
      </Text>
    </View>
  );
}
