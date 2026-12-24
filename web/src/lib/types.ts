export type Role = "student" | "teacher" | "admin";
export type EducationLevel = "school" | "college" | "university";
export type Language = "en" | "bn";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  avatar_url: string | null;
  onboarding_completed: boolean;
  /** A one-click competition guest. Teacher and admin guests are read-only. */
  is_guest?: boolean;
  /** False for Google-only accounts and guests: there is no password to change. */
  has_password?: boolean;
  created_at: string;
}

export interface StudentProfile {
  education_level: EducationLevel | null;
  institution: string | null;
  class_or_year: string | null;
  district: string | null;
  birth_year: number | null;
  is_minor: boolean;
  guardian_consent_given: boolean;
  preferred_language: Language;
  interests: string[];
  goals: string | null;
  onboarding_completed: boolean;
  recommended_level: EducationLevel | null;
}

export interface CourseCard {
  id: string;
  title: string;
  slug: string;
  description: string;
  level: EducationLevel;
  estimated_hours: number;
  lesson_count: number;
  completed_lessons: number;
  percent: number;
  is_demo: boolean;
  /** No lessons yet, only an outline. */
  coming_soon?: boolean;
  /** UNESCO AI Competency Framework level. */
  competency?: Competency | null;
}

export interface Dashboard {
  greeting_name: string;
  education_level: EducationLevel | null;
  preferred_language: Language;
  stats: {
    lessons_completed: number;
    courses_in_progress: number;
    courses_completed: number;
    assessments_taken: number;
    latest_score_percent: number | null;
    saved_opportunities: number;
    unread_notifications: number;
    /** Missed test questions to look at again today. */
    review_due: number;
  };
  continue_learning: {
    course_id: string;
    course_title: string;
    lesson_id: string;
    lesson_title: string;
    duration_min: number;
  } | null;
  recommended_courses: CourseCard[];
  upcoming_deadlines: { opportunity_id: string; title: string; deadline: string; official_url: string }[];
  modules: { key: string; title: string; available: boolean; phase: number }[];
}

export const LEVELS: { value: EducationLevel; label: string; tag: string; blurb: string }[] = [
  { value: "school", label: "School", tag: "Beginner", blurb: "Classes 6–10. Discover what AI is, think logically and take first steps in coding." },
  { value: "college", label: "College", tag: "Intermediate", blurb: "HSC level. Python, data and AI fundamentals with hands-on mini projects." },
  { value: "university", label: "University", tag: "Professional", blurb: "Machine learning, deep learning and portfolio-grade AI projects." },
];

/* ---------- Phase 2: learning, assessments, AI tutor ---------- */

export type ProgressStatus = "not_started" | "in_progress" | "completed";

export interface LessonSummary {
  id: string;
  title: string;
  module: string | null;
  order_index: number;
  duration_min: number;
  status: ProgressStatus;
}

export interface OutlineModule {
  module: string;
  lessons: string[];
}

export type LibraryKind = "course" | "docs" | "book" | "video" | "tool" | "data" | "activity" | "article";

export interface LibraryItem {
  title: string;
  url: string;
  source: string;
  kind: LibraryKind | string;
}

export interface RelatedLink {
  id: string;
  slug: string | null;
  title: string;
  detail: string | null;
}

export interface CourseDetail extends CourseCard {
  category: string;
  lessons: LessonSummary[];
  outline: OutlineModule[];
  skills: string[];
  resources: LibraryItem[];
  related_projects: RelatedLink[];
  related_careers: RelatedLink[];
  related_opportunities: RelatedLink[];
}

export interface Lesson {
  id: string;
  title: string;
  module: string | null;
  content_md: string;
  order_index: number;
  duration_min: number;
  colab_url: string | null;
  status: ProgressStatus;
  course_id: string;
  course_slug: string;
  course_title: string;
  course_level: EducationLevel;
  is_demo: boolean;
  lesson_number: number;
  lesson_count: number;
  prev_lesson_id: string | null;
  next_lesson_id: string | null;
}

export interface ProgressResult {
  lesson_id: string;
  course_id: string;
  status: ProgressStatus;
  course_percent: number;
  next_lesson_id: string | null;
}

export interface NextLesson {
  course_id: string;
  course_title: string;
  lesson_id: string;
  lesson_title: string;
  duration_min: number;
}

export type StageStatus = "completed" | "current" | "upcoming";

export interface RoadmapStage {
  key: string;
  title: string;
  description: string;
  status: StageStatus;
  percent: number;
  skipped_by_assessment: boolean;
  courses: CourseCard[];
  next_lesson: NextLesson | null;
}

export interface Roadmap {
  education_level: EducationLevel | null;
  overall_percent: number;
  current_stage: string | null;
  stages: RoadmapStage[];
}

export interface AssessmentCard {
  id: string;
  title: string;
  topic: string;
  level: EducationLevel | null;
  is_placement: boolean;
  is_demo: boolean;
  question_count: number;
  time_limit_min: number | null;
  attempts: number;
  best_percent: number | null;
  last_result_id: string | null;
  in_progress_attempt_id: string | null;
  tier: "basic" | "advanced";
  /** Advanced test the student's plan doesn't include. */
  locked: boolean;
}

export interface Question {
  id: string;
  prompt: string;
  options: string[];
  topic_tag: string;
}

export interface Attempt {
  attempt_id: string;
  assessment_id: string;
  title: string;
  topic: string;
  is_placement: boolean;
  is_demo: boolean;
  started_at: string;
  expires_at: string | null;
  seconds_left: number | null;
  questions: Question[];
}

export interface TopicScore {
  topic: string;
  correct: number;
  total: number;
  percent: number;
}

export interface ReviewItem {
  question_id: string;
  prompt: string;
  options: string[];
  your_answer: number | null;
  is_correct: boolean;
  explanation: string | null;
}

/** A missed topic-test question that is due again (/assessment/review). */
export interface ReviewCard {
  question_id: string;
  prompt: string;
  options: string[];
  topic_tag: string;
  assessment_title: string;
  /** Right answers in a row so far. */
  step: number;
}

export interface ReviewDeck {
  due: number;
  learning: number;
  learned: number;
  next_due: string | null;
  cards: ReviewCard[];
}

export interface ReviewAnswer {
  is_correct: boolean;
  explanation: string | null;
  step: number;
  /** null once the question is learned. */
  due_on: string | null;
}

/** One quick-search result. `ref` is a course's slug, otherwise an id. */
export interface SearchHit {
  kind: "course" | "lesson" | "opportunity";
  ref: string;
  title: string;
  note: string;
}

export interface AssessmentResult {
  result_id: string;
  assessment_id: string;
  title: string;
  is_placement: boolean;
  score: number;
  max_score: number;
  percent: number;
  completed_at: string;
  topics: TopicScore[];
  strengths: string[];
  weaknesses: string[];
  recommended_level: EducationLevel | null;
  current_level: EducationLevel | null;
  suggested_courses: CourseCard[];
  /** Empty for final exams, so the questions stay fair for later attempts. */
  review: ReviewItem[];
  is_final_exam: boolean;
  pass_percent: number | null;
  passed: boolean | null;
}

export type ChatLanguage = "auto" | "en" | "bn";

export interface Source {
  title: string;
  course_slug: string | null;
  lesson_id: string | null;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources: Source[];
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  language: Language;
  updated_at: string;
}

export interface ChatResponse {
  conversation: Conversation;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}

export interface AIStatus {
  configured: boolean;
  daily_limit: number;
  used_today: number;
}

export interface PracticeQuestion {
  prompt: string;
  options: string[];
  correct_option: number;
  explanation: string;
}

export interface Quiz {
  topic: string;
  questions: PracticeQuestion[];
  notice: string;
}

export function levelLabel(level: EducationLevel | null | undefined) {
  return LEVELS.find((l) => l.value === level)?.label ?? "Any level";
}

/* ---------- Phase 3: Opportunity Hub ---------- */

export type OpportunityCategory =
  | "gov_scholarship" | "private_scholarship" | "merit_scholarship" | "financial_assistance" | "stipend"
  | "national_competition" | "international_competition" | "hackathon" | "ai_olympiad"
  | "cultural" | "sports" | "research" | "internship" | "study_abroad";

export const CATEGORY_OPTIONS: { value: OpportunityCategory; label: string }[] = [
  { value: "gov_scholarship", label: "Government scholarship" },
  { value: "private_scholarship", label: "Private scholarship" },
  { value: "merit_scholarship", label: "Merit scholarship" },
  { value: "financial_assistance", label: "Financial assistance" },
  { value: "stipend", label: "Stipend" },
  { value: "national_competition", label: "National competition" },
  { value: "international_competition", label: "International competition" },
  { value: "hackathon", label: "Hackathon" },
  { value: "ai_olympiad", label: "AI Olympiad" },
  { value: "cultural", label: "Cultural competition" },
  { value: "sports", label: "Sports competition" },
  { value: "research", label: "Research opportunity" },
  { value: "internship", label: "Internship" },
  { value: "study_abroad", label: "Study abroad" },
];

export type ApplicationStatus = "planned" | "applied" | "accepted" | "rejected";
export type VerificationStatus = "unverified" | "verified" | "rejected";

export const APPLICATION_LABELS: Record<ApplicationStatus, string> = {
  planned: "Planning to apply",
  applied: "Applied",
  accepted: "Accepted",
  rejected: "Not selected",
};

export interface TrackedApplicationInfo {
  status: ApplicationStatus;
  notes: string | null;
  applied_at: string | null;
  updated_at: string;
}

export interface Opportunity {
  id: string;
  title: string;
  description: string;
  category: OpportunityCategory;
  category_label: string;
  provider: string;
  eligibility: string;
  education_levels: EducationLevel[];
  deadline: string | null;
  days_left: number | null;
  is_closed: boolean;
  required_documents: string[];
  official_url: string;
  tags: string[];
  verified_at: string | null;
  saved: boolean;
  application: TrackedApplicationInfo | null;
}

export interface OpportunityMatch {
  opportunity: Opportunity;
  score: number;
  reasons: string[];
}

export interface TrackedApplication {
  opportunity: Opportunity;
  application: TrackedApplicationInfo;
}

export interface AdminOpportunity {
  id: string;
  title: string;
  description: string;
  category: OpportunityCategory;
  category_label: string;
  provider: string;
  eligibility: string;
  education_levels: EducationLevel[];
  deadline: string | null;
  required_documents: string[];
  official_url: string;
  tags: string[];
  verification_status: VerificationStatus;
  verified_by_name: string | null;
  verified_at: string | null;
  source_note: string | null;
  saved_count: number;
  created_at: string;
  updated_at: string;
}

/* ---------- Phase 3: Google Workspace ---------- */

export type GoogleFeature = "drive" | "calendar" | "tasks";

export interface GoogleStatus {
  configured: boolean;
  connected: boolean;
  email: string | null;
  features: Record<GoogleFeature, boolean>;
}

export interface GoogleDoc {
  id: string;
  name: string;
  web_view_link: string | null;
  /** True when the Doc saved earlier for this lesson was returned instead of a new one. */
  existing: boolean;
}

export interface GoogleEvent {
  id: string;
  html_link: string | null;
  /** False when an existing event was updated (same deadline or a retried reminder). */
  created: boolean;
}

/** Bangladesh time, e.g. "31 Dec 2026, 11:59 PM". */
export function formatDeadline(iso: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit", hour12: true, timeZone: "Asia/Dhaka",
  }).format(new Date(iso));
}

/* ---------- Phase 4: Project Lab, Skill Passport, MindCare, Study Planner ---------- */

export type ProjectStatus = "draft" | "submitted" | "reviewed";

export interface Challenge {
  id: string;
  slug: string;
  title: string;
  level: EducationLevel;
  summary: string;
  skills: string[];
  estimated_hours: number;
  starter_url: string | null;
  is_demo: boolean;
}

export interface ChallengeDetail extends Challenge {
  brief_md: string;
}

export interface Project {
  id: string;
  title: string;
  description: string;
  level: EducationLevel | null;
  challenge: Challenge | null;
  repo_url: string | null;
  colab_url: string | null;
  documentation: string | null;
  status: ProjectStatus;
  is_public: boolean;
  feedback: string | null;
  score: number | null;
  reviewer_name: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  updated_at: string;
  owner_name: string | null;
  /** A paid evaluation is waiting: review it first and give a rubric score. */
  paid_evaluation: boolean;
  priority_review: boolean;
}

export interface AIFeedback {
  strengths: string[];
  improvements: string[];
  next_steps: string[];
  disclaimer: string;
  detailed: boolean;
  criteria: { criterion: string; comment: string }[];
}

export const PROJECT_STATUS: Record<ProjectStatus, { label: string; tone: "brand" | "success" | "neutral" }> = {
  draft: { label: "Draft", tone: "neutral" },
  submitted: { label: "Waiting for review", tone: "brand" },
  reviewed: { label: "Reviewed", tone: "success" },
};

export type SkillKind =
  | "course" | "skill" | "certificate" | "project" | "award" | "scholarship"
  | "competition" | "sport" | "cultural" | "leadership" | "volunteering";

export const SKILL_KINDS: { value: SkillKind; label: string }[] = [
  { value: "award", label: "Award" },
  { value: "competition", label: "Competition" },
  { value: "certificate", label: "Certificate (outside IccheGhuri)" },
  { value: "scholarship", label: "Scholarship" },
  { value: "skill", label: "Skill" },
  { value: "project", label: "Project (outside IccheGhuri)" },
  { value: "volunteering", label: "Volunteering" },
  { value: "leadership", label: "Leadership" },
  { value: "sport", label: "Sport" },
  { value: "cultural", label: "Cultural activity" },
  { value: "course", label: "Course (outside IccheGhuri)" },
];

export interface SkillRecord {
  id: string;
  kind: SkillKind;
  title: string;
  description: string | null;
  evidence_url: string | null;
  issued_by: string | null;
  achieved_on: string | null;
  verification_status: VerificationStatus;
  verified_at: string | null;
  is_public: boolean;
}

export interface AdminSkillRecord extends SkillRecord {
  owner_name: string;
  review_note: string | null;
}

export interface CompletedCourse {
  course_id: string;
  title: string;
  level: EducationLevel;
  category: string | null;
  completed_lessons: number;
  total_lessons: number;
  certificate_code: string | null;
  issued_at: string | null;
  /** Seeded demo course: its certificate is labelled "Demo". */
  is_demo: boolean;
  /** Passed the course's final exam. */
  verified: boolean;
  score_percent: number | null;
}

export interface AcademyCertificate {
  title: string;
  certificate_code: string;
  issued_at: string;
  score_percent: number | null;
}

export interface PassportProject {
  id: string;
  title: string;
  description: string;
  status: ProjectStatus;
  repo_url: string | null;
  colab_url: string | null;
  reviewed: boolean;
  is_public: boolean;
}

export interface ShareState {
  enabled: boolean;
  token: string | null;
  shared_at: string | null;
}

export interface Passport {
  full_name: string;
  education_level: EducationLevel | null;
  institution: string | null;
  is_minor: boolean;
  courses: CompletedCourse[];
  academies: AcademyCertificate[];
  in_progress_courses: CompletedCourse[];
  assessments: { title: string; score: number; max_score: number; recommended_level: EducationLevel | null; completed_at: string | null }[];
  projects: PassportProject[];
  records: SkillRecord[];
  skills: string[];
  share: ShareState;
}

export interface PublicPassport {
  display_name: string;
  education_level: EducationLevel | null;
  institution: string | null;
  courses: CompletedCourse[];
  academies: AcademyCertificate[];
  projects: PassportProject[];
  records: SkillRecord[];
  skills: string[];
}

export interface CertificateCheck {
  valid: boolean;
  code: string;
  title: string | null;
  holder: string | null;
  issued_at: string | null;
  is_demo: boolean;
  kind: "completion" | "academy" | null;
  /** Passed a final exam scored from stored answer keys. */
  verified: boolean;
  score_percent: number | null;
}

export const MOOD_TAGS = ["exams", "homework", "family", "friends", "sleep", "health", "future", "money", "sports", "achievement"] as const;
export type MoodTag = (typeof MOOD_TAGS)[number];

export interface Checkin {
  id: string;
  mood: number;
  note: string | null;
  tags: string[];
  created_at: string;
  show_support?: boolean;
}

export type SupportResourceKind = "helpline" | "counsellor" | "organisation";

export interface SupportResource {
  id: string;
  name: string;
  kind: SupportResourceKind;
  description: string;
  phone: string | null;
  url: string | null;
  hours: string | null;
  languages: string[];
  cost_note: string | null;
}

export interface AdminSupportResource extends SupportResource {
  verification_status: VerificationStatus;
  verified_by_name: string | null;
  verified_at: string | null;
  source_note: string | null;
}

export interface SupportDirectory {
  emergency: { number: string; label: string };
  resources: SupportResource[];
}

export type SupportTopic = "stress" | "study_pressure" | "relationships" | "feeling_low" | "other";
export type SupportRequestStatus = "open" | "in_progress" | "closed";

export const SUPPORT_TOPICS: { value: SupportTopic; label: string }[] = [
  { value: "stress", label: "Stress" },
  { value: "study_pressure", label: "Study pressure" },
  { value: "relationships", label: "Family or friends" },
  { value: "feeling_low", label: "Feeling low" },
  { value: "other", label: "Something else" },
];

export interface SupportRequest {
  id: string;
  topic: SupportTopic;
  message: string | null;
  preferred_contact: "email" | "phone";
  status: SupportRequestStatus;
  created_at: string;
  handled_at: string | null;
}

export interface AdminSupportRequest extends SupportRequest {
  student_name: string;
  student_email: string;
  phone: string | null;
  is_minor: boolean;
}

export type TaskStatus = "todo" | "done";

export interface StudyTask {
  id: string;
  title: string;
  due_on: string;
  planned_minutes: number;
  status: TaskStatus;
  done_at: string | null;
  lesson_id: string | null;
  lesson_title: string | null;
  notes: string | null;
  start_time: string | null;
  google_synced: boolean;
}

export interface TaskSuggestion {
  lesson_id: string;
  title: string;
  course_title: string;
  duration_min: number;
}

export interface PlannerSummary {
  week_start: string;
  planned_minutes: number;
  done_minutes: number;
  tasks_done: number;
  tasks_total: number;
  streak_days: number;
}

/** Today in Bangladesh as YYYY-MM-DD, the day the backend counts in (the UTC date is still yesterday until 6 a.m.). */
export function dhakaToday(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Dhaka" }).format(new Date());
}

/** "12 Mar 2026" for a date or datetime, in Bangladesh time. */
export function formatDay(iso: string): string {
  const d = /^\d{4}-\d{2}-\d{2}$/.test(iso) ? new Date(`${iso}T12:00:00+06:00`) : new Date(iso);
  return new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "Asia/Dhaka" }).format(d);
}

// ---------- Phase 5: notifications ----------

export type NotificationKind = "info" | "project" | "achievement" | "certificate" | "deadline" | "announcement" | "career";

export interface AppNotification {
  id: string;
  title: string;
  body: string;
  kind: NotificationKind;
  link: string | null;
  read_at: string | null;
  created_at: string;
}

export interface NotificationList {
  items: AppNotification[];
  unread: number;
}

export type AnnouncementAudience = "all" | "students" | "teachers";

// ---------- Phase 5: teacher + admin dashboards ----------

export interface DayCount {
  day: string;
  count: number;
}

export interface LabelCount {
  label: string;
  count: number;
}

export interface TeacherDashboard {
  stats: { students: number; active_7d: number; lessons_completed_7d: number; review_queue: number; my_reviews: number; verified: boolean };
  activity: DayCount[];
  courses: {
    id: string;
    title: string;
    slug: string;
    level: EducationLevel;
    is_published: boolean;
    is_demo: boolean;
    lesson_count: number;
    learners: number;
    completions: number;
    avg_percent: number;
  }[];
  assessments: { id: string; title: string; attempts: number; avg_percent: number }[];
  weak_topics: { topic: string; label: string; avg_percent: number; questions: number }[];
}

export interface StudentRow {
  id: string;
  full_name: string;
  education_level: EducationLevel | null;
  institution: string | null;
  is_minor: boolean;
  lessons_completed: number;
  courses_completed: number;
  avg_assessment: number | null;
  projects_submitted: number;
  last_active: string | null;
}

export interface StudentDetail {
  student: StudentRow;
  interests: string[];
  courses: { course_id: string; title: string; completed_lessons: number; lesson_count: number; percent: number }[];
  results: { assessment_title: string; percent: number; completed_at: string | null }[];
  projects: { id: string; title: string; status: ProjectStatus; score: number | null }[];
}

export interface StaffLesson {
  id: string;
  title: string;
  order_index: number;
  duration_min: number;
  colab_url: string | null;
  module: string | null;
  content_md: string;
}

export interface StaffCourse {
  id: string;
  title: string;
  slug: string;
  description: string;
  level: EducationLevel;
  category: string;
  estimated_hours: number;
  is_published: boolean;
  is_demo: boolean;
  created_by_name: string | null;
  can_edit: boolean;
  lesson_count: number;
  updated_at: string;
}

export interface StaffCourseDetail extends StaffCourse {
  lessons: StaffLesson[];
}

export interface AuditEntry {
  id: string;
  actor_name: string | null;
  action: string;
  target_type: string;
  target_id: string | null;
  details: Record<string, unknown>;
  ip: string | null;
  created_at: string;
}

export interface AdminDashboard {
  stats: { students: number; teachers: number; admins: number; active_7d: number; new_30d: number; deactivated: number };
  students_by_level: LabelCount[];
  signups: DayCount[];
  lessons_completed: DayCount[];
  ai_messages: DayCount[];
  content: {
    courses_published: number;
    lessons: number;
    assessments: number;
    challenges: number;
    careers: number;
    opportunities_verified: number;
  };
  queues: {
    opportunities_pending: number;
    achievements_pending: number;
    projects_submitted: number;
    teacher_applications: number;
    messages_open: number;
  };
  recent_audit: AuditEntry[];
}

// ---------- Teacher applications ----------

export type TeacherApplicationStatus = "pending" | "approved" | "rejected" | "withdrawn";

interface TeacherApplicationFields {
  id: string;
  status: TeacherApplicationStatus;
  institution: string;
  position: string;
  subjects: string[];
  work_email: string | null;
  work_email_verified: boolean;
  proof_url: string | null;
  eiin: string | null;
  note: string;
  created_at: string;
  decided_at: string | null;
}

/** GET /teacher-application */
export interface TeacherApplicationState {
  verified: boolean;
  blocked: string | null; // why this account can't apply
  application: (TeacherApplicationFields & { resend_after: number; reason: string | null }) | null;
}

export type TeacherCheck = "work_email" | "staff_page" | "phone_call" | "vouched";

export interface AdminTeacherApplication extends TeacherApplicationFields {
  full_name: string;
  email: string;
  account_created_at: string;
  work_email_taken: boolean;
  vouched_by: string | null;
  earlier: number;
  checks: TeacherCheck[];
  decided_by_name: string | null;
  decision_note: string | null;
}

export interface ContactMessage {
  id: string;
  name: string;
  email: string;
  subject: string;
  message: string;
  handled: boolean;
  created_at: string;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
  education_level: EducationLevel | null;
  institution: string | null;
  is_minor: boolean;
  teacher_verified: boolean | null;
}

export interface UserPage {
  items: AdminUser[];
  total: number;
}

// ---------- Phase 5: Career Navigator ----------

export interface CareerCard {
  id: string;
  slug: string;
  title: string;
  field: string;
  summary: string;
  is_demo: boolean;
  match: number;
  reasons: string[];
  is_goal: boolean;
}

export interface CareerDetail extends CareerCard {
  description_md: string;
  skills: { name: string; have: boolean; evidence: string | null }[];
  education_paths: string[];
  courses: { slug: string; title: string; level: EducationLevel; is_demo: boolean; status: ProgressStatus; percent: number }[];
  opportunities: { id: string; title: string; category_label: string; deadline: string | null }[];
  goal_note: string | null;
}

export interface CareerPlan {
  steps: { title: string; detail: string }[];
  note: string;
}

/** "3 hours ago" style relative time. */
export function timeAgo(iso: string): string {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  const units: [number, string][] = [[60, "minute"], [3600, "hour"], [86400, "day"], [604800, "week"]];
  if (s >= 2592000) return formatDay(iso);
  let [div, name] = units[0];
  for (const u of units) if (s >= u[0]) [div, name] = u;
  const n = Math.floor(s / div);
  return `${n} ${name}${n === 1 ? "" : "s"} ago`;
}

// ---------- Business & Revenue (billing, phase 1) ----------

export type BillingCycle = "monthly" | "yearly";
export type PaymentStatus = "initiated" | "paid" | "failed" | "canceled" | "refunded";
export type PaymentProvider = "test" | "aamarpay";

export interface PlanFeature {
  label: string;
  /** Not shipped yet: shown as coming, never sold as available. */
  soon: boolean;
}

export interface Plan {
  id: string;
  slug: string;
  name: string;
  tagline: string;
  price_monthly: number;
  price_yearly: number;
  currency: string;
  features: PlanFeature[];
  limits: { ai_messages_per_day?: number | null };
  contact_sales: boolean;
  highlight: boolean;
}

export interface PlanAdmin extends Plan {
  is_active: boolean;
  is_public: boolean;
  order_index: number;
  active_subscribers: number;
}

export interface Subscription {
  id: string;
  plan: Plan;
  billing_cycle: BillingCycle;
  status: "active" | "canceled" | "expired";
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  sponsored: boolean;
  sponsor: string | null;
}

export interface Payment {
  id: string;
  tran_id: string;
  /** Plan or product name. */
  plan_name: string;
  /** Set for one-off products (academies, verified certificates, evaluations). */
  product_slug: string | null;
  /** Null for one-off products. */
  billing_cycle: BillingCycle | null;
  amount: number;
  list_amount: number;
  discount_amount: number;
  coupon_code: string | null;
  currency: string;
  provider: PaymentProvider;
  status: PaymentStatus;
  method: string | null;
  failure_reason: string | null;
  created_at: string;
  paid_at: string | null;
  refunded_at: string | null;
  refund_reason: string | null;
  invoice_id: string | null;
}

export interface AdminPayment extends Payment {
  user_name: string;
  user_email: string;
}

export interface BillingMe {
  plan: Plan | null;
  subscription: Subscription | null;
  ai_daily_limit: number;
  payments: Payment[];
  test_mode: boolean;
  payments_enabled: boolean;
  /** A licence from the student's institution that gives them a plan. */
  institution: { institution_name: string; plan_name: string; ends_on: string } | null;
}

export interface Checkout {
  tran_id: string;
  checkout_url: string;
  provider: PaymentProvider;
}

export interface Invoice {
  id: string;
  number: string;
  plan_name: string;
  /** Null for one-off products. */
  billing_cycle: BillingCycle | null;
  amount: number;
  currency: string;
  period_start: string;
  period_end: string;
  billed_name: string;
  billed_email: string;
  issued_at: string;
  note: string | null;
  tran_id: string;
  provider: PaymentProvider;
  method: string | null;
  list_amount: number;
  discount_amount: number;
  coupon_code: string | null;
  status: PaymentStatus;
  refunded_at: string | null;
}

export interface Quote {
  plan_slug: string;
  billing_cycle: BillingCycle;
  list_amount: number;
  discount_amount: number;
  amount: number;
  coupon_code: string | null;
  coupon_description: string | null;
}

export interface RevenueOverview {
  currency: string;
  test_mode: boolean;
  provider: string;
  total_revenue: number;
  revenue_30d: number;
  mrr: number;
  arr: number;
  active_subscribers: number;
  paying_subscribers: number;
  sponsored_subscribers: number;
  paid_transactions: number;
  failed_transactions_30d: number;
  arpu: number;
  conversion_rate: number | null;
  churn_rate_30d: number;
  new_paying_30d: number;
  cac_30d: number | null;
  ltv: number | null;
  refunds_30d: number;
  one_off_revenue_30d: number;
  discounts_30d: number;
  expenses_30d: number;
  gross_profit_30d: number;
  ai_cost_per_student_30d: number | null;
  students: number;
  student_mrr: number;
  institution_mrr: number;
  institutions_active: number;
  licensed_seats: number;
  seats_used: number;
  licenses_unpaid: number;
  licenses_expiring_30d: number;
  institution_revenue_30d: number;
  partners_active: number;
  plans: { slug: string; name: string; active_subscribers: number; mrr: number }[];
  daily_revenue: { date: string; amount: number }[];
}

export type CouponKind = "percent" | "fixed";

export interface Coupon {
  id: string;
  code: string;
  description: string;
  kind: CouponKind;
  value: number;
  plan_slugs: string[];
  cycles: BillingCycle[];
  max_redemptions: number | null;
  per_user_limit: number;
  starts_at: string | null;
  ends_at: string | null;
  is_active: boolean;
  redemptions: number;
  discount_total: number;
  created_at: string;
}

export interface Scholarship {
  id: string;
  student_name: string;
  student_email: string;
  plan_name: string;
  months: number;
  sponsor: string | null;
  partner_id: string | null;
  note: string | null;
  starts_at: string | null;
  ends_at: string | null;
  status: "active" | "ended" | "revoked";
  created_at: string;
}

export type ExpenseCategory = "ai_api" | "hosting" | "operations" | "marketing" | "salaries" | "other";

export const EXPENSE_CATEGORIES: { value: ExpenseCategory; label: string }[] = [
  { value: "ai_api", label: "AI API" },
  { value: "hosting", label: "Hosting" },
  { value: "operations", label: "Operations" },
  { value: "marketing", label: "Marketing" },
  { value: "salaries", label: "Salaries" },
  { value: "other", label: "Other" },
];

export interface Expense {
  id: string;
  category: ExpenseCategory;
  description: string;
  vendor: string | null;
  amount: number;
  incurred_on: string;
  created_at: string;
}

export interface ReportRow {
  label: string;
  start: string;
  end: string;
  gross_revenue: number;
  institution_revenue: number;
  one_off_revenue: number;
  refunds: number;
  net_revenue: number;
  discounts: number;
  transactions: number;
  new_paying_students: number;
  expenses: Record<ExpenseCategory, number>;
  total_expenses: number;
  profit: number;
  margin: number | null;
}

export interface RevenueReport {
  period: "monthly" | "quarterly" | "annual";
  year: number;
  currency: string;
  rows: ReportRow[];
  totals: Omit<ReportRow, "label" | "start" | "end">;
}

// ---------- institutions (Business & Revenue phase 3) ----------

export type InstitutionKind = "school" | "college" | "university" | "madrasa" | "coaching" | "other";
export type InstitutionStatus = "pending" | "verified" | "suspended";
export type MemberRole = "student" | "teacher" | "admin";
export type LicenseState = "scheduled" | "active" | "expired" | "canceled";
export type PartnerKind = "corporate" | "ngo" | "institution" | "government" | "other";
export type PartnerStatus = "prospect" | "active" | "inactive";

export const INSTITUTION_KINDS: { value: InstitutionKind; label: string }[] = [
  { value: "school", label: "School" },
  { value: "college", label: "College" },
  { value: "university", label: "University" },
  { value: "madrasa", label: "Madrasa" },
  { value: "coaching", label: "Coaching centre" },
  { value: "other", label: "Other" },
];

export const PARTNER_KINDS: { value: PartnerKind; label: string }[] = [
  { value: "corporate", label: "Corporate" },
  { value: "ngo", label: "NGO" },
  { value: "institution", label: "Educational institution" },
  { value: "government", label: "Government" },
  { value: "other", label: "Other" },
];

export interface InstitutionSummary {
  id: string;
  name: string;
  kind: InstitutionKind;
  district: string | null;
  status: InstitutionStatus;
}

export interface License {
  id: string;
  institution_id: string;
  institution_name: string;
  plan_slug: string;
  plan_name: string;
  seats: number;
  seats_used: number;
  amount: number;
  currency: string;
  starts_on: string;
  ends_on: string;
  days_left: number;
  state: LicenseState;
  contract_ref: string | null;
  note: string | null;
  paid_at: string | null;
  payment_method: string | null;
  payment_ref: string | null;
  invoice_number: string | null;
  renewed_from_id: string | null;
  created_at: string;
}

export interface InstitutionAdmin extends InstitutionSummary {
  website: string | null;
  contact_name: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  notes: string | null;
  verified_at: string | null;
  join_code: string | null;
  students: number;
  staff: number;
  pending_invites: number;
  license: License | null;
  created_at: string;
}

export interface StaffMember {
  user_id: string;
  full_name: string;
  email: string | null;
  role: MemberRole;
  joined_at: string;
}

export interface InstitutionDetail extends InstitutionAdmin {
  licenses: License[];
  staff_members: StaffMember[];
}

export interface InstitutionAssignment {
  id: string;
  course_id: string;
  course_title: string;
  course_slug: string;
  lesson_count: number;
  note: string | null;
  due_on: string | null;
  students: number;
  started: number;
  completed: number;
  created_at: string;
}

export interface InstitutionMe {
  membership: {
    institution: InstitutionSummary;
    role: MemberRole;
    joined_at: string;
    plan_name: string | null;
    license_ends_on: string | null;
    assignments: { id: string; course_title: string; course_slug: string; note: string | null; due_on: string | null; completed: boolean }[];
  } | null;
  invites: { id: string; institution: InstitutionSummary; role: MemberRole; created_at: string }[];
  can_manage: boolean;
}

export interface PortalOverview {
  institution: InstitutionSummary;
  my_role: MemberRole | "platform_admin";
  join_code: string | null;
  license: License | null;
  licenses: License[];
  students: number;
  active_7d: number;
  lessons_30d: number;
  avg_assessment: number | null;
  courses_completed: number;
  daily_lessons: DayCount[];
  assignments: InstitutionAssignment[];
}

export interface PortalStudentRow extends StudentRow {
  class_or_year: string | null;
  assignments_done: number;
}

export interface PendingInvite {
  id: string;
  email: string;
  role: MemberRole;
  status: "pending" | "accepted" | "declined" | "revoked";
  created_at: string;
}

export interface PortalMembers {
  staff: StaffMember[];
  invites: PendingInvite[];
}

export interface BulkInviteResult {
  invited: string[];
  skipped: { email: string; reason: string }[];
  seats_left: number | null;
}

export interface LicenseInvoice {
  license: License;
  institution: InstitutionSummary;
  billed_to: string | null;
  billed_email: string | null;
}

export interface Partner {
  id: string;
  name: string;
  kind: PartnerKind;
  status: PartnerStatus;
  contact_name: string | null;
  contact_email: string | null;
  website: string | null;
  agreement_start: string | null;
  agreement_end: string | null;
  committed_amount: number;
  notes: string | null;
  institution_id: string | null;
  institution_name: string | null;
  scholarships: number;
  scholarships_active: number;
  created_at: string;
}

// ---------- business intelligence (Business & Revenue phase 4) ----------

export type Tone = "positive" | "watch" | "risk" | "info";

export interface ForecastMonth {
  month: string;
  label: string;
  student_mrr: number;
  institution_mrr: number;
  mrr: number;
  paying: number;
  revenue: number;
  revenue_low: number;
  revenue_high: number;
  contracted_licences: number;
  renewal_upside: number;
  expenses: number;
  profit: number;
}

export interface HistoryMonth {
  month: string;
  label: string;
  revenue: number;
  expenses: number;
  profit: number;
  institution_revenue: number;
  student_mrr: number;
  institution_mrr: number;
  paying: number;
  partial: boolean;
}

export interface Forecast {
  currency: string;
  history: HistoryMonth[];
  forecast: ForecastMonth[];
  confidence: "low" | "medium" | "high";
  data_months: number;
  assumptions: { monthly_churn: number; net_new_mrr_per_month: number; new_subscribers_per_month: number; expenses_per_month: number; based_on_months: string[] };
  totals: { revenue: number; expenses: number; profit: number; renewal_upside: number; mrr_change: number };
}

export interface MovementMonth {
  month: string;
  label: string;
  new: number;
  reactivated: number;
  renewals: number;
  upgrades: number;
  downgrades: number;
  churned: number;
  new_mrr: number;
  expansion_mrr: number;
  contraction_mrr: number;
  churned_mrr: number;
  net_new_mrr: number;
  paying_start: number;
  paying_end: number;
  student_mrr: number;
  institution_mrr: number;
  churn_rate: number;
  partial: boolean;
}

export interface SubscriptionAnalytics {
  months: MovementMonth[];
  cohorts: { month: string; label: string; students: number; retention: (number | null)[] }[];
  mix: { plans: { plan: string; subscribers: number; mrr: number }[]; cycles: { monthly: number; yearly: number }; coupon_share_90d: number | null; avg_discount_90d: number | null };
}

export interface AiCostPlan {
  plan: string;
  students: number;
  messages: number;
  tokens: number;
  share: number | null;
  messages_per_student: number;
  cost: number | null;
  cost_per_student_month: number | null;
  price_monthly: number;
  cost_share_of_price: number | null;
  daily_limit: number | null;
  students_at_limit: number;
  limit_days: number;
}

export interface AiCosts {
  days: number;
  cost_source: "expenses" | "estimate" | "none";
  rate_per_million: number | null;
  messages: number;
  tokens: number;
  active_students: number;
  students: number;
  tokens_per_message: number | null;
  messages_per_active_student: number | null;
  ai_expenses: number;
  cost: number | null;
  cost_per_million_tokens: number | null;
  cost_per_message: number | null;
  cost_per_active_student: number | null;
  cost_per_student: number | null;
  revenue: number;
  cost_share_of_revenue: number | null;
  plans: AiCostPlan[];
  daily: { day: string; messages: number; tokens: number }[];
}

export interface RuleInsight {
  key: string;
  tone: Tone;
  title: string;
  detail: string;
}

export interface AiInsight {
  id: string;
  headline: string;
  provider: string;
  created_at: string;
  insights?: { title: string; detail: string; tone: Exclude<Tone, "info"> }[];
  actions?: string[];
}

export interface InsightsOut {
  rules: RuleInsight[];
  ai_available: boolean;
  latest: AiInsight | null;
  history: AiInsight[];
}

export interface Performance {
  period: string;
  label: string;
  start: string;
  end: string;
  complete: boolean;
  generated_at: string;
  pnl: ReportRow;
  previous: ReportRow;
  changes: Record<"net_revenue" | "total_expenses" | "profit" | "transactions" | "new_paying_students", number | null>;
  mrr: { start: number; end: number; change: number | null };
  subscriptions: { new: number; reactivated: number; renewals: number; upgrades: number; downgrades: number; churned: number; new_mrr: number; expansion_mrr: number; contraction_mrr: number; churned_mrr: number; paying_start: number; paying_end: number };
  students: { new: number };
  ai: { messages: number; tokens: number; active_students: number; spend: number; cost_per_message: number | null };
  institutions: { licences_paid: number; licence_revenue: number; partners_active: number };
  insight: { headline: string; created_at: string } | null;
}

/* ---------- Business & Revenue phase 5: academies, products, verified certificates ---------- */

export type Competency = "understand" | "apply" | "create";
export const COMPETENCY_LABELS: Record<Competency, string> = { understand: "Understand", apply: "Apply", create: "Create" };

export type ProductKind = "academy" | "verified_certificate" | "project_evaluation";

export interface Product {
  id: string;
  slug: string;
  kind: ProductKind;
  name: string;
  description: string;
  price: number;
  currency: string;
  included_in_plans: string[];
  is_active: boolean;
}

export interface ProductAccess {
  product: Product | null;
  owned: boolean;
  via_plan: boolean;
  has_access: boolean;
}

export interface ExamInfo {
  id: string;
  title: string;
  question_count: number;
  time_limit_min: number | null;
  pass_percent: number | null;
  max_attempts: number | null;
  attempts_used: number;
  passed: boolean;
  best_percent: number | null;
  can_start: boolean;
  blocked_reason: string | null;
}

export interface CapstoneInfo {
  challenge_id: string;
  slug: string;
  title: string;
  summary: string;
  project_id: string | null;
  project_status: ProjectStatus | null;
  score: number | null;
  pass_score: number;
  passed: boolean;
}

export interface AcademyCard {
  slug: string;
  name: string;
  summary: string;
  competencies: Competency[];
  course_count: number;
  available_count: number;
  coming_soon: boolean;
  percent: number;
  access: ProductAccess;
  certificate_code: string | null;
}

export interface AcademyDetail extends AcademyCard {
  description: string;
  courses: CourseCard[];
  exam: ExamInfo | null;
  capstone: CapstoneInfo | null;
  courses_done: boolean;
}

export interface PurchaseQuote {
  product_slug: string;
  list_amount: number;
  discount_amount: number;
  amount: number;
  coupon_code: string | null;
  coupon_description: string | null;
}

export interface Entitlement {
  id: string;
  product: Product;
  target: string;
  target_title: string | null;
  granted_at: string;
  used_at: string | null;
}

export interface Verification {
  course_id: string;
  available: boolean;
  access: ProductAccess;
  course_completed: boolean;
  verified: boolean;
  certificate_code: string | null;
  score_percent: number | null;
  exam: ExamInfo | null;
}

export interface AdminQuestion {
  id: string;
  prompt: string;
  options: string[];
  correct_option: number;
  explanation: string | null;
  topic_tag: string;
}

export interface AdminExam {
  id: string;
  title: string;
  topic: string;
  kind: "practice" | "final_exam";
  tier: "basic" | "advanced";
  academy_name: string | null;
  course_title: string | null;
  is_published: boolean;
  time_limit_min: number | null;
  pass_percent: number | null;
  max_attempts: number | null;
  questions: AdminQuestion[];
}

// ---------- Student Plus: learning analytics ----------

export interface WeekActivity {
  week_start: string;
  lessons_completed: number;
  assessments_taken: number;
  ai_messages: number;
}

export interface LearningAnalytics {
  weeks: WeekActivity[];
  topics: { topic: string; correct: number; total: number; percent: number }[];
  focus: string[];
  scores: { title: string; percent: number; completed_at: string }[];
  courses: { slug: string; title: string; lessons_done: number; lessons_total: number; percent: number }[];
}

// ---------- Student Pro: AI coach and mock interviews ----------

export interface CoachPlan {
  summary: string;
  goals: { title: string; why: string; action: string; link: string | null; link_label: string | null }[];
  disclaimer: string;
}

export interface InterviewTurn {
  role: "interviewer" | "student";
  content: string;
}

export interface InterviewReply {
  career_title: string;
  question: string | null;
  feedback: { overall: string; strengths: string[]; improvements: string[]; tips: string[]; disclaimer: string } | null;
  questions_left: number;
}

// ---------- Tracking board and scoreboard ----------

export interface WorkSession {
  id: string;
  started_at: string;
  minutes: number;
  task_title: string | null;
}

export interface WeekTotals {
  score: number;
  tasks_done: number;
  focus_minutes: number;
  lessons_completed: number;
}

export interface TrackingBoard {
  days: { day: string; tasks_done: number; focus_minutes: number; lessons_completed: number; assessments_taken: number; score: number }[];
  current_streak: number;
  best_streak: number;
  this_week: WeekTotals;
  last_week: WeekTotals;
  sessions: WorkSession[];
}

export interface Scoreboard {
  week_start: string;
  my_score: number;
  my_rank: number | null;
  leaderboard: { rank: number; name: string; score: number; me: boolean }[];
  achievements: { key: string; title: string; description: string; earned: boolean; progress: number; goal: number }[];
  lifetime: Record<string, number>;
  rules: string[];
}
