import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

// A panel pinned below (or above) its trigger gets cut off inside clipping containers on phones (tutor language
// picker 2026-11-19, select clipping 0a09ff0). Positions come from lib/drop-side.ts, which measures first.
const PINNED_PANEL = "/\\b(top|bottom)-full\\b/";
const PINNED_PANEL_MESSAGE =
  "Dropdown panels must not be pinned with top-full/bottom-full: use dropSide() and DROP_CLASS from @/lib/drop-side, which flip the panel when it would be clipped.";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/lib/drop-side.ts"],
    rules: {
      "no-restricted-syntax": [
        "error",
        { selector: `Literal[value=${PINNED_PANEL}]`, message: PINNED_PANEL_MESSAGE },
        { selector: `TemplateElement[value.raw=${PINNED_PANEL}]`, message: PINNED_PANEL_MESSAGE },
      ],
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    // Vendored VengeanceUI registry components (kept as published; not linted).
    "src/components/vengeance/**",
    // Vendored BeUI chat kit (agents + the motion parts it needs), kept as published.
    "src/components/beui/agents/**",
    "src/components/beui/animated-sidebar.tsx",
    "src/components/beui/popover-morph.tsx",
    "src/components/beui/select.tsx",
    // BeUI heat calendar (tracking board) and the motion tooltip it needs.
    "src/components/beui/charts/**",
    "src/components/beui/motion/**",
  ]),
]);

export default eslintConfig;
