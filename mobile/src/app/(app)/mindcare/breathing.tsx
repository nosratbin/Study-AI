/** Box breathing: a circle that grows and shrinks with the breath. Under reduce-motion only the words change. */
import { useEffect, useState } from "react";
import { Stack } from "expo-router";
import Animated, { Easing, ReduceMotion, useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { breathAt } from "@/components/mindcare/breathing";
import { Button } from "@/components/ui";
import { useColors } from "@/theme/colors";
import { ScrollView, Text, View } from "@/tw";

const IDLE_SCALE = 0.8;

export default function BreathingScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  /** Seconds since Start; null when stopped. */
  const [secs, setSecs] = useState<number | null>(null);
  const running = secs !== null;
  const now = running ? breathAt(secs) : null;

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setSecs((s) => (s ?? 0) + 1), 1000);
    return () => clearInterval(id);
  }, [running]);

  const target = now?.scale ?? IDLE_SCALE;
  const scale = useSharedValue(IDLE_SCALE);
  useEffect(() => {
    scale.set(withTiming(target, { duration: running ? 4000 : 300, easing: Easing.inOut(Easing.ease), reduceMotion: ReduceMotion.System }));
  }, [target, running, scale]);
  const circle = useAnimatedStyle(() => ({ transform: [{ scale: scale.get() }] }));

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Box breathing" }} />
      <ScrollView className="flex-1" contentContainerClassName="grow gap-6 px-6 pb-8 pt-2">
        <Text className="type-body text-muted">Four seconds in, hold, out, hold. A few rounds can help you feel calmer before an exam or when things feel like a lot.</Text>
        <View className="grow items-center justify-center gap-4">
          <View className="h-64 w-64 items-center justify-center">
            <Animated.View style={[{ position: "absolute", top: 0, right: 0, bottom: 0, left: 0, borderRadius: 128, backgroundColor: c.brand100 }, circle]} />
            {/* Only the phase is announced, not every second of the countdown. */}
            <Text className="type-title text-center text-ink" accessibilityLiveRegion="polite">
              {now?.label ?? "Ready"}
            </Text>
            {now ? (
              <Text className="type-title text-ink" importantForAccessibility="no" accessibilityElementsHidden>
                {now.left}
              </Text>
            ) : null}
          </View>
          <Text className="type-callout text-muted">{now ? `Round ${now.round}` : " "}</Text>
        </View>
      </ScrollView>
      <View className="px-6 pt-3" style={{ paddingBottom: insets.bottom + 16 }}>
        <Button size="lg" variant={running ? "secondary" : "primary"} onPress={() => setSecs(running ? null : 0)}>
          {running ? "Stop" : "Start"}
        </Button>
      </View>
    </View>
  );
}
