/** Scoreboard: this week's ranking (first name and last initial only, as the backend sends it) and achievements. */
import { useState } from "react";
import { FlatList, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { shortDate } from "@/components/planner/calendar";
import { useScoreboard } from "@/components/planner/hooks";
import { Badge, ErrorState, ProgressBar, SectionTitle, SegmentedControl } from "@/components/ui";
import { cn } from "@/lib/cn";
import type { Achievement, LeaderRow, Scoreboard } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Text, View } from "@/tw";

type Tab = "leaderboard" | "achievements";
const LIFETIME = [
  ["tasks", "Tasks done"],
  ["focus_hours", "Focus hours"],
  ["lessons", "Lessons"],
  ["certificates", "Certificates"],
  ["best_streak", "Best streak (days)"],
] as const;

export default function ScoreboardScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const board = useScoreboard();
  const { refreshing, onRefresh } = usePullRefresh(board.refetch);
  const [tab, setTab] = useState<Tab>("leaderboard");
  const data = board.data;

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Scoreboard" }} />
      {data ? (
        <FlatList<LeaderRow | Achievement>
          data={tab === "leaderboard" ? data.leaderboard : data.achievements}
          keyExtractor={(r, i) => ("key" in r ? r.key : String(i))}
          renderItem={({ item }) => ("key" in item ? <AchievementRow a={item} /> : <Leader r={item} />)}
          ListHeaderComponent={<Header data={data} tab={tab} onTab={setTab} />}
          ListEmptyComponent={tab === "leaderboard" ? <Text className="type-body text-muted">Nobody has scored this week yet. Finish a task to be first.</Text> : undefined}
          ListFooterComponent={tab === "leaderboard" ? <Rules data={data} /> : <AllTime data={data} />}
          contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 8, paddingBottom: insets.bottom + 24, gap: 8 }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
        />
      ) : board.error ? (
        <ErrorState error={board.error} onRetry={() => board.refetch()} />
      ) : (
        <View className="gap-3 p-4" accessibilityLabel="Loading the scoreboard" accessibilityState={{ busy: true }}>
          <Skeleton className="h-24 w-full rounded-2xl" />
          {[0, 1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-14 w-full rounded-2xl" />
          ))}
        </View>
      )}
    </View>
  );
}

function Header({ data, tab, onTab }: { data: Scoreboard; tab: Tab; onTab: (t: Tab) => void }) {
  const earned = data.achievements.filter((a) => a.earned).length;
  return (
    <View className="gap-4 pb-1">
      <Text className="type-callout text-muted">This week&apos;s productivity ranking, since Monday {shortDate(data.week_start)}.</Text>
      <View className="flex-row gap-3 rounded-2xl bg-card p-4">
        <View className="flex-1 gap-1" accessible>
          <Text className="type-label text-muted">Your score this week</Text>
          <Text className="type-title text-ink">{data.my_score}</Text>
        </View>
        <View className="flex-1 gap-1" accessible>
          <Text className="type-label text-muted">Your rank</Text>
          <Text className="type-title text-ink">{data.my_rank ? `#${data.my_rank}` : "Not ranked yet"}</Text>
        </View>
      </View>
      <SegmentedControl<Tab>
        accessibilityLabel="Scoreboard section"
        value={tab}
        onChange={onTab}
        options={[
          { value: "leaderboard", label: "Leaderboard" },
          { value: "achievements", label: `Achievements ${earned}/${data.achievements.length}`, a11y: `Achievements, ${earned} of ${data.achievements.length} earned` },
        ]}
      />
    </View>
  );
}

function Leader({ r }: { r: LeaderRow }) {
  return (
    <View
      className={cn("min-h-14 flex-row items-center gap-3 rounded-2xl px-4 py-2.5", r.me ? "bg-brand-50" : "bg-card")}
      accessible
      accessibilityLabel={`Rank ${r.rank}: ${r.name}${r.me ? ", you" : ""}, ${r.score} points`}
    >
      <Text className="type-body min-w-8 font-semibold text-muted">{r.rank}</Text>
      <View className="flex-1 flex-row flex-wrap items-center gap-2">
        <Text className={cn("type-body text-ink", r.me && "font-semibold")}>{r.name}</Text>
        {r.me ? <Badge tone="brand">You</Badge> : null}
      </View>
      <Text className="type-body font-semibold text-ink">{r.score}</Text>
    </View>
  );
}

function AchievementRow({ a }: { a: Achievement }) {
  return (
    <View
      className="gap-2 rounded-2xl bg-card p-4"
      accessible
      accessibilityLabel={`${a.title}, ${a.earned ? "earned" : `${a.progress} of ${a.goal}`}. ${a.description}`}
    >
      <View className="flex-row items-center justify-between gap-2">
        <Text className="type-body flex-1 font-semibold text-ink">{a.title}</Text>
        {a.earned ? <Badge tone="success">Earned</Badge> : <Text className="type-label text-muted">{`${a.progress} / ${a.goal}`}</Text>}
      </View>
      <Text className="type-callout text-muted">{a.description}</Text>
      {a.earned ? null : <ProgressBar value={(100 * a.progress) / a.goal} />}
    </View>
  );
}

function Rules({ data }: { data: Scoreboard }) {
  return (
    <View className="gap-6 pt-2">
      {data.my_rank && data.my_rank > data.leaderboard.length ? (
        <Text className="type-body text-muted">{`You are #${data.my_rank} with ${data.my_score} points.`}</Text>
      ) : null}
      <View className="gap-2">
        <SectionTitle>How points work</SectionTitle>
        <View className="gap-2 rounded-2xl bg-card p-4">
          {data.rules.map((r) => (
            <Text key={r} className="type-callout text-ink">
              {r}
            </Text>
          ))}
          <Text className="type-callout text-muted">Everyone is shown by first name and last initial.</Text>
        </View>
      </View>
    </View>
  );
}

function AllTime({ data }: { data: Scoreboard }) {
  return (
    <View className="gap-2 pt-4">
      <SectionTitle>All time</SectionTitle>
      <View className="rounded-2xl bg-card px-4 py-1">
        {LIFETIME.map(([key, label]) => (
          <View key={key} className="min-h-12 flex-row items-center justify-between gap-3 py-2" accessible>
            <Text className="type-body flex-1 text-muted">{label}</Text>
            <Text className="type-body font-semibold text-ink">{data.lifetime[key] ?? 0}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}
