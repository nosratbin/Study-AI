import * as Sentry from "@sentry/nextjs";

Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NODE_ENV,
  tracesSampleRate: process.env.NODE_ENV === "development" ? 1.0 : 0.1,
  // Students include minors: no identity data, no request/response bodies (tutor messages) or cookies, and Replay only for
  // sessions that hit an error, with all text, inputs and media masked (stated here so nobody loosens them by accident).
  dataCollection: { userInfo: false, httpBodies: [], cookies: false },
  integrations: [Sentry.replayIntegration({ maskAllText: true, maskAllInputs: true, blockAllMedia: true })],
  replaysSessionSampleRate: 0,
  replaysOnErrorSampleRate: 1.0,
});

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart;
