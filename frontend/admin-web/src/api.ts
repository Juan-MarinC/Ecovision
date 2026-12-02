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

export type Me = {
  id: string;
  email: string;
  roles: { role: string; territory_id: string | null; organization_id: string | null }[];
  mfa_enabled: boolean;
  mfa_required: boolean; // ADR-0008: obligatorio para ADMIN
  password_change_required: boolean; // entró con una contraseña temporal
};

/** Cambiar la propia contraseña (mínimo 12 caracteres, fuera de la lista de comunes). */
export const changePassword = (currentPassword: string, newPassword: string) =>
  request<void>("/api/v1/admin/auth/password", json("POST", { current_password: currentPassword, new_password: newPassword }));

// --- Personal (API_DESIGN §3.6, solo ADMIN) ----------------------------------------------------

export type StaffRole = "ADMIN" | "MODERATOR" | "ORG_OPERATOR" | "ANALYST";

export type StaffMember = {
  id: string;
  email: string;
  display_name: string | null;
  status: "ACTIVE" | "DISABLED";
  mfa_enabled: boolean;
  password_change_required: boolean;
  created_at: string;
  last_login_at: string | null;
  roles: { id: string; role: StaffRole; territory_id: string | null; territory_name: string | null; organization_name: string | null }[];
};

export type TerritoryOption = { id: string; level: "COMMUNE" | "NEIGHBORHOOD"; name: string; parent_id: string | null };
export type NewRole = { role: StaffRole; territory_id?: string | null };

export const getStaff = () => request<StaffMember[]>("/api/v1/admin/users");
export const getTerritories = () => request<TerritoryOption[]>("/api/v1/admin/territories");
export const createStaff = (body: { email: string; display_name: string | null } & NewRole) =>
  request<{ id: string; temporary_password: string }>("/api/v1/admin/users", json("POST", body));
export const setStaffStatus = (id: string, status: "ACTIVE" | "DISABLED") =>
  request<void>(`/api/v1/admin/users/${id}`, json("PATCH", { status }));
export const grantRole = (id: string, role: NewRole) => request<{ id: string }>(`/api/v1/admin/users/${id}/roles`, json("POST", role));
export const revokeRole = (id: string, assignmentId: string) =>
  request<void>(`/api/v1/admin/users/${id}/roles/${assignmentId}`, { method: "DELETE" });
export const resetPassword = (id: string) =>
  request<{ id: string; temporary_password: string }>(`/api/v1/admin/users/${id}/password-reset`, { method: "POST" });

/** Si la cuenta tiene TOTP, el primer intento responde MFA_REQUIRED y se repite con el código. */
export async function login(email: string, password: string, totpCode?: string): Promise<Me> {
  const r = await request<{ csrf_token: string; user: Me }>(
    "/api/v1/admin/auth/login",
    json("POST", { email, password, ...(totpCode ? { totp_code: totpCode } : {}) }),
  );
  sessionStorage.setItem(CSRF_KEY, r.csrf_token);
  return r.user;
}

export const me = () => request<Me>("/api/v1/admin/auth/me");

export const startMfa = () => request<{ manual_key: string; otpauth_uri: string }>("/api/v1/admin/auth/mfa/setup", { method: "POST" });

export const confirmMfa = (code: string) => request<void>("/api/v1/admin/auth/mfa/confirm", json("POST", { code }));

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
  photos: { id: string; url: string; moderation_status: "PENDING" | "APPROVED" | "REJECTED"; analysis?: PhotoAnalysis | null }[];
  history: { from_status: string | null; to_status: string; actor_type: string; reason_code: string | null; at: string }[];
  duplicate_candidates: { id: string; public_code: string; status: ReportStatus; submitted_at: string; distance_m: number }[];
  nearby_points: { id: string; public_code: string; status: string; distance_m: number; suggested_mode: "LINK" | "REOPEN" }[];
};

/** «Sugerencia automática» del ai-engine (modo sombra): orienta al moderador, nunca decide. */
export type PhotoAnalysis = {
  status: "COMPLETED" | "FAILED";
  model: string | null;
  quality: { issues?: string[]; width?: number; height?: number } | null;
  detections: { label: string; confidence: number }[];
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

export type PhotoStatus = "PENDING" | "APPROVED" | "REJECTED";

/** Al aprobar, `blur` son las zonas que el servidor borra en la versión pública (fracciones 0-1). */
export const moderatePhoto = (mediaId: string, decision: "APPROVE" | "REJECT", blur: { x: number; y: number; w: number; h: number }[] = []) =>
  request<{ moderation_status: string }>(`/api/v1/admin/media/${mediaId}/moderation`, json("POST", { decision, blur_regions: blur }));

// --- Puntos críticos e intervenciones (API_DESIGN §3.4, §3.5) ------------------------------------

export type PointStatus = "CONFIRMED" | "IN_INTERVENTION" | "CLEANUP_PENDING_VERIFICATION" | "RESOLVED";

export type PointSummary = {
  id: string;
  public_code: string;
  status: PointStatus;
  recurrence_count: number;
  neighborhood: string;
  opened_at: string;
  last_status_change_at: string;
  cleanup_signals: number;
};

export const getPoints = (statuses: PointStatus[], cursor: string | null) => {
  const q = new URLSearchParams();
  statuses.forEach((s) => q.append("status", s));
  if (cursor) q.set("cursor", cursor);
  return request<{ items: PointSummary[]; next_cursor: string | null }>(`/api/v1/admin/critical-points?${q}`);
};

export type InterventionPhoto = { id: string; phase: "BEFORE" | "AFTER"; url: string; moderation_status: "PENDING" | "APPROVED" | "REJECTED" };

export type Intervention = {
  id: string;
  status: "PLANNED" | "IN_PROGRESS" | "COMPLETED" | "CANCELLED";
  organization_id: string | null;
  responsible_name: string | null;
  planned_date: string | null;
  started_at: string | null;
  completed_at: string | null;
  observations: string | null;
  version: number;
  photos: InterventionPhoto[];
};

export type PointDetail = {
  id: string;
  public_code: string;
  status: PointStatus;
  version: number;
  recurrence_count: number;
  neighborhood: string;
  lat: number;
  lon: number;
  opened_at: string;
  resolved_at: string | null;
  reports: { id: string; public_code: string; submitted_at: string }[];
  interventions: Intervention[];
  verifications: { id: string; decision: "APPROVED" | "REJECTED"; intervention_id: string | null; evidence: string[]; notes: string | null; verified_at: string }[];
  history: { from_status: PointStatus | null; to_status: PointStatus; actor_type: string; reason_code: string | null; at: string }[];
};

export const getPoint = (id: string) => request<PointDetail>(`/api/v1/admin/critical-points/${id}`);

export const verifyCleanup = (
  id: string,
  version: number,
  body: { decision: "APPROVED" | "REJECTED"; evidence_media_ids: string[]; intervention_id?: string; notes?: string },
) => request<{ status: PointStatus; version: number }>(`/api/v1/admin/critical-points/${id}/cleanup-verification`, json("POST", body, version));

export const createIntervention = (body: { critical_point_id: string; responsible_name: string; planned_date?: string; observations?: string }) =>
  request<{ id: string; status: string }>("/api/v1/admin/interventions", json("POST", body));

export const changeIntervention = (id: string, action: "start" | "complete" | "cancel", body: Record<string, string> = {}) =>
  request<{ status: string; version: number }>(`/api/v1/admin/interventions/${id}/${action}`, json("POST", body));

export function addInterventionPhoto(id: string, photo: Blob, phase: "BEFORE" | "AFTER") {
  const form = new FormData();
  form.set("photo", photo, "foto.jpg");
  form.set("phase", phase);
  return request<{ id: string; phase: string }>(`/api/v1/admin/interventions/${id}/media`, { method: "POST", body: form });
}
