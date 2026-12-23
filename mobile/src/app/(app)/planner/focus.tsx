/** Focus timer: 25 minutes of focus, then a 5 minute break. A finished focus round is logged for the tracking board. */
import { useEffect, useState } from "react";
import { Stack } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { celebrate } from "@/components/motion";
import { useLogSession } from "@/components/planner/hooks";
import { clock, MODES, newTimer, tick, toggleTimer, type Timer, type TimerMode } from "@/components/planner/timer";
import { Button, FormError, SegmentedControl, TextAction } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { ScrollView, Text, View } from "@/tw";

const FOCUS_MINUTES = MODES.focus.secs / 60;
/** Outlives the screen, so going back doesn't lose a running round. Tied to the user who started it. */
let kept: { userId: string; timer: Timer } | null = null;

export default function FocusScreen() {
  const insets = useSafeAreaInsets();
  const userId = useAuth().user?.id ?? "";
  const [timer, setTimer] = useState<Timer>(() => (kept?.userId === userId ? kept.timer : newTimer()));
  const log = useLogSession();
  const { mutate: logSession } = log;
  const running = timer.endsAt !== null;

  useEffect(() => {
    kept = { userId, timer };
    if (timer.endsAt === null) return;
    const id = setInterval(() => {
      const next = tick(timer, Date.now());
      if (next.timer === timer) return;
      clearInterval(id);
      if (next.finished) celebrate();
      if (next.finished === "focus") logSession(FOCUS_MINUTES);
      setTimer(next.timer);
    }, 250);
    return () => clearInterval(id);
  }, [timer, userId, logSession]);

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Focus timer" }} />
      <ScrollView className="flex-1" contentContainerClassName="grow gap-6 px-4 pb-8 pt-2">
        <SegmentedControl<TimerMode>
          accessibilityLabel="Timer mode"
          value={timer.mode}
          onChange={(m) => setTimer(newTimer(m, timer.sessions))}
          options={[
            { value: "focus", label: "Focus 25 min" },
            { value: "break", label: "Break 5 min" },
          ]}
        />
        <View className="grow items-center justify-center gap-4 py-8">
          <Text
            className="font-bold text-ink"
            style={{ fontSize: 72, lineHeight: 88, fontVariant: ["tabular-nums"] }}
            numberOfLines={1}
            adjustsFontSizeToFit
            accessibilityRole="timer"
            accessibilityLabel={`${MODES[timer.mode].label}, ${Math.floor(timer.left / 60)} minutes ${timer.left % 60} seconds left`}
          >
            {clock(timer.left)}
          </Text>
          <Text className="type-body text-center text-muted">
            {timer.sessions ? `${timer.sessions} focus session${timer.sessions === 1 ? "" : "s"} done. ` : ""}Finished focus sessions count on your tracking board.
          </Text>
          <Text className="type-label text-center font-normal text-muted">Time keeps counting while your screen is off, but there is no alarm. Come back here to finish the round.</Text>
          {log.isPaused ? <Text className="type-label text-center font-normal text-muted">Your session will be saved when you&apos;re back online.</Text> : null}
          {log.error ? (
            <View className="items-center gap-2">
              <FormError message={`Your focus session wasn't saved. ${log.error.message}`} />
              <TextAction label="Save it again" onPress={() => log.mutate(FOCUS_MINUTES)} />
            </View>
          ) : null}
        </View>
      </ScrollView>
      <View className="flex-row gap-3 bg-card px-4 pt-3" style={{ paddingBottom: insets.bottom + 12 }}>
        <Button size="lg" variant="secondary" icon="refresh" accessibilityLabel="Reset timer" onPress={() => setTimer(newTimer(timer.mode, timer.sessions))}>
          Reset
        </Button>
        <Button size="lg" className="flex-1" icon={running ? "pause" : "play"} onPress={() => setTimer(toggleTimer(timer, Date.now()))}>
          {running ? "Pause" : "Start"}
        </Button>
      </View>
    </View>
  );
}
