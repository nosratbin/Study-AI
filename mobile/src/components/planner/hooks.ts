/** Planner, tracking and scoreboard requests. Keys live under "planner", so any planner change refreshes them all. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { PLANNER_KEY, todayTasksKey } from "@/components/home/use-today-tasks";
import { api, type ApiError } from "@/lib/api";
import { useApiQuery } from "@/lib/query";
import type { GoogleEvent, GoogleStatus, Scoreboard, StudyTask, TrackingBoard, WorkSession } from "@/lib/types";

export const rangeKey = (from: string, to: string) => todayTasksKey(`${from}..${to}`);
export const useTasks = (from: string, to: string) => useApiQuery<StudyTask[]>(rangeKey(from, to), `/planner/tasks?from=${from}&to=${to}`);
export const useTracking = () => useApiQuery<TrackingBoard>(["planner", "tracking"], "/planner/tracking");
export const useScoreboard = () => useApiQuery<Scoreboard>(["planner", "scoreboard"], "/planner/scoreboard");
export const useGoogleStatus = () => useApiQuery<GoogleStatus>(["google", "status"], "/google/status");

/** A planner write. `networkMode: "always"` makes it fail at once when offline instead of waiting with a spinner. */
function usePlannerWrite<T, V>(mutationFn: (v: V) => Promise<T>) {
  const qc = useQueryClient();
  return useMutation<T, ApiError, V>({ mutationFn, networkMode: "always", onSuccess: () => void qc.invalidateQueries({ queryKey: PLANNER_KEY }) });
}

export interface NewTask {
  title: string;
  due_on: string;
  planned_minutes: number;
  start_time: string | null;
}

export const useAddTask = () => usePlannerWrite((body: NewTask) => api<StudyTask>("/planner/tasks", { method: "POST", body }));
export const useDeleteTask = () => usePlannerWrite((id: string) => api<void>(`/planner/tasks/${id}`, { method: "DELETE" }));
export const useSyncGoogle = () => usePlannerWrite((_: void) => api<StudyTask[]>("/planner/tasks/sync-google", { method: "POST" }));
export const useDeleteSession = () => usePlannerWrite((id: string) => api<void>(`/planner/sessions/${id}`, { method: "DELETE" }));

/** Log a finished focus round. While offline this one waits and is sent when the connection returns. */
export function useLogSession() {
  const qc = useQueryClient();
  return useMutation<WorkSession, ApiError, number>({
    mutationFn: (minutes) => api<WorkSession>("/planner/sessions", { method: "POST", body: { minutes } }),
    onSuccess: () => void qc.invalidateQueries({ queryKey: PLANNER_KEY }),
  });
}

/** The task id doubles as the request id: adding the same task again updates its event instead of duplicating it. */
export function useCalendarReminder() {
  return useMutation<GoogleEvent, ApiError, { task: StudyTask; time: string }>({
    networkMode: "always",
    mutationFn: ({ task, time }) =>
      api<GoogleEvent>("/google/calendar/reminder", {
        method: "POST",
        body: {
          title: task.title,
          kind: "study",
          starts_at: `${task.due_on}T${time}:00+06:00`,
          duration_min: Math.max(15, task.planned_minutes),
          remind_minutes: 30,
          request_id: task.id,
        },
      }),
  });
}
