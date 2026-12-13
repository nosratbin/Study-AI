# Business & Revenue module: what's left

Status as of 14 December 2026. Phases 1–5 are built. Phases 1–4 came in PR #1 (branch `feature/revenue-module`); Phase 5 is
commit `70c91af` (architecture notes in `CLAUDE.md`, "Course monetization").
This file lists what the original spec asks for that isn't built yet, plus follow-ups found along the way.

## Done (for reference)

| Phase | Built |
|---|---|
| 1. Monetization foundation | Free / Student Plus / Student Pro, monthly and yearly; plan and feature management; checkout through the built-in **test gateway** (SSLCommerz sandbox code ready); subscriptions, upgrades, downgrades, cancellation; invoices; AI Tutor daily limits per plan; guardian consent for minors before buying |
| 2. Business management | Revenue dashboard (MRR, ARR, ARPU, conversion, churn, CAC, LTV, gross profit); expenses; monthly, quarterly and annual P&L reports with CSV; coupons; scholarships; refunds |
| 3. Institutional business | Institution registration and verification, licences (seats, term, payment, renewal, invoices), join codes and invites with consent, institution portal (students, CSV, assignments, analytics), partners and partner-sponsored scholarships |
| 4. Business intelligence | 6-month forecast, subscription movement and retention, AI usage cost by plan, rule-based checks, AI-written business reviews, monthly and quarterly performance reports |
| 5. Course monetization | UNESCO levels on every course; one-off products and entitlements; 5 learning academies (3 open), each with a capstone, final exam and certificate (included in Pro or ৳999 once); verified certificates (৳299); paid project evaluations (৳199); advanced assessment tier for Plus; admin Products and Exam review pages |

## Not built yet

### Revenue models from the spec

1. **Academy content still to write**:
   - Data Science and Web Development show as "Coming soon" until their courses have lessons.
   - Exam drafts must be reviewed and published by an admin at /admin/billing/exams.
2. **Premium-only courses**: not planned. Lessons stay free on purpose; academies and certificates are what students pay for.
3. **Advanced practice tests**: the tier and its Plus gating exist, but no test is written. Write some, mark them
   `advanced`, publish them, then switch off "soon" for Plus's "Advanced assessments".
4. **Workshops and training**: live workshops, bootcamps and AI training programmes, with schedules, seats, registration and one-off payments. Not started.
5. **Corporate sponsorships**: partners exist and can fund scholarships, but there is no sponsor-facing report or sponsored cohort programme.
6. **Custom institutional programmes**: institutions can assign existing courses but can't get a custom learning programme.

### Plan features still marked "coming soon"

| Plan | Feature | Needs |
|---|---|---|
| Student Plus | Personalised learning analytics | Student-facing analytics page gated by plan |
| Student Plus | Advanced assessments | Tier and gating are built; needs advanced tests written |
| Student Plus | Priority Project Lab reviews | Review queue ordering by plan |
| Student Pro | AI learning coach | Coach mode for the AI Tutor |
| Student Pro | AI mock interviews | Interview flow on top of `llm.py` |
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

### Business intelligence follow-ups

- **AI costs are unknown until bills are recorded.** Add the monthly Groq, Gemini and Z.ai bills as "AI API" expenses (they're free tiers now, so ৳0 is accurate), or set the estimated rate on the AI costs page.
- **The forecast needs about 3 months of real payments** before it's more than a rough guide.
- **CAC needs marketing spend** recorded as "Marketing" expenses.
- Optional: email the monthly performance report to admins on the 1st (needs a scheduler; deploys have none today).
- Optional: per-institution profitability (licence revenue vs. AI usage by its students).

### Operations

- Run `alembic upgrade head` on the live database after each new migration (deploys never migrate).
- Production hardening still open (from the phase 6 security review): rate limits are counted in memory, so on Vercel each
  instance has its own counters; guest students get the full 200 AI messages a day; no CSP/HSTS headers; test-gateway
  payments are counted as revenue while `PAYMENT_PROVIDER=test`.
- PR #1 still needs the upstream owner's review and merge. Its title and description should say phases 1–4.
- `gh` isn't installed, so PR text must be edited on GitHub by hand (or install it with `brew install gh && gh auth login`).
