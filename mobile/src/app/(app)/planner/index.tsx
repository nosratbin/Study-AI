/**
 * Study Planner (pushed from Home and Profile): a week or month calendar, the chosen day's tasks, and one sticky
 * "Add task" button. The focus timer has its own screen.
 */
import { useMemo, useState } from "react";
import { Alert, FlatList, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import * as WebBrowser from "expo-web-browser";
import { useQueryClient } from "@tanstack/react-query";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { go } from "@/components/home/navigation";
import { StreakStrip } from "@/components/home/streak-strip";
import { TaskRow, TaskRowSkeleton } from "@/components/home/task-row";
import { SuggestionRows } from "@/components/home/task-suggestions";
import { dhakaDate, formatMinutes } from "@/components/home/today";
import { PLANNER_KEY, usePlannerSummary, useTaskSuggestions, useToggleTask } from "@/components/home/use-today-tasks";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { calendarDays, dayTitle, markDays, type CalendarView } from "@/components/planner/calendar";
import { Calendar } from "@/components/planner/calendar-view";
import { rangeKey, useCalendarReminder, useDeleteTask, useGoogleStatus, useSyncGoogle, useTasks } from "@/components/planner/hooks";
import { ClockPicker } from "@/components/planner/pickers";
import { SettingsGroup, SettingsRow } from "@/components/profile/rows";
import { BottomSheet, ChoiceRow } from "@/components/sheet";
import { Button, ErrorState, SectionTitle, TextAction } from "@/components/ui";
import type { StudyTask } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Text, View } from "@/tw";

export default function PlannerScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const qc = useQueryClient();
  const today = dhakaDate();
  const [view, setView] = useState<CalendarView>("week");
  const [day, setDay] = useState(today);
  const [menu, setMenu] = useState<StudyTask | null>(null);
  const [reminding, setReminding] = useState<StudyTask | null>(null);

  const range = calendarDays(view, day);
  const [from, to] = [range[0], range[range.length - 1]];
  const tasks = useTasks(from, to);
  const summary = usePlannerSummary(true).data;
  const suggestions = useTaskSuggestions(true).data ?? [];
  const google = useGoogleStatus().data;
  const { refreshing, onRefresh } = usePullRefresh(() => qc.invalidateQueries({ queryKey: PLANNER_KEY }));

  const { mutate: toggle } = useToggleTask(rangeKey(from, to), {
    onFailed: (t) => Alert.alert("Couldn't update the task", `"${t.title}" is unchanged. Check your connection and try again.`),
  });
  const remove = useDeleteTask();
  const remind = useCalendarReminder();

  const marks = useMemo(() => markDays(tasks.data ?? []), [tasks.data]);
  const shown = (tasks.data ?? []).filter((t) => t.due_on === day);
  // Suggestions always go on a day the student can still study.
  const planDay = day < today ? today : day;
  const title = day === today ? "Today" : dayTitle(day);

  const deleteTask = (t: StudyTask) => remove.mutate(t.id, { onError: (e) => Alert.alert("Couldn't delete the task", e.message) });

  const addReminder = (task: StudyTask, time: string) =>
    remind.mutate(
      { task, time },
      {
        onSuccess: (ev) => {
          const link = ev.html_link;
          Alert.alert(`${ev.created ? "Added to" : "Updated in"} your IccheGhuri calendar`, undefined, [
            ...(link ? [{ text: "Open Google Calendar", onPress: () => void WebBrowser.openBrowserAsync(link).catch(() => undefined) }] : []),
            { text: "Done" },
          ]);
        },
        onError: (e) => Alert.alert("Couldn't add the reminder", e.fieldErrors().starts_at ?? e.message),
      },
    );

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Study Planner" }} />
      <FlatList
        data={shown}
        keyExtractor={(t) => t.id}
        renderItem={({ item }) => (
          <View className="overflow-hidden rounded-2xl" style={remove.isPending && remove.variables === item.id ? { opacity: 0.5 } : undefined}>
            <TaskRow task={item} onToggle={(t) => toggle({ task: t, status: t.status === "done" ? "todo" : "done" })} onMore={setMenu} />
          </View>
        )}
        contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 8, paddingBottom: 24, gap: 8 }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
        ListHeaderComponent={
          <View className="gap-4 pb-1">
            <Calendar view={view} onView={setView} day={day} today={today} marks={marks} onDay={setDay} />
            <SectionTitle action={day !== today ? <TextAction label="Go to today" onPress={() => setDay(today)} /> : undefined}>{title}</SectionTitle>
          </View>
        }
        ListEmptyComponent={
          tasks.data ? (
            <Text className="type-body rounded-2xl bg-card px-4 py-4 text-muted">Nothing planned for this day.</Text>
          ) : tasks.error ? (
            <ErrorState error={tasks.error} onRetry={() => tasks.refetch()} />
          ) : (
            <View className="overflow-hidden rounded-2xl" accessibilityLabel="Loading tasks" accessibilityState={{ busy: true }}>
              <TaskRowSkeleton />
              <TaskRowSkeleton />
            </View>
          )
        }
        ListFooterComponent={
          <View className="gap-6 pt-4">
            {suggestions.length ? (
              <View className="gap-2">
                <SectionTitle>Up next</SectionTitle>
                <View className="rounded-2xl bg-card py-2">
                  <SuggestionRows day={planDay} dayName={planDay === today ? "today" : dayTitle(planDay)} items={suggestions} />
                </View>
                <Text className="type-label font-normal px-4 text-muted">Tap a lesson to plan it for {planDay === today ? "today" : dayTitle(planDay)}.</Text>
              </View>
            ) : null}
            <SettingsGroup footer="Finished focus sessions count on your tracking board.">
              <SettingsRow icon="timer-outline" label="Focus timer" chevron onPress={() => go("/planner/focus")} />
              <SettingsRow icon="pulse-outline" label="Tracking board" chevron onPress={() => go("/tracking")} />
            </SettingsGroup>
            {summary ? (
              <View className="gap-2">
                <StreakStrip summary={summary} />
                {summary.planned_minutes ? (
                  <Text className="type-label font-normal px-4 text-muted">
                    Study time this week: {formatMinutes(summary.done_minutes)} of {formatMinutes(summary.planned_minutes)}
                  </Text>
                ) : null}
              </View>
            ) : null}
            {google?.configured ? <GoogleTasks on={google.features.tasks} /> : null}
          </View>
        }
      />
      <View className="bg-card px-4 pt-3" style={{ paddingBottom: insets.bottom + 12 }}>
        <Button size="lg" icon="add" onPress={() => go(`/planner/new?day=${day}`)}>
          Add task
        </Button>
      </View>

      <BottomSheet visible={!!menu} onClose={() => setMenu(null)} title={menu?.title ?? ""}>
        {(close) =>
          menu ? (
            <View className="gap-1">
              {google?.features.calendar && menu.status !== "done" && menu.due_on >= today ? (
                <ChoiceRow
                  role="button"
                  label="Add to Google Calendar"
                  hint="Pick the start time (Bangladesh time)"
                  onPress={() => {
                    close();
                    if (!remind.isPending) setReminding(menu);
                  }}
                />
              ) : null}
              <ChoiceRow
                role="button"
                tone="danger"
                label="Delete task"
                onPress={() => {
                  close();
                  if (!remove.isPending) deleteTask(menu);
                }}
              />
            </View>
          ) : null
        }
      </BottomSheet>
      {reminding ? <ClockPicker value={reminding.start_time?.slice(0, 5) ?? "19:00"} onPick={(time) => addReminder(reminding, time)} onClose={() => setReminding(null)} /> : null}
    </View>
  );
}

function GoogleTasks({ on }: { on: boolean }) {
  const sync = useSyncGoogle();
  const n = sync.data?.length;
  const note = sync.error
    ? sync.error.message
    : n === undefined
      ? 'New and changed tasks are copied to the "IccheGhuri" list in your Google Tasks.'
      : n
        ? `Copied ${n} task${n === 1 ? "" : "s"} to Google Tasks.`
        : "Everything upcoming is already in Google Tasks.";
  if (!on) {
    return <Text className="type-label font-normal px-4 text-muted">To see your tasks in Google Tasks, connect Google on the IccheGhuri website.</Text>;
  }
  return (
    <SettingsGroup title="Google Tasks" footer={note}>
      <SettingsRow icon="cloud-upload-outline" label="Copy upcoming tasks now" busy={sync.isPending} onPress={() => sync.mutate()} />
    </SettingsGroup>
  );
}
