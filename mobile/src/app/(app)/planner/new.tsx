/** Add a task to the planner. `day` comes from the calendar. */
import { useState } from "react";
import { Stack, router, useLocalSearchParams } from "expo-router";
import { useHeaderHeight } from "expo-router/react-navigation";
import { KeyboardForm } from "@/components/auth/auth-layout";
import { splitApiError } from "@/components/auth/errors";
import { dhakaDate, formatMinutes } from "@/components/home/today";
import { celebrate } from "@/components/motion";
import { addDays, dayTitle, TASK_DAYS_AHEAD, TASK_DAYS_BACK } from "@/components/planner/calendar";
import { useAddTask } from "@/components/planner/hooks";
import { ClockPicker, DayPicker } from "@/components/planner/pickers";
import { SettingsGroup, SettingsRow } from "@/components/profile/rows";
import { Button, Chip, FormError, Input, TextAction } from "@/components/ui";
import { taskSchema, zodErrors } from "@/lib/validation";
import { Text, View } from "@/tw";

const FIELDS = ["title", "due_on", "planned_minutes", "start_time"] as const;
const MINUTES = [15, 30, 45, 60, 90, 120];

export default function NewTaskScreen() {
  const params = useLocalSearchParams<{ day?: string }>();
  const headerHeight = useHeaderHeight();
  const today = dhakaDate();
  const [form, setForm] = useState({
    title: "",
    due_on: params.day && /^\d{4}-\d{2}-\d{2}$/.test(params.day) ? params.day : today,
    planned_minutes: "30",
    start_time: null as string | null,
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<string | null>(null);
  const [picking, setPicking] = useState<null | "day" | "time">(null);
  const add = useAddTask();

  const set = (patch: Partial<typeof form>) => {
    setForm({ ...form, ...patch });
    setErrors({});
  };

  const save = () => {
    if (add.isPending) return;
    setMessage(null);
    const parsed = taskSchema(today).safeParse(form);
    if (!parsed.success) return setErrors(zodErrors(parsed.error));
    setErrors({});
    add.mutate(parsed.data, {
      onSuccess: () => {
        celebrate();
        router.back();
      },
      onError: (e) => {
        const split = splitApiError(e, FIELDS);
        setErrors(split.fields);
        setMessage(split.message);
      },
    });
  };

  return (
    <KeyboardForm
      keyboardOffset={headerHeight}
      footer={
        <>
          <FormError message={message} />
          <Button size="lg" onPress={save} loading={add.isPending}>
            Add to plan
          </Button>
        </>
      }
    >
      <Stack.Screen options={{ title: "Add task" }} />
      <Input label="Task" value={form.title} onChangeText={(title) => set({ title })} error={errors.title} placeholder="e.g. Revise chapter 3" maxLength={200} autoFocus returnKeyType="done" />
      <View className="gap-3">
        <Input
          label="Minutes"
          value={form.planned_minutes}
          onChangeText={(planned_minutes) => set({ planned_minutes })}
          error={errors.planned_minutes}
          keyboardType="number-pad"
          maxLength={3}
        />
        <View className="flex-row flex-wrap gap-2">
          {MINUTES.map((m) => (
            <Chip key={m} label={formatMinutes(m)} selected={form.planned_minutes === String(m)} onPress={() => set({ planned_minutes: String(m) })} />
          ))}
        </View>
      </View>
      <View className="gap-2">
        <SettingsGroup>
          <SettingsRow icon="calendar-outline" label="Day" value={form.due_on === today ? "Today" : dayTitle(form.due_on)} chevron onPress={() => setPicking("day")} />
          <SettingsRow icon="time-outline" label="Start time (optional)" value={form.start_time ?? "Not set"} chevron onPress={() => setPicking("time")} />
        </SettingsGroup>
        {errors.due_on || errors.start_time ? (
          <Text className="type-label font-normal text-danger" accessibilityLiveRegion="polite">
            {errors.due_on ?? errors.start_time}
          </Text>
        ) : null}
        {form.start_time ? (
          <View className="self-start">
            <TextAction label="Clear start time" onPress={() => set({ start_time: null })} />
          </View>
        ) : null}
      </View>
      {picking === "day" ? (
        <DayPicker value={form.due_on} min={addDays(today, -TASK_DAYS_BACK)} max={addDays(today, TASK_DAYS_AHEAD)} onPick={(due_on) => set({ due_on })} onClose={() => setPicking(null)} />
      ) : picking === "time" ? (
        <ClockPicker value={form.start_time ?? "19:00"} onPick={(start_time) => set({ start_time })} onClose={() => setPicking(null)} />
      ) : null}
    </KeyboardForm>
  );
}
