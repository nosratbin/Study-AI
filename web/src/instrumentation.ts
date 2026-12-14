import * as Sentry from "@sentry/nextjs";

// One init for the Node and Edge runtimes; Next only proxies /api to FastAPI, which reports its own errors.
export function register() {
  Sentry.init({
    dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
    environment: process.env.NODE_ENV,
    tracesSampleRate: process.env.NODE_ENV === "development" ? 1.0 : 0.1,
    dataCollection: { userInfo: false, httpBodies: [], cookies: false },
  });
}

// Errors from Server Components and route handlers
export const onRequestError = Sentry.captureRequestError;
