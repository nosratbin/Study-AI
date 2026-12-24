---
paths:
  - "web/**/*"
  - "brand/**/*"
---

# Web

- **Web**:
  - Next.js 16 with `cacheComponents` on. **Read `web/node_modules/next/dist/docs/` before using Next APIs**, because this version differs from older Next.js (e.g. `middleware` → `proxy`, async request APIs).
  - `next.config.ts` rewrites `/api/*` to `BACKEND_URL`, so the browser only calls same-origin `/api` through `src/lib/api.ts`, which auto-refreshes on a 401.
  - Authenticated pages are client components behind `RequireAuth`/`AppShell` (`src/components/layout/app-shell.tsx`). Route groups: `(public)`, `(auth)`, `(setup)` (onboarding), `(app)`.
  - Design tokens are in `src/app/globals.css` `@theme` (brand orange `#F97316`). Shared UI is in `src/components/ui/index.tsx`. The spec is in `docs/DESIGN_SYSTEM.md`.
  - Brand: the product was renamed from LEARN AI to IccheGhuri. `python brand/src/build.py` regenerates the outlined logo masters in `brand/logo/` (the guide is `brand/brand-guide.html`, built by `brand/src/guide.py`). The web app uses copies in `web/public/brand/` through `Logo` in `components/ui`, plus `src/app/icon.svg`, `apple-icon.png`, `favicon.ico` and `manifest.ts`. After rebuilding, copy the changed SVGs over. A few internal keys keep the old prefix on purpose: the `la_*` cookies, the dev data-key seed in `core/crypto.py` and the Drive `learnai_lesson` property.
  - `src/components/vengeance/` is the vendored VengeanceUI registry (all components, lint-ignored). Its shadcn vars map to the brand in `globals.css`. Use `bg-muted-bg` for shadcn's muted background, because `text-muted` is our secondary text colour. `dark:` only applies under a `.dark` ancestor.
  - `(app)/layout.tsx` wraps everything in `<Suspense>`, because with `cacheComponents` the `usePathname`/`useParams`/`useSearchParams` hooks suspend on dynamic routes and the build fails without a boundary. It also sets `title: null`: `AppShell` renders the page `<title>` from the nav label, and a second default title would win at random.
  - Next keeps the last few pages alive with their state (`node_modules/next/dist/docs/01-app/02-guides/preserving-ui-state.md`): effects run again on return, `useState`/`useRef` don't reset. A page that finishes something once (sign-in, a test) exports `fresh(Page)` (`src/lib/fresh.tsx`); a form that navigates on success closes itself first; a button that leaves the site uses `useBusy()` (`src/lib/use-busy.ts`). Load page data with `useApi`. Signing out is `logout()` from `useAuth`, which does a full page load so the next person gets nothing of the last one's.
  - A form that holds typed text and can be closed or swapped uses `useUnsaved()` (`src/lib/use-unsaved.ts`). Dates sent as a day come from `dhakaToday()` (`src/lib/types.ts`), never `toISOString()` of now.
  - `.grid` gets `minmax(0, 1fr)` in `globals.css`' base layer, so a grid with only `lg:grid-cols-*` can't push a phone page sideways. Don't add `grid-cols-1` for that.
