---
paths:
  - "backend/app/{catalog,seed,seed_full_courses,seed_opportunities}.py"
  - "backend/app/content/**/*"
  - "backend/scripts/check_library_links.py"
  - "backend/app/api/routes/{admin,careers,courses,opportunities,teacher}.py"
  - "backend/app/services/{careers,course_links,learning,opportunities,roadmap}.py"
  - "backend/app/models/{career,learning}.py"
  - "backend/tests/test_{catalog,full_courses,learning,opportunities}.py"
  - "web/src/app/**/{learn,lessons,opportunities,opportunities-hub,programs,roadmap}/**/*"
  - "web/src/components/{learning,opportunities,opportunities-public,programs}/**/*"
  - "web/src/lib/courses.ts"
  - "mobile/src/app/**/{course,lesson,opportunity}/**/*"
  - "mobile/src/components/{learn,opportunities}/**/*"
---

# Courses and opportunities

- **Opportunities**: student routes (`opportunities.py`) must only use `verified_query()`/`get_verified()` from `app/services/opportunities.py`. Admin CRUD/verify lives in `admin.py` and writes `AuditLog`. The matcher is rule-based (no LLM). `Opportunity.tags` share the course skill vocabulary (`machine-learning`) and link opportunities to courses.
- **Course catalogue**: `app/catalog.py` lists the 25 catalogue courses (skills, digital-library `resources`, and an `outline` for courses without lessons). `seed_catalog` in `seed_full_courses.py` syncs it idempotently: a course gets lessons from `app/content/courses/<slug>.md` once that file exists, otherwise it shows as "Coming soon" (`CourseCard.coming_soon`) with its outline. Old demo courses in `RETIRED_DEMO_SLUGS` are unpublished, not deleted. `services/course_links.py` links a course to projects, careers and verified opportunities by shared tags. The roadmap never makes an empty stage current. `python scripts/check_library_links.py` checks every library URL.
- **Formulas**: lessons and tutor replies may use LaTeX (`$…$` inline, `$$…$$` on its own line; prices like `$5` stay text). The web draws them with KaTeX (`web/src/lib/math.ts`), the app with MathJax (`mobile/src/components/learn/math.ts`), and the Google Docs export keeps the source as code (`lesson_body_html`). The three parsers follow the same rules, so change them together.
