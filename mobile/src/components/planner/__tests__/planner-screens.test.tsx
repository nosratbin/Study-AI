/** The planner list and the add-task form against a mocked API. */
import type { ReactElement } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import NewTaskScreen from "@/app/(app)/planner/new";
import PlannerScreen from "@/app/(app)/planner/index";
import { dhakaDate } from "@/components/home/today";
import { ApiError } from "@/lib/api";
import { router } from "expo-router";

jest.mock("@expo/ui/community/datetime-picker", () => ({ DateTimePicker: () => null }));
jest.mock("@/components/sheet", () => ({ BottomSheet: () => null, ChoiceRow: () => null }));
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

const posts = () => mockApi.mock.calls.filter(([, o]) => o?.method === "POST");
async function open(ui: ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { gcTime: 0 } } });
  await render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}
beforeEach(() => mockApi.mockReset());

const task = {
  id: "t1", title: "Revise algebra", due_on: dhakaDate(), planned_minutes: 30, status: "todo", done_at: null, lesson_id: null, lesson_title: null, notes: null,
  start_time: "16:30:00", google_synced: false,
};

it("keeps the typed task when saving fails, then adds it", async () => {
  mockApi.mockRejectedValueOnce(new ApiError(409, "too_many_tasks", "That's too many open tasks."));
  await open(<NewTaskScreen />);
  await fireEvent.press(screen.getByText("Add to plan"));
  expect(screen.getByText("Use at least 2 characters")).toBeTruthy();
  expect(posts()).toHaveLength(0);

  await fireEvent.changeText(screen.getByLabelText("Task"), "Revise algebra");
  await fireEvent.press(screen.getByText("45 min"));
  await fireEvent.press(screen.getByText("Add to plan"));
  await screen.findByText("That's too many open tasks.");
  expect(screen.getByLabelText("Task").props.value).toBe("Revise algebra");

  mockApi.mockResolvedValueOnce(task);
  await fireEvent.press(screen.getByText("Add to plan"));
  await waitFor(() => expect(router.back).toHaveBeenCalled());
  expect(posts()[1]).toEqual(["/planner/tasks", { method: "POST", body: { title: "Revise algebra", due_on: dhakaDate(), planned_minutes: 45, start_time: null } }]);
});

it("lists the day's tasks and marks one done", async () => {
  mockApi.mockImplementation((path: string, opts?: { method?: string }) => {
    if (opts?.method === "PATCH") return Promise.resolve({ ...task, status: "done" });
    if (path.startsWith("/planner/tasks?")) return Promise.resolve([task]);
    if (path === "/planner/suggestions") return Promise.resolve([]);
    return Promise.reject(new ApiError(500, "x", "x"));
  });
  await open(<PlannerScreen />);
  await fireEvent.press(await screen.findByLabelText("Revise algebra, 16:30, 30 min"));
  await waitFor(() => expect(mockApi).toHaveBeenCalledWith("/planner/tasks/t1", { method: "PATCH", body: { status: "done" } }));
});

it("offers a retry when tasks don't load", async () => {
  mockApi.mockRejectedValue(new ApiError(500, "x", "Server trouble"));
  await open(<PlannerScreen />);
  await screen.findByText("Server trouble");
  expect(screen.getByText("Try again")).toBeTruthy();
});
