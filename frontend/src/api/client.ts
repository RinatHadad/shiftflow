import { QueryClient, useQuery, useMutation } from "@tanstack/react-query";
export type Person = { id: string; full_name: string };
export type Actor = Person & {
  system_role: "SHIFT_MANAGER" | "HR_ADMIN" | "EMPLOYEE";
};
export type Role = { id: string; name: string; is_active: boolean };
export type Employee = Person & { job_role_ids: string[] };
export type AvailabilityResponse = {
  employee_id: string;
  full_name: string;
  is_active: boolean;
  mark: "AVAILABLE" | "UNAVAILABLE" | null;
};
export type Items<T> = { items: T[] };
export type Week = {
  id: string;
  week_start_date: string;
  status: string;
  shift_slot_count?: number;
  published_at?: string | null;
  weekly_hour_cap_at_publish?: number | null;
};
export type Weeks = Items<Week> & {
  business_timezone: string;
  page: number;
  page_size: number;
  total: number;
};
export type Slot = {
  id: string;
  start_time: string;
  end_time: string;
  start_date: string;
  required_job_role: Role;
  assigned_employee?: Person | null;
  assigned_via_override?: boolean;
  is_holiday_shift: boolean;
  my_mark?: string;
};
export type Schedule = Week & {
  shift_slots: Slot[];
  holiday_dates?: string[];
  business_timezone: string;
  holiday_status?: { calendar_year: number; status: string }[];
};
export type Finding = {
  employee_id: string;
  rule_code: string;
  shift_slot_ids: string[];
  measured_hours?: number;
  limit_hours?: number;
};
export type Offer = {
  id: string;
  shift_slot: Slot;
  status: string;
  my_role?: string;
  other_party_display_name?: string;
  offering_employee?: Person;
  claimant?: Person;
  rejection_reason?: string;
};
export type Change = {
  path: string;
  method?: "POST" | "PATCH" | "PUT" | "DELETE";
  body?: Record<string, unknown>;
  done?: (result: Result) => void;
};
type Result = {
  id?: string;
  availability_warnings?: { employee_id: string }[];
  status?: string;
};
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public violations: Finding[] = [],
    public code = "",
  ) {
    super(message);
  }
}
export const cache = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (n, e) =>
        n < 1 &&
        (!(e instanceof ApiError) || e.status >= 500 || e.status === 0),
    },
  },
});
export function csrf(cookie: string) {
  return (
    cookie
      .split(";")
      .map((c) => c.trim())
      .find((c) => c.startsWith("shiftflow_csrf="))
      ?.slice(15) ?? ""
  );
}
export async function request<T>(
  path: string,
  method = "GET",
  body?: unknown,
  signal?: AbortSignal,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET" && path !== "/auth/login")
    headers["X-CSRF-Token"] = csrf(document.cookie);
  let response: Response;
  try {
    response = await fetch(
      (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000") +
        "/api/v1" +
        path,
      {
        method,
        body: JSON.stringify(body),
        headers,
        credentials: "include",
        signal,
      },
    );
  } catch (e) {
    if (signal?.aborted) throw e;
    throw new ApiError(0, "Cannot reach ShiftFlow. Check the API connection.");
  }
  if (!response.ok) {
    const detail = (await response.json().catch(() => ({}))).detail;
    if (
      response.status === 401 &&
      path !== "/auth/login" &&
      path !== "/auth/me"
    ) {
      cache.removeQueries({ predicate: (q) => q.queryKey[0] !== "/auth/me" });
      cache.setQueryData(["/auth/me"], null);
    }
    if (detail?.code === "CSRF_FAILED")
      void cache.invalidateQueries({ queryKey: ["/auth/me"] });
    throw new ApiError(
      response.status,
      detail?.message || "Request failed. Please try again.",
      detail?.violations,
      detail?.code,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export function useGet<T>(path: string, enabled = true) {
  return useQuery({
    queryKey: [path],
    queryFn: ({ signal }) => request<T>(path, "GET", undefined, signal),
    enabled,
  });
}
export function useChange() {
  return useMutation({
    mutationFn: (c: Change) =>
      request<Result>(c.path, c.method || "POST", c.body),
    onSuccess: async (data, c) => {
      await cache.invalidateQueries({
        predicate: (q) => q.queryKey[0] !== "/auth/me",
      });
      c.done?.(data);
    },
  });
}
