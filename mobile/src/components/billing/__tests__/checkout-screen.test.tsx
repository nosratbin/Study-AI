/** The test checkout against a mocked API: it says it's a test, posts the chosen outcome once, and shows the result. */
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import CheckoutScreen from "@/app/(app)/billing/checkout/[tran]";
import { ApiError } from "@/lib/api";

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
  router: { dismissTo: jest.fn(), replace: jest.fn() },
  Stack: { Screen: () => null },
  useLocalSearchParams: () => ({ tran: "IG1" }),
}));
const mockApi = jest.fn();
jest.mock("@/lib/api", () => ({ ...jest.requireActual("@/lib/api"), api: (...args: unknown[]) => mockApi(...args) }));

const payment = {
  id: "1", tran_id: "IG1", plan_name: "Student Plus", product_slug: null, billing_cycle: "monthly", amount: 199, list_amount: 199, discount_amount: 0, coupon_code: null,
  currency: "BDT", provider: "test", status: "initiated", method: null, failure_reason: null, created_at: "2026-12-24T00:00:00Z", paid_at: null, refunded_at: null,
  refund_reason: null, invoice_id: null,
};

async function open(complete: () => Promise<unknown>) {
  mockApi.mockReset();
  mockApi.mockImplementation((_path: string, opts?: { method?: string }) => (opts?.method === "POST" ? complete() : Promise.resolve(payment)));
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { gcTime: 0 } } });
  await render(
    <QueryClientProvider client={client}>
      <CheckoutScreen />
    </QueryClientProvider>,
  );
  await screen.findByText("Pay ৳199 (test)");
}
const posts = () => mockApi.mock.calls.filter(([, o]) => o?.method === "POST");

it("is labelled as a test and pays", async () => {
  await open(() => Promise.resolve({ ...payment, status: "paid", invoice_id: "inv1" }));
  expect(screen.getByText("Test payment · no real money")).toBeTruthy();
  await fireEvent.press(screen.getByText("Pay ৳199 (test)"));
  await screen.findByText("You're on Student Plus");
  expect(screen.getByText("View invoice")).toBeTruthy();
  expect(posts()).toEqual([["/payments/IG1/test-complete", { method: "POST", body: { outcome: "paid" } }]]);
});

it("shows a cancelled payment as not charged, with no invoice", async () => {
  await open(() => Promise.resolve({ ...payment, status: "canceled" }));
  await fireEvent.press(screen.getByText("Cancel"));
  await screen.findByText("You cancelled the payment");
  expect(screen.queryByText("View invoice")).toBeNull();
});

it("shows the backend's reason and stays on checkout when paying is refused", async () => {
  await open(() => Promise.reject(new ApiError(403, "guardian_consent_required", "A parent or guardian needs to agree.")));
  await fireEvent.press(screen.getByText("Pay ৳199 (test)"));
  await screen.findByText("A parent or guardian needs to agree.");
  await waitFor(() => expect(screen.getByText("Pay ৳199 (test)")).toBeTruthy());
});
