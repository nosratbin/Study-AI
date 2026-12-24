# IccheGhuri demo script

A 12-minute walkthrough of the live site, https://iccheghuri.tech. It follows one student, Ayesha, a college student in Dhaka, from sign-up to a shareable skill passport, then switches to the teacher and admin views.

## The day before

- [ ] Open the site and sign in once. The Supabase free tier pauses a project after about a week without traffic, and the first request after a pause is slow.
- [ ] Check `https://iccheghuri.tech/api/health`. Every integration you plan to show must say configured: database, AI (Groq/Gemini), email, Google.
- [ ] Prepare three accounts on the live site. Demo `@demo.iccheghuri.local` accounts are blocked in production.
  - **Student**: a fresh email you can open on stage, for the verification code. Or register it the day before and skip step 1.
  - **Teacher**: a verified teacher (apply at `/teach`, then Admin → Teacher applications → approve).
  - **Admin**: your own account, promoted in Supabase with `UPDATE users SET role='admin' WHERE email='…'`.
- [ ] As the student, finish one lesson and take one assessment ahead of time, so the dashboard, roadmap and passport have data.
- [ ] Academy final exams are published (24 Dec 2026). To change or withdraw one, use Admin → Revenue → Exam review.
- [ ] Have a second tab open on the student's public passport link, in a private window.
- [ ] Phone hotspot ready in case the venue Wi-Fi blocks anything.

## The walkthrough

| # | Time | Show | Say |
|---|---|---|---|
| 1 | 0:00 | Home page, then **Register**. Fill in level "College", institution (type a few letters to show the suggestions), district. Enter the 6-digit code from the email. | Students sign up in a minute. Minors need a guardian before they can pay for anything. |
| 2 | 1:00 | **Onboarding** goals and interests, then the **Dashboard**. | The dashboard builds itself from the student's level and goals. |
| 3 | 2:00 | **Learning Center** → a course (e.g. Python OOP): show the module headings and the UNESCO level badge. Open a lesson and mark it complete. | Every lesson is free. The level badge maps each course to the UNESCO AI competency framework. |
| 4 | 3:00 | **AI Tutor**. Ask in Bangla: "পাইথনে ক্লাস কী?" Then ask for a practice quiz. | The tutor answers in Bangla or English at the student's level, grounded in our own lessons. Practice quizzes are never stored as grades. |
| 5 | 4:30 | **Assessment** → take a short one → results with the answer review. | Official scores come only from stored answer keys. The AI never grades. |
| 6 | 5:30 | **Roadmap** and **Career Navigator**. | The roadmap shows the next step, and careers link back to the courses that lead there. |
| 7 | 6:15 | **Opportunities**. Open one and show its source note. | Every scholarship here was checked on its official page by an admin. We never invent deadlines. |
| 8 | 7:00 | **Google Workspace**: connect, then save a lesson note to Drive or add a study session to Calendar. | Optional: only if Google is configured on `/api/health`. |
| 9 | 7:45 | **Project Lab** → a challenge → submit a GitHub link. **Study Planner** and **MindCare** in one sentence each. | MindCare data is encrypted and never read by any academic or teacher view. |
| 10 | 8:30 | **Skill Passport** → tick **Public** on the project → **Turn on sharing** → copy the link → show it in the private window. | A student can share verified skills with an employer without an account. |
| 11 | 9:15 | Switch to the **teacher**: Project reviews → score the submission. Back as the student: the passport shows the reviewed project. | Teachers review work. Paid evaluations go first in the queue. |
| 12 | 10:00 | **Plans & billing** → Student Plus → checkout on the test gateway → invoice. **Academies** → an academy page. | Payments run on a test gateway until a real payment provider is connected. No money moves today. |
| 13 | 11:00 | Switch to the **admin**: Teacher applications, Revenue dashboard (MRR, P&L), Institutions, Verify opportunities, Audit log. | Nobody becomes a teacher alone: they give a work email, a staff page or an EIIN, and an admin confirms the job before approving. Every admin action is logged. |
| 14 | 11:45 | Close on the dashboard. | |

## If something fails

- **"AI is busy"**: the free AI quotas are per minute. Wait 30 seconds, or move on and come back. Have a screenshot of a good tutor answer ready.
- **No verification email**: check spam. The fallback is to use the student registered the day before.
- **Google connect fails**: skip step 8. It is optional.
- **Site is slow on the first load**: Supabase woke up from a pause. Refresh once.

## Not to claim on stage

- Real payments. Checkout uses the test gateway.
- The Android app, unless you have the APK installed on the phone you're showing.
