# Business & Revenue module: what's left

Status as of 14 December 2026. Phases 1–5 are built. Phases 1–4 came in PR #1 (branch `feature/revenue-module`); Phase 5 is
commit `70c91af` (architecture notes in `.claude/rules/billing.md`, "Course monetization").
This file lists what the original spec asks for that isn't built yet, plus follow-ups found along the way.

## Done (for reference)

| Phase | Built |
|---|---|
| 1. Monetization foundation | Free / Student Plus / Student Pro, monthly and yearly; plan and feature management; checkout through the built-in **test gateway**; subscriptions, upgrades, downgrades, cancellation; invoices; AI Tutor daily limits per plan; guardian consent for minors before buying |
| 2. Business management | Revenue dashboard (MRR, ARR, ARPU, conversion, churn, CAC, LTV, gross profit); expenses; monthly, quarterly and annual P&L reports with CSV; coupons; scholarships; refunds |
| 3. Institutional business | Institution registration and verification, licences (seats, term, payment, renewal, invoices), join codes and invites with consent, institution portal (students, CSV, assignments, analytics), partners and partner-sponsored scholarships |
| 4. Business intelligence | 6-month forecast, subscription movement and retention, AI usage cost by plan, rule-based checks, AI-written business reviews, monthly and quarterly performance reports |
| 5. Course monetization | UNESCO levels on every course; one-off products and entitlements; 5 learning academies (all open), each with a capstone, final exam and certificate (included in Pro or ৳999 once); verified certificates (৳299); paid project evaluations (৳199); advanced assessment tier for Plus; admin Products and Exam review pages |
| Student Plus | Learning analytics page, priority Project Lab reviews, 3 advanced practice tests |
| Student Pro | AI learning coach, AI mock interviews, detailed AI project feedback |

## Not built yet

### Revenue models from the spec

1. **Academy exams**: done. All 9 final exams were published on 24 December 2026; change or withdraw them at /admin/billing/exams.
2. **Premium-only courses**: not planned. Lessons stay free on purpose; academies and certificates are what students pay for.
3. **Advanced practice tests**: 3 are published (Advanced Python, Machine Learning, Data Analysis). Add more in `seed_advanced.py`.
4. **Workshops and training**: live workshops, bootcamps and AI training programmes, with schedules, seats, registration and one-off payments. Not started.
5. **Corporate sponsorships**: partners exist and can fund scholarships, but there is no sponsor-facing report or sponsored cohort programme.
6. **Custom institutional programmes**: institutions can assign existing courses but can't get a custom learning programme.

### Plan features

Every plan feature has shipped; none is marked "coming soon".

### Payments

- **Real payments are off.** Checkout runs on the test gateway; no money moves.
- **aamarPay is the planned provider. It is set up but not built.** The settings (`PAYMENT_PROVIDER=aamarpay`, `AAMARPAY_STORE_ID`,
  `AAMARPAY_SIGNATURE_KEY`, `AAMARPAY_SANDBOX`, `PAYMENT_CALLBACK_BASE_URL`) and the database value exist, but nothing calls aamarPay.
  Choosing it now turns checkout off instead of failing halfway.
- To build it, once there is a merchant account and its official API docs:
  1. Start the hosted-page session in `billing.open_payment` and return aamarPay's page as the checkout URL.
  2. Add the return and notification routes. They carry no authority: confirm status, transaction id, amount and currency with aamarPay
     server-to-server before calling `billing.mark_paid`.
  3. Make `payments_enabled` true when both keys are set, and check aamarPay's minimum amount against `billing.MIN_AMOUNT`.
  4. Test paid, failed, cancelled, tampered amount and refund in the sandbox before setting `AAMARPAY_SANDBOX=false`.
- The Android app has the test checkout only. A Google Play release that sells plans probably needs Play Billing; check the policy first.
- Not built: automatic renewal charges. Students renew by paying again. Recurring billing would need tokenised cards or bKash/Nagad agreements.
- Not built: renewal reminder emails before a plan ends (needs a scheduler; deploys have none today).
- Not built: direct bKash/Nagad integration outside a gateway.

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
