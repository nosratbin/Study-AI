/** Week strip or month grid. One tap picks a day; a dot marks days with tasks (orange: open, green: all done). */
import * as Haptics from "expo-haptics";
import { IconButton, SegmentedControl } from "@/components/ui";
import { cn } from "@/lib/cn";
import { Pressable, Text, View } from "@/tw";
import { addDays, calendarDays, dayTitle, monthTitle, shiftMonth, shortDate, type CalendarView, type DayMark } from "./calendar";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export function Calendar({
  view,
  onView,
  day,
  today,
  marks,
  onDay,
}: {
  view: CalendarView;
  onView: (v: CalendarView) => void;
  day: string;
  today: string;
  marks: Record<string, DayMark>;
  onDay: (iso: string) => void;
}) {
  const days = calendarDays(view, day);
  const step = (n: number) => onDay(view === "week" ? addDays(day, 7 * n) : shiftMonth(day, n));
  return (
    <View className="gap-3">
      <SegmentedControl
        accessibilityLabel="Planner view"
        value={view}
        onChange={onView}
        options={[
          { value: "week", label: "Week" },
          { value: "month", label: "Month" },
        ]}
      />
      <View className="gap-1 rounded-2xl bg-card p-2">
        <View className="flex-row items-center justify-between">
          <IconButton icon="chevron-back" accessibilityLabel={`Previous ${view}`} onPress={() => step(-1)} />
          <Text className="type-body flex-1 text-center font-semibold text-ink" accessibilityLiveRegion="polite">
            {view === "week" ? `${shortDate(days[0])} – ${shortDate(days[6])}` : monthTitle(day)}
          </Text>
          <IconButton icon="chevron-forward" accessibilityLabel={`Next ${view}`} onPress={() => step(1)} />
        </View>
        <View className="flex-row" importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
          {WEEKDAYS.map((w) => (
            <Text key={w} className="type-label flex-1 text-center text-muted" numberOfLines={1}>
              {w}
            </Text>
          ))}
        </View>
        {Array.from({ length: days.length / 7 }, (_, w) => (
          <View key={days[w * 7]} className="flex-row">
            {days.slice(w * 7, w * 7 + 7).map((d) => (
              <DayCell key={d} iso={d} mark={marks[d]} selected={d === day} today={d === today} faded={view === "month" && !d.startsWith(day.slice(0, 7))} onPress={onDay} />
            ))}
          </View>
        ))}
      </View>
    </View>
  );
}

function DayCell({ iso, mark, selected, today, faded, onPress }: { iso: string; mark?: DayMark; selected: boolean; today: boolean; faded: boolean; onPress: (iso: string) => void }) {
  const tasks = mark ? `${mark.total} task${mark.total === 1 ? "" : "s"}, ${mark.open} open` : "no tasks";
  return (
    <Pressable
      onPress={() => {
        Haptics.selectionAsync().catch(() => undefined);
        onPress(iso);
      }}
      accessibilityRole="button"
      accessibilityLabel={`${dayTitle(iso)}${today ? ", today" : ""}: ${tasks}`}
      accessibilityState={{ selected }}
      className={cn("min-h-12 flex-1 items-center justify-center gap-1 rounded-xl py-1.5", selected ? "bg-brand-solid" : "active:bg-muted-bg", faded && "opacity-50")}
    >
      <Text className={cn("type-body", selected ? "font-semibold text-white" : today ? "font-semibold text-brand-700" : "text-ink")}>{Number(iso.slice(8))}</Text>
      <View className={cn("h-1.5 w-1.5 rounded-full", !mark ? "bg-transparent" : selected ? "bg-white" : mark.open ? "bg-brand-500" : "bg-success")} />
    </Pressable>
  );
}
