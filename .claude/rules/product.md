# Product rules that constrain code

- Assessment scores come only from stored answer keys (`assessment_questions.correct_option`, never sent to students). The LLM must not produce official scores.
- Only `verification_status == verified` opportunities are shown to students. Never invent scholarships, deadlines or application URLs. The only seeded ones are in `app/seed_opportunities.py`, each read on its official page (date and finding in `source_note`); unannounced dates stay `deadline=None`. An entry with something still to confirm is seeded `unverified` with a note, and so are the helplines in `app/seed_support.py`: an admin rings the number before verifying.
- MindCare tables (`mood_checkins`) must never be read by academic or dashboard code (there is a test for this).
- Seeded demo content is flagged `is_demo=True` and labelled "Demo" in the UI. Full courses are the exception: `app/seed_full_courses.py` loads real lessons from `app/content/courses/<slug>.md` (`@module` / `@lesson Title | minutes` markers) with `is_demo=False`. Lessons have an optional `module` heading that groups them on the course page.
- Deploys never migrate or seed: `app.serve` only starts the server. After adding a migration or seed content, run `alembic upgrade head`, `python -m app.seed` and `python -m app.services.rag` against the live database (local config points at it). Re-run rag after a Gemini 429; finished lessons are skipped.
- API keys (Gemini, Google OAuth secrets) stay server-side only. Google tokens are stored encrypted in `google_connections`.
- Don't claim an integration works until it has been configured and tested. `/api/health` reports which integrations are configured.
