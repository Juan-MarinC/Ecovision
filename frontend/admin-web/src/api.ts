/** Cliente de la API del panel (API_DESIGN §3). La sesión viaja en una cookie HttpOnly; el token
 * CSRF solo se entrega al iniciar sesión, así que se guarda en sessionStorage (por pestaña). */

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
  }
}

const CSRF_KEY = "ev-admin-csrf";
type Listener = () => void;
let onSessionLost: Listener = () => {};

export function setSessionLostHandler(fn: Listener): void {
  onSessionLost = fn;
}

function csrf(): string | null {
  try {
    return sessionStorage.getItem(CSRF_KEY);
  } catch {
    return null;
  }
}

export async function request<T>(path: string, init: RequestInit & { version?: number } = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const method = (init.method ?? "GET").toUpperCase();
  if (method !== "GET") {
    const token = csrf();
    if (token) headers.set("X-CSRF-Token", token);
    if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  }
  // Concurrencia optimista: la versión que el moderador está viendo (If-Match, API_DESIGN §1).
  if (init.version !== undefined) headers.set("If-Match", `"${init.version}"`);
  let response: Response;
  try {
    response = await fetch(path, { ...init, headers, credentials: "same-origin" });
  } catch {
    throw new ApiError("No hay conexión con el servidor. Inténtalo de nuevo.", 0, "OFFLINE");
  }
  if (response.status === 204) return undefined as T;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    if (response.status === 401 || body.code === "CSRF_FAILED") onSessionLost();
    throw new ApiError(body.detail ?? body.title ?? "Algo salió mal.", response.status, body.code ?? "ERROR");
  }
  return body as T;
}

const json = (method: string, body: unknown, version?: number): RequestInit & { version?: number } => ({
  method,
  body: JSON.stringify(body),
  version,
});

// --- Sesión -------------------------------------------------------------------------------------

export type Me = { id: string; email: string; roles: { role: string; territory_id: string | null; organization_id: string | null }[] };

export async function login(email: string, password: string): Promise<Me> {
  const r = await request<{ csrf_token: string; user: Me }>("/api/v1/admin/auth/login", json("POST", { email, password }));
  sessionStorage.setItem(CSRF_KEY, r.csrf_token);
  return r.user;
}

export const me = () => request<Me>("/api/v1/admin/auth/me");

export async function logout(): Promise<void> {
  try {
    await request<void>("/api/v1/admin/auth/logout", { method: "POST" });
  } finally {
    sessionStorage.removeItem(CSRF_KEY);
  }
}

// --- Dashboard ----------------------------------------------------------------------------------

export type Indicator = { code: string; label: string; value: number; definition: string };
export type Dashboard = {
  indicators: Indicator[];
  as_of: string;
  recent_reports: { public_code: string; category_code: string; status: string; submitted_at: string }[];
};
export const getDashboard = () => request<Dashboard>("/api/v1/admin/analytics/dashboard");

// --- Moderación ---------------------------------------------------------------------------------

export type ReportStatus = "RECEIVED" | "UNDER_REVIEW" | "NEEDS_INFO" | "ACCEPTED" | "REJECTED" | "DUPLICATE";

export type QueueItem = {
  id: string;
  public_code: string;
  category: string;
  status: ReportStatus;
  submitted_at: string;
  neighborhood: string;
  photo_count: number;
  special: boolean;
};

export const getQueue = (statuses: ReportStatus[], cursor: string | null) => {
  const q = new URLSearchParams();
  statuses.forEach((s) => q.append("status", s));
  if (cursor) q.set("cursor", cursor);
  return request<{ items: QueueItem[]; next_cursor: string | null }>(`/api/v1/admin/reports?${q}`);
};

export type ReportDetail = {
  id: string;
  public_code: string;
  category_code: string;
  category: string;
  special_subtype: string | null;
  description: string | null;
  status: ReportStatus;
  version: number;
  submitted_at: string;
  neighborhood: string;
  lat: number;
  lon: number;
  location_source: string;
  location_accuracy_m: number | null;
  critical_point_id: string | null;
  duplicate_of_code: string | null;
  info_request: string | null;
  photos: { id: string; url: string; moderation_status: "PENDING" | "APPROVED" | "REJECTED" }[];
  history: { from_status: string | null; to_status: string; actor_type: string; reason_code: string | null; at: string }[];
  duplicate_candidates: { id: string; public_code: string; status: ReportStatus; submitted_at: string; distance_m: number }[];
  nearby_points: { id: string; public_code: string; status: string; distance_m: number; suggested_mode: "LINK" | "REOPEN" }[];
};

export const getReport = (id: string) => request<ReportDetail>(`/api/v1/admin/reports/${id}`);

export const startReview = (id: string, version: number) =>
  request<{ status: ReportStatus; version: number }>(`/api/v1/admin/reports/${id}/review`, { method: "POST", version });

export type Decision =
  | { decision: "ACCEPT"; point_mode: "NEW" | "LINK" | "REOPEN"; point_id?: string }
  | { decision: "REJECT"; reason: string }
  | { decision: "MARK_DUPLICATE"; duplicate_of: string }
  | { decision: "REQUEST_INFO"; message: string };

export const decide = (id: string, version: number, d: Decision) =>
  request<{ status: ReportStatus; version: number }>(`/api/v1/admin/reports/${id}/decisions`, json("POST", d, version));

export const moderatePhoto = (mediaId: string, decision: "APPROVE" | "REJECT") =>
  request<{ moderation_status: string }>(`/api/v1/admin/media/${mediaId}/moderation`, json("POST", { decision }));
