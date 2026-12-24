import type { NextConfig } from "next";
import { withSentryConfig } from "@sentry/nextjs/config";

// The browser always calls same-origin /api/*; Next proxies it to FastAPI so the
// backend's httpOnly auth cookies are first-party.
const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  experimental: {
    // The /api rewrite proxy gives up after 30s by default, but a tutor reply (RAG + Gemini with model fallbacks) can
    // take longer: the backend saved the answer while the browser was told the request failed.
    proxyTimeout: 120_000,
  },
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
  // Nobody links to these, but staff type them: both home pages live at /dashboard.
  async redirects() {
    return ["/admin", "/teacher"].map((source) => ({ source, destination: "/dashboard", permanent: false }));
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains" }, // browsers ignore it on http://localhost
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "X-Frame-Options", value: "DENY" },
          // No script-src: pages are prerendered, so a nonce can't be set per request. These still stop framing, plugins,
          // a changed <base>, and forms posting to another site.
          { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'self'; form-action 'self'" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        ],
      },
    ];
  },
};

export default withSentryConfig(nextConfig, {
  org: "vocaloid",
  project: "iccheghuri-web",
  // Source maps upload only when the token is set (Vercel build env); never commit it.
  authToken: process.env.SENTRY_AUTH_TOKEN,
  widenClientFileUpload: true,
  silent: !process.env.CI,
});
