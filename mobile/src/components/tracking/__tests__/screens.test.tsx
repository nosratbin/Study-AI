/** The tracking board and scoreboard screens against a mocked API. */
import type { ReactElement } from "react";
import { Alert } from "react-native";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import ScoreboardScreen from "@/app/(app)/scoreboard";
import TrackingScreen from "@/app/(app)/tracking";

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
  useLocalSearchParams: () => ({}),
}));
jest.mock("expo-router/react-navigation", () => ({ useHeaderHeight: () => 0 }));
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));
const mockApi = jest.fn();
jest.mock("@/lib/api", () => ({ ...jest.requireActual("@/lib/api"), api: (...args: unknown[]) => mockApi(...args) }));

async function open(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { gcTime: 0 } } });
  await render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}
beforeEach(() => mockApi.mockReset());


const week = { score: 10, tasks_done: 2, focus_minutes: 25, lessons_completed: 1 };

it("shows a day's score when tapped and removes a session after confirming", async () => {
  mockApi.mockImplementation((_p: string, o?: { method?: string }) =>
    Promise.resolve(
      o?.method === "DELETE"
        ? undefined
        : {
            days: [{ ...week, day: "2026-12-23", assessments_taken: 0 }, { score: 0, tasks_done: 0, focus_minutes: 0, lessons_completed: 0, assessments_taken: 0, day: "2026-12-24" }],
            current_streak: 1, best_streak: 4, this_week: week, last_week: week, sessions: [{ id: "s1", started_at: "2026-12-23T10:00:00Z", minutes: 25, task_title: null }],
          },
    ),
  );
  const alert = jest.spyOn(Alert, "alert").mockImplementation((_t, _m, buttons) => buttons?.[1].onPress?.());
  await open(<TrackingScreen />);
  await screen.findByText("Thu 24 Dec: 0 points");
  await fireEvent.press(screen.getByLabelText("Wed 23 Dec: 10 points"));
  expect(screen.getByText("Wed 23 Dec: 10 points")).toBeTruthy();
  await fireEvent.press(screen.getByLabelText("Remove the 25 minute session"));
  await waitFor(() => expect(mockApi).toHaveBeenCalledWith("/planner/sessions/s1", { method: "DELETE" }));
  alert.mockRestore();
});

it("shows the ranking with the student's own row, then achievements", async () => {
  mockApi.mockResolvedValue({
    week_start: "2026-12-21", my_score: 5, my_rank: 21, leaderboard: [{ rank: 1, name: "Ayesha R.", score: 90, me: false }],
    achievements: [{ key: "a", title: "First step", description: "Finish a task", earned: false, progress: 0, goal: 1 }],
    lifetime: { tasks: 3 }, rules: ["10 points for a task"],
  });
  await open(<ScoreboardScreen />);
  await screen.findByText("Ayesha R.");
  expect(screen.getByText("You are #21 with 5 points.")).toBeTruthy();
  await fireEvent.press(screen.getByText("Achievements 0/1"));
  await screen.findByText("First step");
  expect(screen.getByText("0 / 1")).toBeTruthy();
});
