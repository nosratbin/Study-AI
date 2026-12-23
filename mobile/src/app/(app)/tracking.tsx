/** Tracking board: streaks, a 30-day consistency grid, this week against last week, focus sessions and a daily log. */
import { useState } from "react";
import { Alert, FlatList, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { formatMinutes } from "@/components/home/today";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { dayTitle } from "@/components/planner/calendar";
import { useDeleteSession, useTracking } from "@/components/planner/hooks";
import { daySummary, heatLevel, heatWeeks } from "@/components/tracking/board";
import { ErrorState, IconButton, SectionTitle } from "@/components/ui";
import { cn } from "@/lib/cn";
import { formatDeadline, type TrackingBoard, type TrackingDay, type WeekTotals, type WorkSession } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Pressable, Text, View } from "@/tw";

const count = (n: number) => String(n);
const COMPARE: { key: keyof WeekTotals; label: string; show: (n: number) => string }[] = [
  { key: "score", label: "Score", show: count },
  { key: "tasks_done", label: "Tasks done", show: count },
  { key: "focus_minutes", label: "Focus time", show: formatMinutes },
  { key: "lessons_completed", label: "Lessons", show: count },
];

export default function TrackingScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const board = useTracking();
  const { refreshing, onRefresh } = usePullRefresh(board.refetch);
  const log = (board.data?.days ?? []).filter((d) => d.score > 0).reverse();

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Tracking board" }} />
      {board.data ? (
        <FlatList
          data={log}
          keyExtractor={(d) => d.day}
          renderItem={({ item }) => <LogRow d={item} />}
          ListHeaderComponent={<Header board={board.data} />}
          ListEmptyComponent={<Text className="type-body text-muted">Nothing logged in the last 30 days yet.</Text>}
          contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 8, paddingBottom: insets.bottom + 24, gap: 8 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
        />
      ) : board.error ? (
        <ErrorState error={board.error} onRetry={() => board.refetch()} />
      ) : (
        <View className="gap-4 p-4" accessibilityLabel="Loading your activity" accessibilityState={{ busy: true }}>
          <Skeleton className="h-24 w-full rounded-2xl" />
          <Skeleton className="h-72 w-full rounded-2xl" />
          <Skeleton className="h-40 w-full rounded-2xl" />
        </View>
      )}
    </View>
  );
}

function Header({ board }: { board: TrackingBoard }) {
  const active = board.days.filter((d) => d.score > 0).length;
  return (
    <View className="gap-6 pb-1">
      <View className="flex-row rounded-2xl bg-card py-4">
        <Stat value={board.current_streak} label="Current streak" unit="days" />
        <Stat value={board.best_streak} label="Best this year" unit="days" />
        <Stat value={active} label="Active days" unit="of the last 30" />
      </View>
      <Consistency days={board.days} />
      <View className="gap-2">
        <SectionTitle>This week and last week</SectionTitle>
        <View className="rounded-2xl bg-card px-4 py-2">
          {COMPARE.map(({ key, label, show }) => {
            const now = board.this_week[key];
            const before = board.last_week[key];
            return (
              <View key={key} className="min-h-12 flex-row items-center gap-3 py-2" accessible accessibilityLabel={`${label}: ${show(now)} this week, ${show(before)} last week`}>
                <Text className="type-body flex-1 text-ink">{label}</Text>
                <Text className="type-callout text-muted">{show(before)} last week</Text>
                <Text className={cn("type-body min-w-14 text-right font-semibold", now > before ? "text-success" : "text-ink")}>{show(now)}</Text>
              </View>
            );
          })}
        </View>
      </View>
      <Sessions sessions={board.sessions} />
      <SectionTitle>Daily log</SectionTitle>
    </View>
  );
}

function Stat({ value, label, unit }: { value: number; label: string; unit: string }) {
  return (
    <View className="flex-1 items-center gap-0.5 px-1" accessible accessibilityLabel={`${label}: ${value} ${unit}`}>
      <Text className="type-title text-ink">{value}</Text>
      <Text className="type-label text-center text-ink">{label}</Text>
      <Text className="type-caption text-center text-muted">{unit}</Text>
    </View>
  );
}

const HEAT_OPACITY = [0, 0.25, 0.5, 0.75, 1];

function Consistency({ days }: { days: TrackingDay[] }) {
  const c = useColors();
  const [picked, setPicked] = useState<string | null>(null);
  const top = Math.max(0, ...days.map((d) => d.score));
  const day = days.find((d) => d.day === picked) ?? days[days.length - 1];
  return (
    <View className="gap-2">
      <SectionTitle>Consistency</SectionTitle>
      <View className="gap-3 rounded-2xl bg-card p-3">
        <Text className="type-callout text-muted">Each square is one day. Stronger orange means more points. Tap a day for its score.</Text>
        <View>
          {heatWeeks(days).map((week, w) => (
            <View key={w} className="flex-row">
              {week.map((d, i) =>
                d ? (
                  <Pressable
                    key={d.day}
                    onPress={() => setPicked(d.day)}
                    accessibilityRole="button"
                    accessibilityLabel={`${dayTitle(d.day)}: ${d.score} points`}
                    accessibilityState={{ selected: d === day }}
                    className="h-11 flex-1 p-0.5"
                  >
                    <View className={cn("flex-1 overflow-hidden rounded-lg border-2 bg-muted-bg", d === day ? "border-ink" : "border-transparent")}>
                      <View className="flex-1" style={{ backgroundColor: c.brand500, opacity: HEAT_OPACITY[heatLevel(d.score, top)] }} />
                    </View>
                  </Pressable>
                ) : (
                  <View key={i} className="h-11 flex-1" />
                ),
              )}
            </View>
          ))}
        </View>
        {day ? (
          <View className="gap-0.5" accessibilityLiveRegion="polite">
            <Text className="type-body font-semibold text-ink">{`${dayTitle(day.day)}: ${day.score} point${day.score === 1 ? "" : "s"}`}</Text>
            <Text className="type-callout text-muted">{daySummary(day) || "Nothing logged"}</Text>
          </View>
        ) : null}
      </View>
    </View>
  );
}

function Sessions({ sessions }: { sessions: WorkSession[] }) {
  const remove = useDeleteSession();
  const confirm = (s: WorkSession) =>
    Alert.alert("Remove this session?", `${s.minutes} min on ${formatDeadline(s.started_at)}`, [
      { text: "Cancel", style: "cancel" },
      { text: "Remove", style: "destructive", onPress: () => remove.mutate(s.id, { onError: (e) => Alert.alert("Couldn't remove the session", e.message) }) },
    ]);
  return (
    <View className="gap-2">
      <SectionTitle>Recent focus sessions</SectionTitle>
      {sessions.length ? (
        <View className="rounded-2xl bg-card py-1">
          {sessions.map((s) => (
            <View key={s.id} className="min-h-14 flex-row items-center gap-3 py-1 pl-4 pr-1">
              <View className="flex-1">
                <Text className="type-body font-semibold text-ink">{s.minutes} min</Text>
                <Text className="type-callout text-muted">{[formatDeadline(s.started_at), s.task_title].filter(Boolean).join(" · ")}</Text>
              </View>
              <IconButton icon="trash-outline" size={20} accessibilityLabel={`Remove the ${s.minutes} minute session`} disabled={remove.isPending} onPress={() => confirm(s)} />
            </View>
          ))}
        </View>
      ) : (
        <Text className="type-body text-muted">No sessions yet. Finish a focus round with the timer in the Study Planner.</Text>
      )}
    </View>
  );
}

function LogRow({ d }: { d: TrackingDay }) {
  return (
    <View className="flex-row items-center gap-3 rounded-2xl bg-card px-4 py-3" accessible accessibilityLabel={`${dayTitle(d.day)}: ${d.score} points. ${daySummary(d)}`}>
      <View className="flex-1 gap-0.5">
        <Text className="type-body font-semibold text-ink">{dayTitle(d.day)}</Text>
        <Text className="type-callout text-muted">{daySummary(d)}</Text>
      </View>
      <Text className="type-body font-semibold text-ink">{d.score}</Text>
    </View>
  );
}
