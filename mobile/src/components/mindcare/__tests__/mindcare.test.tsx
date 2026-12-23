/** MindCare: the check-in and support request flows against a mocked API. */
import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import MindCareScreen from "@/app/(app)/mindcare/index";
import SupportRequestScreen from "@/app/(app)/mindcare/request";
import { ApiError } from "@/lib/api";
import { breathAt } from "../breathing";

jest.mock("react-native-reanimated", () => {
  const { View } = jest.requireActual("react-native");
  return {
    __esModule: true,
    default: { View },
    ReduceMotion: { System: "system" },
    useReducedMotion: () => true,
    useSharedValue: (v: number) => ({ get: () => v, set: () => undefined }),
    useAnimatedStyle: () => ({}),
    withTiming: () => 0,
    withSpring: () => 0,
    withRepeat: () => 0,
    Easing: { bezier: () => 0, inOut: () => 0, ease: 0 },
  };
});
jest.mock("@react-native-community/netinfo", () => ({ addEventListener: () => () => undefined }));
jest.mock("expo-haptics", () => ({
  selectionAsync: jest.fn(() => Promise.resolve()),
  notificationAsync: jest.fn(() => Promise.resolve()),
  NotificationFeedbackType: { Success: "success" },
}));
jest.mock("react-native-safe-area-context", () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }), SafeAreaView: "SafeAreaView" }));
jest.mock("expo-router", () => ({
  router: { push: jest.fn(), back: jest.fn(), navigate: jest.fn() },
  Stack: { Screen: () => null },
}));
jest.mock("expo-router/react-navigation", () => ({ useHeaderHeight: () => 0 }));
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));
const mockApi = jest.fn();
jest.mock("@/lib/api", () => ({ ...jest.requireActual("@/lib/api"), api: (...args: unknown[]) => mockApi(...args) }));

const posts = () => mockApi.mock.calls.filter(([, o]) => o?.method === "POST");
async function open(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { gcTime: 0 } } });
  await render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}
beforeEach(() => mockApi.mockReset());

const noDirectory = (save: () => Promise<unknown>) =>
  mockApi.mockImplementation((_p: string, o?: { method?: string }) => (o?.method === "POST" ? save() : Promise.reject(new ApiError(500, "x", "x"))));

it("shows the emergency number even when the directory can't load", async () => {
  noDirectory(() => Promise.resolve());
  await open(<MindCareScreen />);
  expect(screen.getByText("Call 999")).toBeTruthy();
});

it("keeps the note when saving fails, then offers support after a low mood", async () => {
  noDirectory(() => Promise.reject(new ApiError(400, "x", "Not saved")));
  await open(<MindCareScreen />);
  await fireEvent.press(screen.getByLabelText("Low"));
  await fireEvent.changeText(screen.getByLabelText("Journal note (optional)"), "Long day");
  await fireEvent.press(screen.getByText("Save check-in"));
  await screen.findByText("Not saved");
  expect(screen.getByLabelText("Journal note (optional)").props.value).toBe("Long day");

  noDirectory(() => Promise.resolve({ id: "1", mood: 2, note: "Long day", tags: [], created_at: "2026-12-24T00:00:00Z", show_support: true }));
  await fireEvent.press(screen.getByText("Save check-in"));
  await screen.findByText("Thanks for being honest about how you feel.");
  expect(posts()[1]).toEqual(["/mindcare/checkin", { method: "POST", body: { mood: 2, tags: [], note: "Long day" } }]);

  await fireEvent.press(screen.getByText("New check-in"));
  await waitFor(() => expect(screen.getByLabelText("Journal note (optional)").props.value).toBe(""));
});

it("asks for a phone number only when phone is chosen", async () => {
  noDirectory(() => Promise.resolve({}));
  await open(<SupportRequestScreen />);
  await fireEvent.changeText(screen.getByLabelText("What would you like help with?"), "I need someone to talk to");
  await fireEvent.press(screen.getByLabelText("Phone"));
  await fireEvent.press(screen.getByText("Send request"));
  await screen.findByText("Enter a valid phone number, or choose email");
  expect(posts()).toHaveLength(0);

  await fireEvent.press(screen.getByLabelText("Email"));
  await fireEvent.press(screen.getByText("Send request"));
  await screen.findByText(/^Sent\. A member of the IccheGhuri support team/);
  expect(posts()[0][1].body).toEqual({ topic: "stress", message: "I need someone to talk to", preferred_contact: "email", phone: null });
});

it("breathes in fours and counts rounds", () => {
  expect([0, 4, 8, 12, 16].map((s) => breathAt(s).label)).toEqual(["Breathe in", "Hold", "Breathe out", "Hold", "Breathe in"]);
  expect(breathAt(18)).toMatchObject({ left: 2, round: 2 });
});
