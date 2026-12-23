---
paths:
  - "backend/**/*"
  - "web/**/*"
  - "mobile/**/*"
---

# Shared by the backend and its clients

- **One FastAPI backend** serves both web and the Expo app in `mobile/` (see `mobile/AGENTS.md`). All routes are under `/api` (`app/main.py`), with one router per module in `app/api/routes/`.
- **Errors** always use the shape `{"error": {code, message, request_id, details?}}` (`app/core/errors.py`). Raise `ApiError(status, code, message)`. The web `ApiError.fieldErrors()` maps validation `details` onto form fields.
- **Module availability**: unreleased modules show as disabled nav items. Flip `available` in `NAV`/`BOTTOM` (`app-shell.tsx`) and `MODULES`/`CURRENT_PHASE` (`backend/app/services/dashboard.py`) when a phase ships.
- **Client and server validation**: they are mirrored. `web/src/lib/validation.ts` (zod) must match the backend Pydantic schemas: password rules and the minor rule `currentYear - birth_year <= 18`.
