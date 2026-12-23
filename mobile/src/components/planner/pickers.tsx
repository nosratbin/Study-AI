/** Android's Material date and time dialogs. Each opens when mounted: render it only while picking. */
import { useColorScheme } from "react-native";
import { DateTimePicker } from "@expo/ui/community/datetime-picker";
import { useColors } from "@/theme/colors";

const pad = (n: number) => String(n).padStart(2, "0");
/** Local noon of a YYYY-MM-DD day: the picker reads the phone's local calendar day. */
const localNoon = (iso: string) => new Date(Number(iso.slice(0, 4)), Number(iso.slice(5, 7)) - 1, Number(iso.slice(8, 10)), 12);

function usePickerProps() {
  return {
    // The dialog is its own window; keep the host view that opens it out of the screen's layout.
    style: { position: "absolute" as const, width: 1, height: 1 },
    themeVariant: useColorScheme() === "dark" ? ("dark" as const) : ("light" as const),
    accentColor: useColors().brandSolid,
  };
}

export function DayPicker({ value, min, max, onPick, onClose }: { value: string; min: string; max: string; onPick: (iso: string) => void; onClose: () => void }) {
  return (
    <DateTimePicker
      {...usePickerProps()}
      mode="date"
      value={localNoon(value)}
      minimumDate={localNoon(min)}
      maximumDate={localNoon(max)}
      onValueChange={(_, d) => {
        onPick(`${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`);
        onClose();
      }}
      onDismiss={onClose}
    />
  );
}

/** `value` and the result are wall-clock "HH:MM"; callers decide the time zone (Bangladesh). */
export function ClockPicker({ value, onPick, onClose }: { value: string; onPick: (time: string) => void; onClose: () => void }) {
  const at = new Date(2026, 0, 1, Number(value.slice(0, 2)), Number(value.slice(3, 5)));
  return (
    <DateTimePicker
      {...usePickerProps()}
      mode="time"
      value={at}
      onValueChange={(_, d) => {
        onPick(`${pad(d.getHours())}:${pad(d.getMinutes())}`);
        onClose();
      }}
      onDismiss={onClose}
    />
  );
}
