"use client";

import { useRef, useState, type CSSProperties } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  Activity,
  BookCheck,
  BookOpen,
  Building2,
  CalendarDays,
  Check,
  ClipboardCheck,
  Copy,
  Download,
  FileText,
  GraduationCap,
  LayoutDashboard,
  Mail,
  RefreshCw,
  ShieldCheck,
  Trash2,
  Upload,
  Users,
} from "lucide-react";
import { Alert, Button, ButtonLink, Field, Input, LoadError, PageHeader, Select, Spinner, Textarea } from "@/components/ui";
import { AnimatedBadge } from "@/components/beui/animated-badge";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/beui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/beui/tabs";
import { taka } from "@/components/billing/plan-cards";
import { day, kindLabel, LicenseBadge, SeatBar } from "@/components/institutions/shared";
import { Digits } from "@/components/obsidian/digits";
import { DayChart } from "@/components/staff/charts";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/vengeance/table";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import {
  dhakaToday,
  levelLabel,
  timeAgo,
  type BulkInviteResult,
  type InstitutionAssignment,
  type InstitutionMe,
  type MemberRole,
  type PortalMembers,
  type PortalOverview,
  type PortalStudentRow,
  type StaffCourse,
} from "@/lib/types";

const delay = (i: number): CSSProperties => ({ animationDelay: `${i * 70}ms` });

export default function InstitutionPage() {
  const { user } = useAuth();
  const adminId = useSearchParams().get("id");
  if (!user) return <Spinner />;
  if (user.role === "admin") {
    return adminId ? <Portal institutionId={adminId} /> : (
      <div className="space-y-6">
        <PageHeader title="Institution portal" subtitle="IccheGhuri admins open a portal from an institution's page." />
        <Link href="/admin/institutions" className="text-sm font-medium text-brand-600 hover:underline">Go to Institutions</Link>
      </div>
    );
  }
  return <Membership />;
}

// ---------- students (and staff without portal access) ----------

function Membership() {
  const { user } = useAuth();
  const me = useApi<InstitutionMe>("/institution/me");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  if (me.error) return <LoadError message={me.error.message} onRetry={me.reload} />;
  if (!me.data) return <Spinner label="Loading…" />;
  if (me.data.can_manage) return <Portal />;
  const d = me.data;
  const m = d.membership;

  async function act(key: string, path: string) {
    setBusy(key);
    setError(null);
    try {
      me.setData(await api<InstitutionMe>(path, { method: "POST" }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Institution" subtitle={m ? undefined : "Join your school, college or university to get its licence and course assignments."} />
      {error && <Alert>{error}</Alert>}

      {d.invites.length > 0 && (
        <Card className="animate-enter shadow-card">
          <CardHeader>
            <CardTitle as="h2" className="flex items-center gap-2"><Mail className="size-4 text-brand-500" aria-hidden /> Invitations</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="divide-y divide-line">
              {d.invites.map((i) => (
                <li key={i.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                  <span>
                    <span className="block font-medium text-ink">{i.institution.name}</span>
                    <span className="text-sm text-muted">{kindLabel(i.institution.kind)} · invited you as {i.role === "student" ? "a student" : i.role === "admin" ? "an admin" : "a teacher"} {timeAgo(i.created_at)}</span>
                  </span>
                  <span className="flex gap-2">
                    {i.role !== "student" && user?.role === "student" ? (
                      <ButtonLink size="sm" href="/teach">Review</ButtonLink>
                    ) : (
                      <Button size="sm" loading={busy === `a${i.id}`} onClick={() => act(`a${i.id}`, `/institution/invites/${i.id}/accept`)}>Accept</Button>
                    )}
                    <Button size="sm" variant="ghost" loading={busy === `d${i.id}`} onClick={() => act(`d${i.id}`, `/institution/invites/${i.id}/decline`)}>Decline</Button>
                  </span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

      {m ? (
        <>
          <Card className="animate-enter shadow-card" style={delay(1)}>
            <CardHeader>
              <CardTitle as="h2" className="flex items-center gap-2"><Building2 className="size-4 text-brand-500" aria-hidden /> {m.institution.name}</CardTitle>
              <CardDescription>
                {kindLabel(m.institution.kind)}{m.institution.district ? ` · ${m.institution.district}` : ""} · member since {day(m.joined_at.slice(0, 10))}
              </CardDescription>
              <CardAction>
                <LeaveButton busy={busy === "leave"} onLeave={() => act("leave", "/institution/leave")} />
              </CardAction>
            </CardHeader>
            <CardContent className="space-y-3">
              {m.plan_name ? (
                <p className="flex flex-wrap items-center gap-2 text-sm">
                  <AnimatedBadge size="sm" status="success" pulse={false} showIcon>{m.plan_name}</AnimatedBadge>
                  <span className="text-muted">included by your institution{m.license_ends_on ? ` until ${day(m.license_ends_on)}` : ""}.</span>
                </p>
              ) : m.role === "student" ? (
                <p className="text-sm text-muted">Your institution has no licence running right now, so you&apos;re on your own plan.</p>
              ) : (
                <p className="text-sm text-muted">The portal opens once IccheGhuri has verified your institution.</p>
              )}
            </CardContent>
          </Card>

          {m.role === "student" && (
            <Card className="animate-enter shadow-card" style={delay(2)}>
              <CardHeader>
                <CardTitle as="h2" className="flex items-center gap-2"><BookOpen className="size-4 text-brand-500" aria-hidden /> Assigned courses</CardTitle>
                <CardDescription>Courses your teachers asked you to finish.</CardDescription>
              </CardHeader>
              <CardContent>
                {m.assignments.length === 0 ? (
                  <p className="rounded-xl border border-dashed border-line p-5 text-center text-sm text-muted">Nothing assigned yet.</p>
                ) : (
                  <ul className="divide-y divide-line">
                    {m.assignments.map((a) => (
                      <li key={a.id} className="flex items-center justify-between gap-3 py-3">
                        <span className="min-w-0">
                          <Link href={`/learn/${a.course_slug}`} className="block truncate font-medium text-ink hover:underline">{a.course_title}</Link>
                          <span className="block text-sm text-muted">{a.due_on ? `Due ${day(a.due_on)}` : "No due date"}{a.note ? ` · ${a.note}` : ""}</span>
                        </span>
                        {a.completed ? (
                          <AnimatedBadge size="sm" status="success" pulse={false} showIcon>Done</AnimatedBadge>
                        ) : (
                          <Link href={`/learn/${a.course_slug}`} className="shrink-0 text-sm font-medium text-brand-600 hover:underline">Start</Link>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          )}
        </>
      ) : user?.role === "student" ? (
        <JoinCard onJoined={(next) => me.setData(next)} />
      ) : (
        <Card className="animate-enter shadow-card">
          <CardContent className="py-8 text-center">
            <Building2 className="mx-auto size-6 text-muted" aria-hidden />
            <p className="mt-2 font-medium">You&apos;re not part of an institution</p>
            <p className="text-sm text-muted">Your institution&apos;s admin can invite you, or IccheGhuri can add you as its admin.</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function JoinCard({ onJoined }: { onJoined: (d: InstitutionMe) => void }) {
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  async function join(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      onJoined(await api<InstitutionMe>("/institution/join", { method: "POST", body: { code } }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not join.");
    } finally {
      setSaving(false);
    }
  }
  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2">Join with a code</CardTitle>
        <CardDescription>Ask your teacher for your institution&apos;s 8-character code.</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={join} className="flex flex-col gap-3 sm:flex-row sm:items-start">
          <div className="flex-1">
            <Input aria-label="Join code" value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="e.g. K7QM-4XPA"
              className="font-mono tracking-widest uppercase" maxLength={20} invalid={!!error} />
            {error && <p className="mt-1.5 text-sm text-danger">{error}</p>}
          </div>
          <Button type="submit" loading={saving} disabled={code.trim().length < 4}>Join</Button>
        </form>
      </CardContent>
    </Card>
  );
}

function LeaveButton({ busy, onLeave }: { busy: boolean; onLeave: () => void }) {
  const [confirm, setConfirm] = useState(false);
  return confirm ? (
    <span className="flex gap-1">
      <Button size="sm" variant="danger" loading={busy} onClick={onLeave}>Leave</Button>
      <Button size="sm" variant="ghost" onClick={() => setConfirm(false)}>Stay</Button>
    </span>
  ) : (
    <Button size="sm" variant="ghost" onClick={() => setConfirm(true)}>Leave</Button>
  );
}

// ---------- portal (institution teachers and admins, or an IccheGhuri admin) ----------

type Tab = "overview" | "students" | "members" | "assignments";

function Portal({ institutionId }: { institutionId?: string }) {
  const qs = institutionId ? `?institution_id=${institutionId}` : "";
  const overview = useApi<PortalOverview>(`/institution/portal${qs}`);
  const [tab, setTab] = useState<Tab>("overview");

  if (overview.error) return <LoadError message={overview.error.message} onRetry={overview.reload} />;
  if (!overview.data) return <Spinner label="Loading portal…" />;
  const o = overview.data;
  const isAdmin = o.my_role === "admin" || o.my_role === "platform_admin";

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <p className="text-xs font-medium uppercase tracking-wider text-muted">Institution portal</p>
          <h1 className="mt-1 text-[1.75rem] font-semibold tracking-[-0.022em] sm:text-[2.06rem]">{o.institution.name}</h1>
          <p className="mt-1 text-muted">{kindLabel(o.institution.kind)}{o.institution.district ? ` · ${o.institution.district}` : ""}</p>
        </div>
        <AnimatedBadge status={o.my_role === "platform_admin" ? "warning" : "info"} pulse={false} showIcon className="self-start sm:self-auto">
          {o.my_role === "platform_admin" ? "Viewing as IccheGhuri admin" : o.my_role === "admin" ? "Institution admin" : "Teacher"}
        </AnimatedBadge>
      </header>

      <Tabs value={tab} onValueChange={(v) => setTab(v as Tab)} variant="pill" icons="selected">
        <TabsList aria-label="Portal sections">
          <TabsTrigger value="overview" icon={<LayoutDashboard className="size-4" aria-hidden />}>Overview</TabsTrigger>
          <TabsTrigger value="students" icon={<GraduationCap className="size-4" aria-hidden />}>Students</TabsTrigger>
          <TabsTrigger value="assignments" icon={<ClipboardCheck className="size-4" aria-hidden />}>Assignments</TabsTrigger>
          <TabsTrigger value="members" icon={<Users className="size-4" aria-hidden />}>{isAdmin ? "Invite & staff" : "Staff"}</TabsTrigger>
        </TabsList>
      </Tabs>

      {tab === "overview" && <Overview o={o} qs={qs} isAdmin={isAdmin} onCode={(next) => overview.setData(next)} />}
      {tab === "students" && <Students qs={qs} isAdmin={isAdmin} institutionId={institutionId} onChange={overview.reload} />}
      {tab === "assignments" && <Assignments qs={qs} assignments={o.assignments} onChange={overview.reload} />}
      {tab === "members" && <Members qs={qs} isAdmin={isAdmin} seatsLeft={o.license ? Math.max(0, o.license.seats - o.license.seats_used) : null} onChange={overview.reload} />}
    </div>
  );
}

function Stat({ i, icon: Icon, label, value, suffix, note }: { i: number; icon: typeof Users; label: string; value: number | null; suffix?: string; note?: string }) {
  return (
    <Card size="compact" className="animate-enter shadow-card" style={delay(i)}>
      <CardContent className="space-y-1.5">
        <Icon className="size-4 text-brand-500" aria-hidden />
        <p className="text-2xl font-semibold tracking-tight tabular-nums">{value === null ? "—" : <><Digits value={value} delay={i * 70} />{suffix}</>}</p>
        <p className="text-sm font-medium text-ink">{label}</p>
        {note && <p className="text-xs text-muted">{note}</p>}
      </CardContent>
    </Card>
  );
}

function Overview({ o, qs, isAdmin, onCode }: { o: PortalOverview; qs: string; isAdmin: boolean; onCode: (o: PortalOverview) => void }) {
  const [copied, setCopied] = useState(false);
  const [rotating, setRotating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const l = o.license;
  async function rotate() {
    if (!window.confirm("Make a new join code? The old one stops working, so anyone who hasn't joined yet needs the new one.")) return;
    setRotating(true);
    setError(null);
    try {
      onCode(await api<PortalOverview>(`/institution/portal/join-code${qs}`, { method: "POST" }));
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not make a new code.");
    } finally {
      setRotating(false);
    }
  }
  const code = o.join_code ? `${o.join_code.slice(0, 4)}-${o.join_code.slice(4)}` : null;

  return (
    <div className="space-y-6">
      <section aria-label="Key numbers" className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat i={0} icon={GraduationCap} label="Students" value={o.students} note={l ? `${Math.max(0, l.seats - l.seats_used)} seats free` : "No licence running"} />
        <Stat i={1} icon={Activity} label="Active this week" value={o.active_7d} note={o.students ? `${Math.round((100 * o.active_7d) / o.students)}% of students` : undefined} />
        <Stat i={2} icon={BookCheck} label="Lessons, 30 days" value={o.lessons_30d} note={`${o.courses_completed} courses completed`} />
        <Stat i={3} icon={ClipboardCheck} label="Average assessment" value={o.avg_assessment} suffix="%" note={o.avg_assessment === null ? "No assessments yet" : undefined} />
      </section>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Card className="animate-enter shadow-card" style={delay(4)}>
          <CardHeader>
            <CardTitle as="h2">Lessons completed</CardTitle>
            <CardDescription>By your students each day, last 30 days (Bangladesh time).</CardDescription>
          </CardHeader>
          <CardContent><DayChart label="Lessons" data={o.daily_lessons} /></CardContent>
        </Card>

        <div className="space-y-6">
          <Card className="animate-enter shadow-card" style={delay(4.5)}>
            <CardHeader>
              <CardTitle as="h2" className="flex items-center gap-2"><ShieldCheck className="size-4 text-brand-500" aria-hidden /> Licence</CardTitle>
              {l && <CardAction><LicenseBadge license={l} /></CardAction>}
            </CardHeader>
            <CardContent className="space-y-3">
              {l ? (
                <>
                  <p className="text-sm"><span className="font-medium text-ink">{l.plan_name}</span><span className="text-muted"> for every student, until {day(l.ends_on)}</span></p>
                  <SeatBar used={l.seats_used} seats={l.seats} />
                  {l.days_left <= 30 && <p className="text-xs text-muted">Ask IccheGhuri about renewing, so students keep their plan without a gap.</p>}
                </>
              ) : (
                <p className="text-sm text-muted">No licence is running. Students can&apos;t join until IccheGhuri adds one.</p>
              )}
            </CardContent>
          </Card>

          <Card className="animate-enter shadow-card" style={delay(5)}>
            <CardHeader>
              <CardTitle as="h2">Join code</CardTitle>
              <CardDescription>Students type this on their Institution page. Each joining student takes a seat.</CardDescription>
            </CardHeader>
            <CardContent className="flex items-center justify-between gap-3">
              <span className="font-mono text-xl font-semibold tracking-[0.2em] text-ink">{code ?? "—"}</span>
              {code && (
                <span className="flex gap-1">
                  <Button size="sm" variant="ghost" aria-label="Copy code" onClick={() => { navigator.clipboard?.writeText(o.join_code!).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); }, () => setError("Couldn't copy. Select the code and copy it.")); }}>
                    {copied ? <Check className="size-4 text-success" aria-hidden /> : <Copy className="size-4" aria-hidden />}
                  </Button>
                  {isAdmin && (
                    <Button size="sm" variant="ghost" aria-label="New code (the old one stops working)" title="New code (the old one stops working)" loading={rotating} onClick={rotate}>
                      <RefreshCw className="size-4" aria-hidden />
                    </Button>
                  )}
                </span>
              )}
            </CardContent>
            {error && <CardContent><Alert>{error}</Alert></CardContent>}
          </Card>
        </div>
      </div>

      {isAdmin && o.licenses.length > 0 && (
        <Card className="animate-enter shadow-card" style={delay(6)}>
          <CardHeader>
            <CardTitle as="h2" className="flex items-center gap-2"><FileText className="size-4 text-brand-500" aria-hidden /> Licences &amp; invoices</CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Term</TableHead>
                  <TableHead className="hidden sm:table-cell">Seats</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                  <TableHead><span className="sr-only">Invoice</span></TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {o.licenses.map((x) => (
                  <TableRow key={x.id}>
                    <TableCell>
                      <span className="flex flex-wrap items-center gap-2"><span className="font-medium text-ink">{x.plan_name}</span><LicenseBadge license={x} /></span>
                      <span className="block text-xs text-muted">{day(x.starts_on)} – {day(x.ends_on)}</span>
                    </TableCell>
                    <TableCell className="hidden tabular-nums sm:table-cell">{x.seats}</TableCell>
                    <TableCell className="text-right">
                      <span className="tabular-nums">{taka(x.amount)}</span>
                      <span className={`block text-xs ${x.paid_at ? "text-success" : "text-muted"}`}>{x.paid_at ? "Paid" : "Awaiting payment"}</span>
                    </TableCell>
                    <TableCell className="text-right">
                      {x.invoice_number && <Link href={`/institution/invoices/${x.id}`} className="text-sm font-medium text-brand-600 hover:underline">Invoice</Link>}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Students({ qs, isAdmin, institutionId, onChange }: { qs: string; isAdmin: boolean; institutionId?: string; onChange: () => void }) {
  const rows = useApi<PortalStudentRow[]>(`/institution/portal/students${qs}`);
  const [q, setQ] = useState("");
  const [removing, setRemoving] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const list = (rows.data ?? []).filter((r) => !q.trim() || `${r.full_name} ${r.class_or_year ?? ""}`.toLowerCase().includes(q.trim().toLowerCase()));
  const detail = (id: string) => `/institution/students/${id}${institutionId ? `?id=${institutionId}` : ""}`;

  async function remove(id: string) {
    setBusy(true);
    setError(null);
    try {
      await api(`/institution/portal/members/${id}${qs}`, { method: "DELETE" });
      rows.reload();
      onChange();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not remove the student.");
    } finally {
      setBusy(false);
      setRemoving(null);
    }
  }

  return (
    <Card className="animate-enter shadow-card">
      <CardHeader>
        <CardTitle as="h2">Student performance</CardTitle>
        <CardDescription>Progress for every student in your institution.</CardDescription>
        <CardAction className="flex gap-2">
          <Input aria-label="Search students" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} className="h-9 w-36 sm:w-44" />
          <a href={`/api/institution/portal/students.csv${qs}`} className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-line px-3 text-sm font-medium hover:bg-muted-bg" download>
            <Download className="size-4" aria-hidden /> <span className="hidden sm:inline">CSV report</span>
          </a>
        </CardAction>
      </CardHeader>
      <CardContent>
        {error && <div className="mb-3"><Alert>{error}</Alert></div>}
        {rows.error ? (
          <LoadError message={rows.error.message} onRetry={rows.reload} />
        ) : !rows.data ? (
          <Spinner />
        ) : rows.data.length === 0 ? (
          <p className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No students yet. Share the join code or invite them by email.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Student</TableHead>
                <TableHead className="text-right">Lessons</TableHead>
                <TableHead className="hidden text-right sm:table-cell">Courses</TableHead>
                <TableHead className="text-right">Avg score</TableHead>
                <TableHead className="hidden text-right md:table-cell">Assigned done</TableHead>
                <TableHead className="hidden lg:table-cell">Last active</TableHead>
                {isAdmin && <TableHead><span className="sr-only">Remove</span></TableHead>}
              </TableRow>
            </TableHeader>
            <TableBody>
              {list.map((r) => (
                <TableRow key={r.id}>
                  <TableCell>
                    <Link href={detail(r.id)} className="font-medium text-ink hover:underline">{r.full_name}</Link>
                    <span className="block text-xs text-muted">{[r.class_or_year, r.education_level && levelLabel(r.education_level)].filter(Boolean).join(" · ") || "—"}</span>
                  </TableCell>
                  <TableCell className="text-right tabular-nums">{r.lessons_completed}</TableCell>
                  <TableCell className="hidden text-right tabular-nums sm:table-cell">{r.courses_completed}</TableCell>
                  <TableCell className="text-right tabular-nums">{r.avg_assessment === null ? "—" : `${r.avg_assessment}%`}</TableCell>
                  <TableCell className="hidden text-right tabular-nums md:table-cell">{r.assignments_done}</TableCell>
                  <TableCell className="hidden text-sm text-muted lg:table-cell">{r.last_active ? timeAgo(r.last_active) : "Never"}</TableCell>
                  {isAdmin && (
                    <TableCell className="text-right whitespace-nowrap">
                      {removing === r.id ? (
                        <>
                          <Button size="sm" variant="danger" loading={busy} onClick={() => remove(r.id)}>Remove</Button>
                          <Button size="sm" variant="ghost" onClick={() => setRemoving(null)}>Keep</Button>
                        </>
                      ) : (
                        <Button size="sm" variant="ghost" aria-label={`Remove ${r.full_name}`} onClick={() => setRemoving(r.id)}><Trash2 className="size-4" aria-hidden /></Button>
                      )}
                    </TableCell>
                  )}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}

function Assignments({ qs, assignments, onChange }: { qs: string; assignments: InstitutionAssignment[]; onChange: () => void }) {
  const courses = useApi<StaffCourse[]>("/teacher/courses");
  const [f, setF] = useState({ course_id: "", due_on: "", note: "" });
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [removeError, setRemoveError] = useState<string | null>(null);
  const assigned = new Set(assignments.map((a) => a.course_id));
  const options = (courses.data ?? []).filter((c) => c.is_published && !assigned.has(c.id));

  async function add(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api(`/institution/portal/assignments${qs}`, { method: "POST", body: { course_id: f.course_id, due_on: f.due_on || null, note: f.note.trim() || null } });
      setF({ course_id: "", due_on: "", note: "" });
      onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not assign.");
    } finally {
      setSaving(false);
    }
  }
  async function remove(a: InstitutionAssignment) {
    if (!window.confirm(`Unassign ${a.course_title}? Students keep their progress.`)) return;
    setRemoveError(null);
    try {
      await api(`/institution/portal/assignments/${a.id}${qs}`, { method: "DELETE" });
      onChange();
    } catch (err) {
      setRemoveError(err instanceof ApiError ? err.message : "Could not unassign the course.");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <Card className="animate-enter shadow-card">
        <CardHeader>
          <CardTitle as="h2">Assigned courses</CardTitle>
          <CardDescription>Completed means every lesson done (the student earned the certificate).</CardDescription>
        </CardHeader>
        <CardContent>
          {removeError && <div className="mb-3"><Alert>{removeError}</Alert></div>}
          {assignments.length === 0 ? (
            <p className="rounded-xl border border-dashed border-line p-6 text-center text-sm text-muted">No courses assigned yet.</p>
          ) : (
            <ul className="divide-y divide-line">
              {assignments.map((a) => {
                const pct = a.students ? Math.round((100 * a.completed) / a.students) : 0;
                return (
                  <li key={a.id} className="space-y-2 py-3">
                    <div className="flex items-start justify-between gap-3">
                      <span className="min-w-0">
                        <span className="block truncate font-medium text-ink">{a.course_title}</span>
                        <span className="block text-xs text-muted">
                          {a.due_on ? `Due ${day(a.due_on)}` : "No due date"} · {a.lesson_count} lessons{a.note ? ` · ${a.note}` : ""}
                        </span>
                      </span>
                      <Button size="sm" variant="ghost" aria-label={`Unassign ${a.course_title}`} onClick={() => remove(a)}><Trash2 className="size-4" aria-hidden /></Button>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-muted-bg" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label={`${a.course_title} completion`}>
                        <div className="h-full rounded-full bg-brand-500" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="shrink-0 text-xs tabular-nums text-muted">{a.completed}/{a.students} done · {a.started} started</span>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card className="animate-enter shadow-card [animation-delay:70ms]">
        <CardHeader>
          <CardTitle as="h2">Assign a course</CardTitle>
          <CardDescription>Every student gets a notification.</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={add} className="space-y-3">
            {error && <Alert>{error}</Alert>}
            <Field label="Course" htmlFor="as-course">
              <Select id="as-course" value={f.course_id} onChange={(e) => setF({ ...f, course_id: e.target.value })} required>
                <option value="">{courses.data ? "Pick a course" : courses.error ? "Could not load courses" : "Loading…"}</option>
                {options.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
              </Select>
            </Field>
            <Field label="Due" htmlFor="as-due" optional><Input id="as-due" type="date" min={dhakaToday()} value={f.due_on} onChange={(e) => setF({ ...f, due_on: e.target.value })} /></Field>
            <Field label="Note to students" htmlFor="as-note" optional><Input id="as-note" value={f.note} maxLength={300} onChange={(e) => setF({ ...f, note: e.target.value })} /></Field>
            <Button type="submit" loading={saving} disabled={!f.course_id} className="w-full"><CalendarDays className="size-4" aria-hidden /> Assign</Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

function Members({ qs, isAdmin, seatsLeft, onChange }: { qs: string; isAdmin: boolean; seatsLeft: number | null; onChange: () => void }) {
  const members = useApi<PortalMembers>(`/institution/portal/members${qs}`);
  const [emails, setEmails] = useState("");
  const [role, setRole] = useState<MemberRole>("student");
  const [result, setResult] = useState<BulkInviteResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [listError, setListError] = useState<string | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const count = new Set(emails.split(/[\s,;]+/).filter((e) => e.includes("@"))).size;

  async function invite(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api<BulkInviteResult>(`/institution/portal/invites${qs}`, { method: "POST", body: { emails, role } }));
      setEmails("");
      members.reload();
      onChange();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send invites.");
    } finally {
      setSaving(false);
    }
  }
  async function readCsv(f: File | undefined) {
    if (!f) return;
    const text = await f.text();
    const found = text.match(/[^\s,;"'<>]+@[^\s,;"'<>]+/g) ?? [];
    setEmails((prev) => [prev.trim(), ...found].filter(Boolean).join("\n"));
    if (file.current) file.current.value = "";
  }
  async function change(path: string, method: "POST" | "DELETE") {
    setListError(null);
    try {
      await api(path, { method });
      members.reload();
    } catch (err) {
      setListError(err instanceof ApiError ? err.message : "Could not save the change.");
    }
  }
  const revoke = (id: string) => change(`/institution/portal/invites/${id}/revoke${qs}`, "POST");
  function removeStaff(m: { user_id: string; full_name: string }) {
    if (window.confirm(`Remove ${m.full_name} from this institution? They lose access to the portal.`)) change(`/institution/portal/members/${m.user_id}${qs}`, "DELETE");
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
      <div className="space-y-6">
        {listError && <Alert>{listError}</Alert>}
        <Card className="animate-enter shadow-card">
          <CardHeader>
            <CardTitle as="h2">Staff</CardTitle>
            <CardDescription>Teachers see student progress and assign courses. Admins also invite people and see licences.</CardDescription>
          </CardHeader>
          <CardContent>
            {members.error ? <LoadError message={members.error.message} onRetry={members.reload} /> : !members.data ? <Spinner /> : (
              <ul className="divide-y divide-line">
                {members.data.staff.map((m) => (
                  <li key={m.user_id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-ink">{m.full_name}</span>
                      <span className="block truncate text-xs text-muted">{m.email}</span>
                    </span>
                    <span className="flex items-center gap-2">
                      <AnimatedBadge size="sm" status={m.role === "admin" ? "info" : "neutral"} pulse={false}>{m.role === "admin" ? "Admin" : "Teacher"}</AnimatedBadge>
                      {isAdmin && <Button size="sm" variant="ghost" aria-label={`Remove ${m.full_name}`} onClick={() => removeStaff(m)}><Trash2 className="size-4" aria-hidden /></Button>}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        {isAdmin && members.data && members.data.invites.length > 0 && (
          <Card className="animate-enter shadow-card [animation-delay:70ms]">
            <CardHeader>
              <CardTitle as="h2">Waiting for a reply ({members.data.invites.length})</CardTitle>
              <CardDescription>People join only when they accept. Someone without an account sees the invite after signing up with that email.</CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="max-h-80 divide-y divide-line overflow-y-auto">
                {members.data.invites.map((i) => (
                  <li key={i.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                    <span className="min-w-0 truncate">{i.email} <span className="text-muted">· {i.role}</span></span>
                    <Button size="sm" variant="ghost" onClick={() => revoke(i.id)}>Withdraw</Button>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}
      </div>

      {isAdmin ? (
        <Card className="animate-enter shadow-card [animation-delay:140ms]">
          <CardHeader>
            <CardTitle as="h2" className="flex items-center gap-2"><Mail className="size-4 text-brand-500" aria-hidden /> Bulk invite</CardTitle>
            <CardDescription>Paste emails or load a CSV. Each person gets an email and must accept.{seatsLeft !== null ? ` ${seatsLeft} seat${seatsLeft === 1 ? "" : "s"} free.` : ""}</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={invite} className="space-y-3">
              {error && <Alert>{error}</Alert>}
              <Field label="Emails" htmlFor="bi-emails" hint={count ? `${count} address${count === 1 ? "" : "es"}` : "One per line, or separated by commas"}>
                <Textarea id="bi-emails" rows={7} value={emails} onChange={(e) => setEmails(e.target.value)} placeholder={"rafi@example.com\nnusrat@example.com"} className="font-mono text-sm" />
              </Field>
              <div className="flex gap-2">
                <Select aria-label="Invite as" value={role} onChange={(e) => setRole(e.target.value as MemberRole)} className="flex-1">
                  <option value="student">As students</option>
                  <option value="teacher">As teachers</option>
                  <option value="admin">As admins</option>
                </Select>
                <input ref={file} type="file" accept=".csv,.txt,text/csv,text/plain" className="sr-only" id="bi-file" onChange={(e) => readCsv(e.target.files?.[0])} />
                <Button type="button" variant="secondary" onClick={() => file.current?.click()}><Upload className="size-4" aria-hidden /> CSV</Button>
              </div>
              <Button type="submit" loading={saving} disabled={!count} className="w-full">Send {count || ""} invite{count === 1 ? "" : "s"}</Button>
            </form>
            {result && (
              <div className="mt-4 space-y-2 text-sm" role="status">
                <p className="font-medium text-success">{result.invited.length} invited.</p>
                {result.skipped.length > 0 && (
                  <details>
                    <summary className="cursor-pointer text-muted">{result.skipped.length} skipped</summary>
                    <ul className="mt-2 max-h-48 space-y-1 overflow-y-auto">
                      {result.skipped.map((s) => <li key={s.email}><span className="font-mono">{s.email}</span> <span className="text-muted">— {s.reason}</span></li>)}
                    </ul>
                  </details>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      ) : (
        <Card className="animate-enter shadow-card">
          <CardContent className="py-6 text-sm text-muted">Ask your institution admin to invite students or teachers.</CardContent>
        </Card>
      )}
    </div>
  );
}
