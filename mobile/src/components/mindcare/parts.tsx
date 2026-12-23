/** Shared MindCare pieces. The wording is the website's; keep the two the same. */
import { Alert, Linking } from "react-native";
import { Button } from "@/components/ui";
import type { SupportDirectory } from "@/lib/types";
import { Text, View } from "@/tw";

export const MOODS = [
  { value: 1, face: "😞", label: "Very low" },
  { value: 2, face: "🙁", label: "Low" },
  { value: 3, face: "😐", label: "Okay" },
  { value: 4, face: "🙂", label: "Good" },
  { value: 5, face: "😄", label: "Great" },
];

export const PRIVACY =
  "Private. Only you can see your check-ins and notes. Notes are encrypted, teachers can't see them, and nothing here affects your courses or scores. MindCare is not a medical service and doesn't give a diagnosis.";

/** Shown until the directory loads, or when it can't: the same number the backend sends. */
const EMERGENCY = { number: "999", label: "National Emergency Service (Bangladesh)" };

/** Open the dialler. The number is shown if the phone can't (e.g. a tablet without calling). */
export function callNumber(number: string) {
  Linking.openURL(`tel:${number.replace(/[^0-9+]/g, "")}`).catch(() => Alert.alert("Couldn't open the dialler", `Call ${number} from any phone.`));
}

export function EmergencyCard({ emergency = EMERGENCY }: { emergency?: SupportDirectory["emergency"] }) {
  return (
    <View className="gap-3 rounded-2xl bg-danger-50 p-4">
      <Text className="type-body text-ink">If you or someone else is in danger right now, call {emergency.label}.</Text>
      <Button variant="danger" icon="call" onPress={() => callNumber(emergency.number)}>
        {`Call ${emergency.number}`}
      </Button>
    </View>
  );
}
