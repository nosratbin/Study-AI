/** The student's own check-ins from the last 30 days, with delete one and erase all. */
import { Alert, FlatList, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useCheckins, useDeleteCheckin, useEraseJournal } from "@/components/mindcare/hooks";
import { MOODS } from "@/components/mindcare/parts";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { Button, EmptyState, ErrorState, IconButton } from "@/components/ui";
import { formatDeadline, type Checkin } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Text, View } from "@/tw";

export default function MindCareHistoryScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const checkins = useCheckins();
  const { refreshing, onRefresh } = usePullRefresh(checkins.refetch);
  const remove = useDeleteCheckin();
  const erase = useEraseJournal();
  const busy = remove.isPending || erase.isPending;

  const confirmDelete = (id: string) =>
    Alert.alert("Delete this check-in?", undefined, [
      { text: "Cancel", style: "cancel" },
      { text: "Delete", style: "destructive", onPress: () => remove.mutate(id, { onError: (e) => Alert.alert("Couldn't delete the check-in", e.message) }) },
    ]);
  const confirmErase = () =>
    Alert.alert("Erase journal", "Permanently delete all your check-ins and journal notes? This can't be undone.", [
      { text: "Cancel", style: "cancel" },
      { text: "Erase journal", style: "destructive", onPress: () => erase.mutate(undefined, { onError: (e) => Alert.alert("Your journal was NOT erased.", e.message) }) },
    ]);

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Last 30 days" }} />
      {checkins.data ? (
        <FlatList
          data={checkins.data}
          keyExtractor={(x) => x.id}
          renderItem={({ item }) => <Row c={item} busy={busy} onDelete={() => confirmDelete(item.id)} />}
          ListHeaderComponent={checkins.data.length ? <MoodStrip items={checkins.data} /> : undefined}
          ListEmptyComponent={<EmptyState icon="journal-outline" title="No check-ins yet." />}
          // Always offered: older check-ins than the 30 days shown are erased too.
          ListFooterComponent={
            <View className="pt-4">
              <Button variant="outline" icon="trash-outline" loading={erase.isPending} disabled={busy} onPress={confirmErase}>
                Erase journal
              </Button>
            </View>
          }
          contentContainerStyle={{ padding: 16, gap: 8, paddingBottom: insets.bottom + 24 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
        />
      ) : checkins.error ? (
        <ErrorState error={checkins.error} onRetry={() => checkins.refetch()} />
      ) : (
        <View className="gap-3 p-4" accessibilityLabel="Loading your check-ins" accessibilityState={{ busy: true }}>
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-20 w-full rounded-2xl" />
          ))}
        </View>
      )}
    </View>
  );
}

function MoodStrip({ items }: { items: Checkin[] }) {
  const avg = items.reduce((s, x) => s + x.mood, 0) / items.length;
  const recent = items.slice(0, 14).reverse();
  return (
    <View className="gap-3 rounded-2xl bg-card p-4">
      <Text className="type-callout text-muted">{`${items.length} check-in${items.length === 1 ? "" : "s"} · average mood ${avg.toFixed(1)} / 5`}</Text>
      <View className="h-16 flex-row items-end gap-1.5" importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
        {recent.map((x) => (
          <View key={x.id} className="flex-1 rounded-t bg-brand-200" style={{ height: `${(x.mood / 5) * 100}%` }} />
        ))}
      </View>
    </View>
  );
}

function Row({ c, busy, onDelete }: { c: Checkin; busy: boolean; onDelete: () => void }) {
  const mood = MOODS.find((m) => m.value === c.mood);
  return (
    <View className="flex-row items-start gap-3 rounded-2xl bg-card py-2 pl-4 pr-1">
      <Text className="pt-1.5 text-[24px] leading-[32px]" accessibilityLabel={mood?.label}>
        {mood?.face}
      </Text>
      <View className="flex-1 gap-1 py-1.5">
        <Text className="type-body font-semibold text-ink">{mood?.label}</Text>
        <Text className="type-callout text-muted">{[formatDeadline(c.created_at), c.tags.join(", ")].filter(Boolean).join(" · ")}</Text>
        {c.note ? <Text className="type-body text-ink">{c.note}</Text> : null}
      </View>
      <IconButton icon="trash-outline" size={20} accessibilityLabel={`Delete check-in from ${formatDeadline(c.created_at)}`} disabled={busy} onPress={onDelete} />
    </View>
  );
}
