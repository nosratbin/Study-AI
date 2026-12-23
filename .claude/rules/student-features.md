---
paths:
  - "backend/app/api/routes/{admin_care,mindcare,planner,projects,public,skills}.py"
  - "backend/app/services/{edu_directory,passport,productivity}.py"
  - "backend/app/models/{activity,growth}.py"
  - "backend/app/data/**/*"
  - "backend/app/{seed_challenges,seed_projects}.py"
  - "backend/scripts/build_edu_data.py"
  - "backend/tests/test_{meta,phase4,productivity}.py"
  - "web/src/app/**/{certificates,mindcare,onboarding,p,passport,planner,projects,scoreboard,support,tracking}/**/*"
  - "web/src/components/passport/**/*"
  - "web/src/components/ui/combobox.tsx"
  - "web/src/lib/edu-directory.ts"
  - "mobile/src/components/auth/edu-directory.ts"
  - "mobile/src/components/home/**/*"
---

# Student features

- **Phase 4 modules**: `growth.py` models (challenges, study tasks, support directory/requests). Routes: `projects.py`, `skills.py` (passport, plus `public_router` for `/api/public/*`), `mindcare.py`, `planner.py`, and `admin_care.py`. Certificates are issued in `services/passport.py` when a course's lessons are all completed.
- **Planner, tracking and scoreboard**: `routes/planner.py` plus `services/productivity.py`. Tasks have an optional `start_time` and copy best-effort to a Google Tasks list "IccheGhuri" (`google.py` `put_task`/`delete_task`, scope `tasks`); a Google failure never blocks the planner. The planner timer logs `work_sessions`. Points come from one table (`productivity.py` constants: tasks, focus minutes, lessons, assessments, with daily caps) and reset each Dhaka Monday. The leaderboard ranks every student in the viewer's audience by first name and last initial. It is computed in memory (marked `shortcut:`). It never reads MindCare.
- **Institution and district suggestions**: `GET /api/meta/institutions?q=&level=` and `/api/meta/districts` (public) search `backend/app/data/*.json` via `services/edu_directory.py`. `python scripts/build_edu_data.py` regenerates the JSON from Wikidata, Hipo and nuhil/bangladesh-geocode. The web `Combobox` (`components/ui/combobox.tsx`) only suggests; any typed value is still saved.
