# Business & Revenue module: what's left

Status as of 13 December 2026. Phases 1–4 of the spec's roadmap are built (PR #1, branch `feature/revenue-module`).
This file lists what the original spec asks for that isn't built yet, plus follow-ups found along the way.

## Done (for reference)

| Phase | Built |
|---|---|
| 1. Monetization foundation | Free / Student Plus / Student Pro, monthly and yearly; plan and feature management; checkout through the built-in **test gateway** (SSLCommerz sandbox code ready); subscriptions, upgrades, downgrades, cancellation; invoices; AI Tutor daily limits per plan; guardian consent for minors before buying |
| 2. Business management | Revenue dashboard (MRR, ARR, ARPU, conversion, churn, CAC, LTV, gross profit); expenses; monthly, quarterly and annual P&L reports with CSV; coupons; scholarships; refunds |
| 3. Institutional business | Institution registration and verification, licences (seats, term, payment, renewal, invoices), join codes and invites with consent, institution portal (students, CSV, assignments, analytics), partners and partner-sponsored scholarships |
| 4. Business intelligence | 6-month forecast, subscription movement and retention, AI usage cost by plan, rule-based checks, AI-written business reviews, monthly and quarterly performance reports |

## Not built yet

### Revenue models from the spec

1. **Learning academies (paid)**: Python, AI & ML, Web Development, Data Science, Career Preparation.
   - Group catalogue courses into academies and decide which plan (Pro) or one-off price unlocks each.
   - Needs: an `academies` model or a course `tier`, access checks on lessons, and "Pro" labels in the catalogue.
   - Student Pro lists "Learning academies" as *coming soon* until this ships.
2. **Premium courses and course monetization**: individual paid courses or premium-only courses. Nothing gates a course by plan today.
3. **Certification and assessment revenue**: optional paid skill assessments, paid project evaluation, and verified certificates.
   - Certificates are free today (issued when every lesson is done). A paid "verified" layer needs a product, a checkout for one-off items (checkout only sells plans now) and a verification page.
4. **Workshops and training**: live workshops, bootcamps and AI training programmes, with schedules, seats, registration and one-off payments. Not started.
5. **Corporate sponsorships**: partners exist and can fund scholarships, but there is no sponsor-facing report or sponsored cohort programme.
6. **Custom institutional programmes**: institutions can assign existing courses but can't get a custom learning programme.

### Plan features still marked "coming soon"

| Plan | Feature | Needs |
|---|---|---|
| Student Plus | Personalised learning analytics | Student-facing analytics page gated by plan |
| Student Plus | Advanced assessments | Assessment `tier` and gating |
| Student Plus | Priority Project Lab reviews | Review queue ordering by plan |
| Student Pro | AI learning coach | Coach mode for the AI Tutor |
| Student Pro | AI mock interviews | Interview flow on top of `llm.py` |
| Student Pro | Learning academies | See item 1 above |
| Student Pro | Detailed project feedback | Longer AI or teacher feedback for Pro |

Flip `soon` in `backend/app/seed_plans.py` and re-run it against the live database when each one ships.

### Payments

- **Real payments are off.** Checkout runs on the test gateway; no money moves.
- Going live needs an SSLCommerz merchant account and these settings in the server environment:
  - `PAYMENT_PROVIDER=sslcommerz`
  - `SSLCOMMERZ_STORE_ID` and `SSLCOMMERZ_STORE_PASSWORD`
  - `SSLCOMMERZ_SANDBOX=false`
- First test the full flow in the sandbox, including IPN validation and a refund in the merchant panel.
- Not built: automatic renewal charges. Students renew by paying again. Recurring billing would need tokenised cards or bKash/Nagad agreements.
- Not built: renewal reminder emails before a plan ends (needs a scheduler; deploys have none today).
- Not built: direct bKash/Nagad integration outside SSLCommerz.

### Spec items done differently

- **Tables `usage_records` and `revenue_records`**: not created. AI usage is counted from `ai_messages`, and revenue from `payments` and `institution_licenses`, so there is one source of truth. Add them only if numbers must be frozen at month end.
- **`POST /api/payments`**: not a separate endpoint. `POST /api/subscriptions` starts checkout, and payments are confirmed by the gateway callbacks and `POST /api/payments/webhook`.
- **UNESCO AI Competency Framework (Understand / Apply / Create)**: not mapped to courses yet. Tag each catalogue course with a level and show it on the roadmap and in academies.

### Business intelligence follow-ups

- **AI costs are unknown until bills are recorded.** Add the monthly Groq, Gemini and Z.ai bills as "AI API" expenses (they're free tiers now, so ৳0 is accurate), or set the estimated rate on the AI costs page.
- **The forecast needs about 3 months of real payments** before it's more than a rough guide.
- **CAC needs marketing spend** recorded as "Marketing" expenses.
- Optional: email the monthly performance report to admins on the 1st (needs a scheduler; deploys have none today).
- Optional: per-institution profitability (licence revenue vs. AI usage by its students).

### Operations

- Run `alembic upgrade head` on the live database after each new migration (deploys never migrate).
- PR #1 still needs the upstream owner's review and merge. Its title and description should say phases 1–4.
- `gh` isn't installed, so PR text must be edited on GitHub by hand (or install it with `brew install gh && gh auth login`).
