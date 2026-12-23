/** MindCare: a private mood check-in, with the emergency number first and the calmer tools one tap away. */
import { useState } from "react";
import { Stack } from "expo-router";
import { useHeaderHeight } from "expo-router/react-navigation";
import { KeyboardForm } from "@/components/auth/auth-layout";
import { messageFor } from "@/components/auth/errors";
import { go } from "@/components/home/navigation";
import { useSaveCheckin, useSupportDirectory } from "@/components/mindcare/hooks";
import { EmergencyCard, MOODS, PRIVACY } from "@/components/mindcare/parts";
import { SettingsGroup, SettingsRow } from "@/components/profile/rows";
import { Button, Chip, FormError, Input, SectionTitle } from "@/components/ui";
import { cn } from "@/lib/cn";
import { MOOD_TAGS } from "@/lib/types";
import { Pressable, Text, View } from "@/tw";

const EMPTY = { mood: null as number | null, tags: [] as string[], note: "" };
const capital = (s: string) => s[0].toUpperCase() + s.slice(1);

export default function MindCareScreen() {
  const headerHeight = useHeaderHeight();
  const directory = useSupportDirectory().data;
  const save = useSaveCheckin();
  const [form, setForm] = useState(EMPTY);
  const { mood, tags, note } = form;
  const saved = save.data;

  const submit = () => {
    if (save.isPending) return;
    if (saved) return save.reset();
    if (!mood) return;
    save.mutate({ mood, tags, note: note.trim() || null }, { onSuccess: () => setForm(EMPTY) });
  };
  const toggleTag = (t: string) => setForm({ ...form, tags: tags.includes(t) ? tags.filter((x) => x !== t) : tags.length < 6 ? [...tags, t] : tags });

  return (
    <KeyboardForm
      keyboardOffset={headerHeight}
      footer={
        <>
          <FormError message={save.error ? messageFor(save.error) : null} />
          <Button size="lg" onPress={submit} loading={save.isPending} disabled={!saved && !mood} variant={saved ? "secondary" : "primary"}>
            {saved ? "New check-in" : "Save check-in"}
          </Button>
        </>
      }
    >
      <Stack.Screen options={{ title: "MindCare" }} />
      <Text className="type-body text-muted">A private space to notice how you&apos;re feeling, take a breather, and find people who can help.</Text>
      <EmergencyCard emergency={directory?.emergency} />
      {saved ? (
        <View className="gap-2 rounded-2xl bg-card p-4" accessibilityLiveRegion="polite">
          <Text className="type-body font-semibold text-ink">Saved. Thanks for checking in.</Text>
          {saved.show_support ? (
            <>
              <Text className="type-body font-semibold text-ink">Thanks for being honest about how you feel.</Text>
              <Text className="type-body text-ink">
                Hard days happen to everyone. Talking to someone you trust (a friend, family member or teacher) often helps. You can also reach the support options below or ask our team
                to contact you.
              </Text>
            </>
          ) : null}
        </View>
      ) : (
        <View className="gap-6" style={{ pointerEvents: save.isPending ? "none" : "auto" }}>
          <View className="gap-3">
            <SectionTitle>How are you feeling today?</SectionTitle>
            <View className="flex-row gap-1.5" accessibilityRole="radiogroup" accessibilityLabel="Mood">
              {MOODS.map((m) => (
                <Pressable
                  key={m.value}
                  onPress={() => setForm({ ...form, mood: m.value })}
                  accessibilityRole="radio"
                  accessibilityLabel={m.label}
                  accessibilityState={{ checked: mood === m.value }}
                  className={cn("flex-1 items-center gap-1 rounded-2xl border-2 py-3", mood === m.value ? "border-brand-500 bg-brand-50" : "border-transparent bg-card active:opacity-70")}
                >
                  <Text className="text-[28px] leading-[36px]">{m.face}</Text>
                  <Text className={cn("type-caption text-center", mood === m.value ? "font-semibold text-brand-700" : "text-muted")}>{m.label}</Text>
                </Pressable>
              ))}
            </View>
          </View>
          <View className="gap-3">
            <Text className="type-label text-ink">What&apos;s on your mind? (optional)</Text>
            <View className="flex-row flex-wrap gap-2">
              {MOOD_TAGS.map((t) => (
                <Chip key={t} label={capital(t)} selected={tags.includes(t)} onPress={() => toggleTag(t)} />
              ))}
            </View>
          </View>
          <Input
            label="Journal note (optional)"
            hint="Encrypted. Only you can read it."
            value={note}
            onChangeText={(v) => setForm({ ...form, note: v })}
            multiline
            maxLength={2000}
            textAlignVertical="top"
            style={{ minHeight: 96 }}
          />
        </View>
      )}
      <SettingsGroup>
        <SettingsRow icon="people-outline" label="Support and helplines" chevron onPress={() => go("/mindcare/support")} />
        <SettingsRow icon="leaf-outline" label="Box breathing" chevron onPress={() => go("/mindcare/breathing")} />
        <SettingsRow icon="journal-outline" label="Last 30 days" chevron onPress={() => go("/mindcare/history")} />
      </SettingsGroup>
      <Text className="type-callout text-muted">{PRIVACY}</Text>
    </KeyboardForm>
  );
}
