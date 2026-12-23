/** Emergency number, checked support services, and the student's requests to the support team. */
import { RefreshControl } from "react-native";
import { Stack } from "expo-router";
import * as WebBrowser from "expo-web-browser";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { go } from "@/components/home/navigation";
import { useSupportDirectory, useSupportRequests } from "@/components/mindcare/hooks";
import { callNumber, EmergencyCard } from "@/components/mindcare/parts";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { Badge, Button, ErrorState, SectionTitle } from "@/components/ui";
import { formatDeadline, SUPPORT_TOPICS, type SupportRequest, type SupportResource } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { ScrollView, Text, View } from "@/tw";

const LANGUAGE: Record<string, string> = { bn: "বাংলা", en: "English" };
const STATUS = { open: ["Waiting", "brand"], in_progress: ["Being handled", "success"], closed: ["Closed", "neutral"] } as const;

export default function SupportScreen() {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const directory = useSupportDirectory();
  const requests = useSupportRequests();
  const { refreshing, onRefresh } = usePullRefresh(() => Promise.all([directory.refetch(), requests.refetch()]));

  return (
    <View className="flex-1 bg-surface">
      <Stack.Screen options={{ title: "Support and helplines" }} />
      <ScrollView
        contentContainerStyle={{ padding: 16, gap: 24, paddingBottom: insets.bottom + 24 }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
      >
        <EmergencyCard emergency={directory.data?.emergency} />
        <View className="gap-3">
          <SectionTitle>Support services</SectionTitle>
          {directory.data ? (
            directory.data.resources.length ? (
              directory.data.resources.map((r) => <Resource key={r.id} r={r} />)
            ) : (
              <Text className="type-body text-muted">
                Our team is still checking counsellors and helplines before listing them here. Meanwhile, you can ask us to contact you below.
              </Text>
            )
          ) : directory.error ? (
            <ErrorState error={directory.error} onRetry={() => directory.refetch()} />
          ) : (
            <Skeleton className="h-32 w-full rounded-2xl" />
          )}
        </View>
        <View className="gap-3">
          <SectionTitle>Talk to a person</SectionTitle>
          <Text className="type-body text-muted">
            Ask the IccheGhuri support team to reach out. Your message is encrypted and only seen by support staff, never by teachers.
          </Text>
          <Button icon="chatbubble-ellipses-outline" onPress={() => go("/mindcare/request")}>
            Request support
          </Button>
          {requests.data?.map((r) => <RequestRow key={r.id} r={r} />)}
          {requests.error && !requests.data ? <Text className="type-callout text-muted">{`Couldn't load your earlier requests. ${requests.error.message}`}</Text> : null}
        </View>
      </ScrollView>
    </View>
  );
}

function RequestRow({ r }: { r: SupportRequest }) {
  const [label, tone] = STATUS[r.status];
  return (
    <View className="flex-row items-center gap-3 rounded-2xl bg-card px-4 py-3" accessible>
      <View className="flex-1 gap-0.5">
        <Text className="type-body font-semibold text-ink">{SUPPORT_TOPICS.find((t) => t.value === r.topic)?.label}</Text>
        <Text className="type-callout text-muted">{formatDeadline(r.created_at)}</Text>
      </View>
      <Badge tone={tone}>{label}</Badge>
    </View>
  );
}

function Resource({ r }: { r: SupportResource }) {
  const { phone, url } = r;
  const facts = [r.hours, r.languages.map((l) => LANGUAGE[l] ?? l).join(", "), r.cost_note].filter(Boolean).join(" · ");
  return (
    <View className="gap-2 rounded-2xl bg-card p-4">
      <View className="flex-row flex-wrap gap-2">
        <Badge tone="brand">{r.kind[0].toUpperCase() + r.kind.slice(1)}</Badge>
        <Badge tone="success">Checked by IccheGhuri</Badge>
      </View>
      <Text className="type-body font-semibold text-ink">{r.name}</Text>
      <Text className="type-body text-ink">{r.description}</Text>
      {facts ? <Text className="type-callout text-muted">{facts}</Text> : null}
      {phone ? (
        <Button variant="secondary" icon="call" accessibilityLabel={`Call ${r.name}, ${phone}`} onPress={() => callNumber(phone)}>
          {phone}
        </Button>
      ) : null}
      {url && /^https?:\/\//i.test(url) ? (
        <Button variant="secondary" icon="open-outline" accessibilityLabel={`Open the ${r.name} website`} onPress={() => void WebBrowser.openBrowserAsync(url).catch(() => undefined)}>
          Website
        </Button>
      ) : null}
    </View>
  );
}
