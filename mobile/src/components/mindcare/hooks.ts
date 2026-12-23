/**
 * MindCare requests. Private data: kept in memory only while a screen shows it (`gcTime: 0`), under its own "mindcare"
 * key, and never read outside the MindCare screens. Writes fail at once when offline (`networkMode: "always"`) so
 * nothing personal waits in a queue.
 */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api, type ApiError } from "@/lib/api";
import { useApiQuery } from "@/lib/query";
import type { Checkin, SupportDirectory, SupportRequest } from "@/lib/types";

const PRIVATE = { gcTime: 0, staleTime: 0 } as const;
const useMindcare = <T>(name: string, path: string) => useApiQuery<T>(["mindcare", name], path, PRIVATE);

export const useCheckins = () => useMindcare<Checkin[]>("checkins", "/mindcare/checkins?days=30");
export const useSupportDirectory = () => useMindcare<SupportDirectory>("resources", "/mindcare/resources");
export const useSupportRequests = () => useMindcare<SupportRequest[]>("requests", "/mindcare/support-requests");

function usePrivateWrite<T, V>(mutationFn: (v: V) => Promise<T>) {
  const qc = useQueryClient();
  return useMutation<T, ApiError, V>({ mutationFn, gcTime: 0, networkMode: "always", onSuccess: () => void qc.invalidateQueries({ queryKey: ["mindcare"] }) });
}

export const useSaveCheckin = () =>
  usePrivateWrite((body: { mood: number; tags: string[]; note: string | null }) => api<Checkin>("/mindcare/checkin", { method: "POST", body }));
export const useDeleteCheckin = () => usePrivateWrite((id: string) => api<void>(`/mindcare/checkins/${id}`, { method: "DELETE" }));
export const useEraseJournal = () => usePrivateWrite((_: void) => api<void>("/mindcare/checkins", { method: "DELETE" }));
export const useRequestSupport = () =>
  usePrivateWrite((body: Pick<SupportRequest, "topic" | "preferred_contact"> & { message: string; phone: string | null }) =>
    api<SupportRequest>("/mindcare/support-requests", { method: "POST", body }),
  );
