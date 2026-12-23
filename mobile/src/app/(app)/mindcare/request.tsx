/** Ask the support team to get in touch. The message stays on screen until it is sent. */
import { useState } from "react";
import { Stack, router } from "expo-router";
import { useHeaderHeight } from "expo-router/react-navigation";
import { KeyboardForm } from "@/components/auth/auth-layout";
import { splitApiError } from "@/components/auth/errors";
import { useRequestSupport } from "@/components/mindcare/hooks";
import { Button, Chip, FormError, Input, SegmentedControl } from "@/components/ui";
import { SUPPORT_TOPICS, type SupportTopic } from "@/lib/types";
import { supportRequestSchema, zodErrors } from "@/lib/validation";
import { Text, View } from "@/tw";

const FIELDS = ["message", "phone"] as const;

export default function SupportRequestScreen() {
  const headerHeight = useHeaderHeight();
  const send = useRequestSupport();
  const [form, setForm] = useState({ topic: "stress" as SupportTopic, message: "", preferred_contact: "email" as "email" | "phone", phone: "" });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [message, setMessage] = useState<string | null>(null);

  const set = (patch: Partial<typeof form>) => {
    setForm({ ...form, ...patch });
    setErrors({});
  };

  const submit = () => {
    if (send.isPending) return;
    setMessage(null);
    const parsed = supportRequestSchema.safeParse(form);
    if (!parsed.success) return setErrors(zodErrors(parsed.error));
    setErrors({});
    send.mutate(parsed.data, {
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
        send.isSuccess ? (
          <Button size="lg" onPress={() => router.back()}>
            Done
          </Button>
        ) : (
          <>
            <FormError message={message} />
            <Button size="lg" onPress={submit} loading={send.isPending}>
              Send request
            </Button>
          </>
        )
      }
    >
      <Stack.Screen options={{ title: "Request support" }} />
      {send.isSuccess ? (
        <Text className="type-body rounded-2xl bg-card p-4 text-ink" accessibilityLiveRegion="polite">
          Sent. A member of the IccheGhuri support team will contact you. In an emergency, call 999.
        </Text>
      ) : (
        <>
          <Text className="type-body text-muted">Your message is encrypted and only seen by support staff, never by teachers.</Text>
          <View className="gap-3">
            <Text className="type-label text-ink">Topic</Text>
            <View className="flex-row flex-wrap gap-2">
              {SUPPORT_TOPICS.map((t) => (
                <Chip key={t.value} label={t.label} selected={form.topic === t.value} onPress={() => set({ topic: t.value })} />
              ))}
            </View>
          </View>
          <Input
            label="What would you like help with?"
            value={form.message}
            onChangeText={(v) => set({ message: v })}
            error={errors.message}
            multiline
            maxLength={3000}
            textAlignVertical="top"
            style={{ minHeight: 120 }}
          />
          <View className="gap-3">
            <Text className="type-label text-ink">How should we contact you?</Text>
            <SegmentedControl
              accessibilityLabel="How should we contact you?"
              value={form.preferred_contact}
              onChange={(preferred_contact) => set({ preferred_contact })}
              options={[
                { value: "email", label: "Email" },
                { value: "phone", label: "Phone" },
              ]}
            />
            {form.preferred_contact === "phone" ? (
              <Input
                label="Phone number"
                value={form.phone}
                onChangeText={(phone) => set({ phone })}
                error={errors.phone}
                placeholder="+880 1XXX XXXXXX"
                keyboardType="phone-pad"
                autoComplete="tel"
                maxLength={21}
              />
            ) : (
              <Text className="type-callout text-muted">We&apos;ll use your account email.</Text>
            )}
          </View>
        </>
      )}
    </KeyboardForm>
  );
}
