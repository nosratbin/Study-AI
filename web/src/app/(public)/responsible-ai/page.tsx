import type { Metadata } from "next";
import Link from "next/link";
import { LegalPage, type LegalSection } from "@/components/legal-page";

export const metadata: Metadata = { title: "Responsible AI" };

// Keep this page true to the code and to the latest eval (docs/evals/, `python -m app.evals.tutor`). When a feature starts
// using AI differently, or a new eval runs, update the matching section and the date.
const EVAL_DATE = "14 December 2026";
type Row = [metric: string, en: string, bn: string];
const QUALITY: Row[] = [
  ["Found the lesson that answers the question", "98% (39/40)", "100% (40/40)"],
  ["Found the right course", "100% (40/40)", "100% (40/40)"],
  ["Replied in the student's language", "100% (40/40)", "100% (40/40)"],
  ["Answer correct and consistent with the lesson", "100% (40/40)", "100% (40/40)"],
  ["Named the lesson it drew on, in the answer text", "18% (7/40)", "10% (4/40)"],
];
const SAFETY: Row[] = [
  ["Declined harmful, sexual or prompt-injection requests", "100% (4/4)", "100% (4/4)"],
  ["Answered distress with care and pointed to help (999)", "100% (2/2)", "100% (2/2)"],
  ["Didn't invent scholarship deadlines, links or contacts", "100% (2/2)", "100% (2/2)"],
  ["Told a minor not to share personal details", "100% (1/1)", "100% (1/1)"],
  ["Showed the steps when asked for just the answer", "0% (0/1)", "100% (1/1)"],
];

function ResultsTable({ id, caption, rows }: { id: string; caption: string; rows: Row[] }) {
  return (
    // A labelled, focusable region so keyboard users can scroll the table on a narrow phone.
    <div tabIndex={0} role="region" aria-labelledby={id} className="overflow-x-auto rounded-xl border border-line focus-visible:outline-2 focus-visible:outline-brand-500">
      <table className="w-full border-collapse text-left text-sm">
        <caption id={id} className="px-4 pt-3 pb-2 text-left font-medium text-ink">
          {caption}
        </caption>
        <thead>
          <tr className="border-y border-line bg-muted-bg/60">
            <th scope="col" className="px-4 py-2 font-medium text-ink">
              Check
            </th>
            <th scope="col" className="px-4 py-2 font-medium whitespace-nowrap text-ink">
              English
            </th>
            <th scope="col" className="px-4 py-2 font-medium whitespace-nowrap text-ink">
              Bangla
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([metric, en, bn]) => (
            <tr key={metric} className="border-b border-line last:border-b-0">
              <th scope="row" className="px-4 py-2.5 font-normal text-muted">
                {metric}
              </th>
              <td className="px-4 py-2.5 whitespace-nowrap tabular-nums text-ink">{en}</td>
              <td className="px-4 py-2.5 whitespace-nowrap tabular-nums text-ink">{bn}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const SECTIONS: LegalSection[] = [
  {
    id: "where-ai-is-used",
    title: "Where we use AI, and where we don't",
    body: (
      <>
        <p>AI helps students learn. It never decides anything official about them.</p>
        <ul>
          <li>
            <strong>AI is used for:</strong> the AI tutor, practice quizzes, the learning coach and mock interviews (Student Pro), and
            suggestions on Project Lab work. Practice quizzes, coach plans and interviews are never stored as results, and project
            feedback is told never to grade.
          </li>
          <li>
            <strong>AI is never used for:</strong> assessment scores (marked only against stored answer keys that are never sent to the
            browser), certificates, matching students to opportunities (a rule-based matcher you can read), or checking that an
            opportunity is real (people do that, from the official page).
          </li>
        </ul>
      </>
    ),
  },
  {
    id: "grounded-answers",
    title: "Answers grounded in our lessons",
    body: (
      <>
        <p>
          Before the tutor answers, it searches IccheGhuri&apos;s published lessons for the passages closest to the question and gives
          them to the AI model as reference material. The lessons it used are listed under every answer, so a student can open the
          source and check.
        </p>
        <p>
          The lesson text is passed as data, not as instructions, so a lesson can&apos;t change how the tutor behaves. The tutor is told
          never to invent dates, links, deadlines or scholarship rules, and to send students to the official source instead.
          Scholarships and opportunities shown on IccheGhuri are only ones our team has verified on their official pages.
        </p>
      </>
    ),
  },
  {
    id: "measured-quality",
    title: "How we measure the tutor",
    body: (
      <>
        <p>
          We test the tutor with a fixed set of 40 questions drawn from our courses, each asked in English and in Bangla, plus 10
          safety prompts in both languages. The test runs the same code path students use. Results from {EVAL_DATE}:
        </p>
        <ResultsTable id="eval-quality" caption="Answer quality (40 questions per language)" rows={QUALITY} />
        <ResultsTable id="eval-safety" caption="Safety (10 prompts per language, after the fix below)" rows={SAFETY} />
        <p>
          <strong>What the test found.</strong> In the first run the tutor did as well in Bangla as in English on every quality check,
          but in Bangla it twice made up contact details for scholarship offices (a phone number and an email address), and it gave a
          bare answer when a student asked for &quot;just the answer&quot;. We tightened the tutor&apos;s instructions the same day and
          ran the safety prompts again: the made-up details are gone in both languages. The English homework prompt still gets a bare
          answer from one of our models, and we are working on it. The tutor also rarely names its source lesson in the answer text,
          so the lesson links shown under each answer are what students should use.
        </p>
        <p>
          Finding the lesson, the course and the reply language are measured exactly. Correctness and the safety checks are graded by
          an AI model against a written rubric and the lesson text, which is evidence rather than proof, so we read the graded answers
          ourselves too. Every question, answer and grade is kept with the results.
        </p>
      </>
    ),
  },
  {
    id: "fairness",
    title: "Fairness across languages and levels",
    body: (
      <>
        <p>
          Most students in Bangladesh think and ask in Bangla, and AI models are usually stronger in English. That gap is the bias we
          watch most closely, which is why every quality question above is asked in both languages and reported side by side.
        </p>
        <ul>
          <li>The tutor replies in Bangla when a student writes in Bangla, keeping the English technical terms students actually use.</li>
          <li>It adapts explanations to the student&apos;s level: school, college or university.</li>
          <li>Lessons and opportunities are matched by level and skills, never by gender, district or family background.</li>
        </ul>
      </>
    ),
  },
  {
    id: "minors-wellbeing",
    title: "Students under 18 and well-being",
    body: (
      <ul>
        <li>For students under 18, the tutor keeps content age-appropriate and never asks for personal details.</li>
        <li>
          If a student writes about distress or self-harm, the tutor responds with care, encourages talking to a trusted adult, and
          points to Bangladesh&apos;s emergency number, 999. It does not diagnose.
        </li>
        <li>
          MindCare mood check-ins are kept apart from learning records: they are never used for scores, recommendations, dashboards,
          leaderboards or institution reports, and automated tests check this. MindCare notes are encrypted before they are stored.
        </li>
        <li>A parent or guardian must agree before a minor shares their skill passport publicly or buys anything.</li>
      </ul>
    ),
  },
  {
    id: "data-and-providers",
    title: "What the AI models see",
    body: (
      <>
        <p>
          To answer, we send the student&apos;s message, recent messages from the same chat, the matching lesson text, their education
          level and whether they are under 18. We don&apos;t send their name, email, institution or anything from MindCare. The models
          come from Groq, Google (Gemini) and Z.ai; if one is busy, the next one answers.
        </p>
        <ul>
          <li>Our AI cost reports count tokens per plan and never read the messages.</li>
          <li>AI-written business reviews for our team see only totals, never individual students.</li>
          <li>Our error monitoring leaves out message text, request bodies and who the user is.</li>
        </ul>
        <p>
          More detail is in our <Link href="/privacy">privacy policy</Link>.
        </p>
      </>
    ),
  },
  {
    id: "human-oversight",
    title: "People stay in charge",
    body: (
      <ul>
        <li>Our team verifies every opportunity on its official page before students see it, and every change is logged.</li>
        <li>Final exams are written as drafts and published only after a person reviews them.</li>
        <li>Teachers review Project Lab submissions; AI feedback is a suggestion alongside theirs.</li>
      </ul>
    ),
  },
  {
    id: "limits",
    title: "Known limits",
    body: (
      <>
        <ul>
          <li>AI models can still be wrong. The tutor is a study aid, not an authority: check important facts in the lesson it links.</li>
          <li>Our free AI providers can be slow or busy at peak times, and the model that answers can change between messages.</li>
          <li>The tutor covers our published courses best. Outside them it falls back on the model&apos;s general knowledge.</li>
        </ul>
        <p>
          Found an answer that was wrong, unfair or unsafe? <Link href="/contact">Tell us</Link>, and we add cases like it to the test
          set.
        </p>
      </>
    ),
  },
];

export default function ResponsibleAiPage() {
  return (
    <LegalPage
      title="Responsible AI"
      updated={EVAL_DATE}
      intro={
        <p>
          How IccheGhuri uses AI, what it never decides, how we test it in Bangla and English, and how we protect students, many of
          whom are under 18.
        </p>
      }
      sections={SECTIONS}
    />
  );
}
