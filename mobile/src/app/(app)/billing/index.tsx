/**
 * Plans (pushed from Profile): the current plan, then one choice of paid plan and period, with a single sticky button
 * that opens the test checkout. Payments are one-off; nothing renews by itself.
 */
import { useState } from "react";
import { Alert, RefreshControl } from "react-native";
import { Stack } from "expo-router";
import * as Haptics from "expo-haptics";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { buyablePlans, buyVerb, listPrice, taka, yearlySaving } from "@/components/billing/billing";
import { useBillingMe, usePlans, useQuote, useSetCancel, useStartCheckout } from "@/components/billing/hooks";
import { TestBadge } from "@/components/billing/parts";
import { go } from "@/components/home/navigation";
import { Skeleton } from "@/components/motion";
import { usePullRefresh } from "@/components/opportunities/hooks";
import { SettingsGroup, SettingsRow } from "@/components/profile/rows";
import { Badge, Button, ErrorState, FormError, Icon, Input, SegmentedControl, TextAction } from "@/components/ui";
import { cn } from "@/lib/cn";
import { formatDay, type BillingCycle, type BillingMe, type Plan } from "@/lib/types";
import { useColors } from "@/theme/colors";
import { Pressable, ScrollView, Text, View } from "@/tw";

export default function PlansScreen() {
  const me = useBillingMe();
  const plans = usePlans();
  const error = me.error ?? plans.error;
  const refetch = () => Promise.all([me.refetch(), plans.refetch()]);
  return (
    <>
      <Stack.Screen options={{ title: "Plans and billing" }} />
      {me.data && plans.data ? (
        <Plans me={me.data} plans={plans.data} refetch={refetch} />
      ) : error ? (
        <View className="flex-1 bg-surface p-4">
          <ErrorState error={error} onRetry={refetch} />
        </View>
      ) : (
        <View className="flex-1 gap-4 bg-surface px-4 pt-2" accessibilityLabel="Loading plans" accessibilityState={{ busy: true }}>
          <Skeleton className="h-28 w-full rounded-2xl" />
          <Skeleton className="h-12 w-full rounded-xl" />
          <Skeleton className="h-52 w-full rounded-2xl" />
          <Skeleton className="h-52 w-full rounded-2xl" />
        </View>
      )}
    </>
  );
}

function Plans({ me, plans, refetch }: { me: BillingMe; plans: Plan[]; refetch: () => Promise<unknown> }) {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const { refreshing, onRefresh } = usePullRefresh(refetch);
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  const [picked, setPicked] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [coupon, setCoupon] = useState<string | null>(null);
  const start = useStartCheckout();

  const options = buyablePlans(plans, cycle);
  const plan = options.find((p) => p.slug === (picked ?? me.plan?.slug)) ?? options.find((p) => p.highlight) ?? options[0];
  const quote = useQuote(plan?.slug, cycle, coupon);
  const deal = coupon && !quote.isError ? quote.data : undefined;
  const saving = yearlySaving(options);
  const canBuy = me.payments_enabled && !me.subscription?.sponsored && !!plan;

  const checkout = () => {
    if (!plan) return;
    start.mutate(
      { plan_slug: plan.slug, billing_cycle: cycle, coupon_code: deal?.coupon_code ?? null },
      { onSuccess: (r) => go(`/billing/checkout/${r.tran_id}`) },
    );
  };

  return (
    <View className="flex-1 bg-surface">
      <ScrollView
        className="flex-1"
        contentContainerClassName="gap-6 px-4 pb-8 pt-2"
        keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={c.brand500} colors={[c.brand500]} />}
      >
        <CurrentPlan me={me} />

        {me.subscription?.sponsored ? (
          <Text className="type-body text-muted">You can choose a plan once your scholarship ends.</Text>
        ) : !me.payments_enabled ? (
          <Text className="type-body text-muted">Online payments are not set up yet. You can still use everything in your current plan.</Text>
        ) : (
          <>
            <SegmentedControl
              accessibilityLabel="Billing period"
              value={cycle}
              onChange={setCycle}
              options={[
                { value: "monthly", label: "Monthly" },
                { value: "yearly", label: saving ? `Yearly, save ${saving}%` : "Yearly" },
              ]}
            />
            <View className="gap-3" accessibilityRole="radiogroup" accessibilityLabel="Plan">
              {options.map((p) => (
                <PlanOption
                  key={p.id}
                  plan={p}
                  cycle={cycle}
                  current={!!me.subscription && me.plan?.slug === p.slug}
                  selected={p.slug === plan?.slug}
                  onPress={() => setPicked(p.slug)}
                />
              ))}
            </View>
            <View className="gap-1">
              <Input
                label="Coupon code (optional)"
                value={code}
                onChangeText={(v) => {
                  setCode(v);
                  setCoupon(null);
                }}
                autoCapitalize="characters"
                autoCorrect={false}
                maxLength={40}
                returnKeyType="done"
                onSubmitEditing={() => setCoupon(code.trim().toUpperCase() || null)}
                error={coupon && quote.error ? quote.error.message : undefined}
                hint={deal ? `${deal.coupon_code} takes ${taka(deal.discount_amount)} off.` : undefined}
              />
              {code.trim() && !coupon ? <TextAction label="Apply coupon" onPress={() => setCoupon(code.trim().toUpperCase())} /> : null}
            </View>
            <Text className="type-callout text-muted">One-off payments: nothing renews by itself. Switching plans ends your current plan and starts the new one today.</Text>
          </>
        )}

        <SettingsGroup>
          <SettingsRow icon="receipt-outline" label="Payments and invoices" chevron onPress={() => go("/billing/payments")} />
        </SettingsGroup>
      </ScrollView>

      {canBuy ? (
        <View className="gap-2 bg-card px-4 pt-3" style={{ paddingBottom: insets.bottom + 12 }}>
          <FormError message={start.error?.message} />
          <Button size="lg" onPress={checkout} loading={start.isPending} disabled={!!coupon && quote.isFetching}>
            {`${buyVerb(me, plan)} · ${taka(deal ? deal.amount : listPrice(plan, cycle))}`}
          </Button>
        </View>
      ) : null}
    </View>
  );
}

function CurrentPlan({ me }: { me: BillingMe }) {
  const setCancel = useSetCancel();
  const sub = me.subscription;
  const ends = sub ? formatDay(sub.current_period_end) : null;
  const detail =
    me.institution && (!sub || me.plan?.name === me.institution.plan_name)
      ? `From ${me.institution.institution_name}, until ${formatDay(`${me.institution.ends_on}T12:00:00+06:00`)}`
      : sub?.sponsored
        ? `Scholarship${sub.sponsor ? ` from ${sub.sponsor}` : ""}, until ${ends}`
        : sub
          ? sub.cancel_at_period_end
            ? `Cancelled. Yours until ${ends}`
            : `Paid until ${ends}`
          : "Free forever";

  const confirmCancel = () =>
    Alert.alert("Cancel your plan?", `You keep it until ${ends}, then move to Free.`, [
      { text: "Keep plan", style: "cancel" },
      { text: "Cancel plan", style: "destructive", onPress: () => setCancel.mutate(true) },
    ]);

  return (
    <View className="gap-3 rounded-2xl bg-card p-4">
      <TestBadge show={me.test_mode} />
      <View className="gap-1">
        <Text className="type-label text-muted">Your plan</Text>
        <Text className="type-title text-ink" accessibilityRole="header">
          {me.plan?.name ?? "Free Student"}
        </Text>
        <Text className="type-body text-muted">{detail}</Text>
        <Text className="type-body text-muted">{me.ai_daily_limit} AI Tutor messages a day</Text>
      </View>
      <FormError message={setCancel.error?.message} />
      {sub && !sub.sponsored ? (
        <Button variant="secondary" loading={setCancel.isPending} onPress={sub.cancel_at_period_end ? () => setCancel.mutate(false) : confirmCancel}>
          {sub.cancel_at_period_end ? "Keep plan" : "Cancel plan"}
        </Button>
      ) : null}
    </View>
  );
}

function PlanOption({ plan, cycle, current, selected, onPress }: { plan: Plan; cycle: BillingCycle; current: boolean; selected: boolean; onPress: () => void }) {
  const c = useColors();
  const price = `${taka(listPrice(plan, cycle))} for ${cycle === "yearly" ? "a year" : "a month"}`;
  return (
    <Pressable
      onPress={() => {
        Haptics.selectionAsync().catch(() => undefined);
        onPress();
      }}
      accessibilityRole="radio"
      accessibilityState={{ checked: selected }}
      accessibilityLabel={`${plan.name}, ${price}${current ? ", your plan" : ""}. ${plan.features.map((f) => (f.soon ? `${f.label}, coming soon` : f.label)).join(". ")}`}
      className={cn("gap-3 rounded-2xl p-4 active:opacity-80", selected ? "bg-brand-50" : "bg-card")}
    >
      <View className="flex-row items-start gap-3">
        <View className="flex-1 gap-1">
          <View className="flex-row flex-wrap items-center gap-2">
            <Text className="type-heading text-ink">{plan.name}</Text>
            {current ? <Badge tone="success">Your plan</Badge> : null}
          </View>
          <Text className="type-body font-semibold text-ink">{price}</Text>
        </View>
        <Icon name={selected ? "radio-button-on" : "radio-button-off"} size={24} color={selected ? c.brand700 : c.subtle} />
      </View>
      <View className="gap-2">
        {plan.features.map((f) => (
          <View key={f.label} className="flex-row gap-2">
            <Icon name={f.soon ? "time-outline" : "checkmark"} size={18} color={f.soon ? c.muted : c.brand700} />
            <Text className={cn("type-callout flex-1", f.soon ? "text-muted" : "text-ink")}>{f.soon ? `${f.label} (soon)` : f.label}</Text>
          </View>
        ))}
      </View>
    </Pressable>
  );
}
