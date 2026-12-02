/** Cliente de la API pública (API_DESIGN §2). Los errores llegan en RFC 9457 con textos
 * pensados para el ciudadano: se muestran tal cual. */

export type Category = {
  code: string;
  name: string;
  help: string;
  icon: string;
  handling: "STANDARD" | "SPECIAL";
  safety_warning: string | null;
  emergency_notice: string | null;
  subtypes: string[] | null;
};

export type Status = { code: string; label: string; color: string };
export type Place = { neighborhood: { name: string }; commune: { name: string }; reporting_enabled: boolean };

export type SubmitResult = {
  public_code: string;
  reporter_token: string;
  status: Status;
  submitted_at: string;
  territory: { neighborhood: string; commune: string };
};

export type Community = { still_present: number; appears_clean: number; last_at: string | null };

export type PublicReport = {
  public_code: string;
  category: string;
  status: Status;
  submitted_at: string;
  territory: { neighborhood: string; commune: string };
  photos: string[];
  info_request: string | null;
  critical_point_code: string | null;
  merged_into: string | null;
  validation_summary: Community | null;
  history: { at: string; label: string }[];
};

/** Elemento del mapa y de la lista: un pendiente ("report") o un lugar ("critical_point"). */
export type MapItem = {
  kind: "report" | "critical_point";
  code: string;
  status: Status;
  category: { code: string; name: string } | null;
  recurrence: number;
  lat: number;
  lon: number;
  neighborhood: string;
  updated_at: string;
  distance_m: number | null;
};

export type PlaceDetail = {
  code: string;
  status: Status;
  category: { code: string; name: string } | null;
  territory: { neighborhood: string; commune: string };
  first_reported_at: string;
  reports_count: number;
  recurrence_count: number;
  photos: string[];
  validation_summary: Community;
  interventions: {
    status: string;
    started_at: string | null;
    completed_at: string | null;
    organization: string | null;
    photos_before: string[];
    photos_after: string[];
  }[];
  history: { at: string; label: string }[];
};

export type Filters = { status: string; category: string };

function query(params: Record<string, string | number | null | undefined>): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== null && v !== undefined && v !== "") q.set(k, String(v));
  return q.toString();
}

export const getMapFeatures = (bbox: [number, number, number, number], f: Filters) =>
  request<{ truncated: boolean; features: { geometry: { coordinates: [number, number] }; properties: Omit<MapItem, "lat" | "lon" | "distance_m"> }[] }>(
    `/api/v1/map/features?${query({ bbox: bbox.join(","), status: f.status, category: f.category })}`,
  );

export const getMapItems = (f: Filters, near: [number, number] | null, cursor: string | null) =>
  request<{ items: MapItem[]; next_cursor: string | null }>(
    `/api/v1/map/items?${query({ status: f.status, category: f.category, near: near?.join(","), cursor, limit: 20 })}`,
  );

export const getNeedsVerification = (near: [number, number] | null) =>
  request<{ items: MapItem[] }>(`/api/v1/community/needs-verification?${query({ near: near?.join(","), limit: 20 })}`);

export const getPlace = (code: string) => request<PlaceDetail>(`/api/v1/critical-points/${encodeURIComponent(code)}`);

export type ValidationKind = "STILL_PRESENT" | "APPEARS_CLEAN" | "PHOTO_ONLY";

/** Confirmación ciudadana (RN-13: aporta evidencia, nunca cambia el estado). */
export function validate(
  kind: "report" | "critical_point",
  code: string,
  v: ValidationKind,
  idempotencyKey: string,
  photo?: Blob,
) {
  const form = new FormData();
  form.set("kind", v);
  form.set("device_id", deviceId());
  if (photo) form.set("photo", photo, "foto.jpg");
  const base = kind === "report" ? "reports" : "critical-points";
  return request<{ id: string; message: string }>(`/api/v1/${base}/${encodeURIComponent(code)}/validations`, {
    method: "POST",
    headers: { "Idempotency-Key": idempotencyKey },
    body: form,
  });
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
  ) {
    super(message);
  }
}

/** Sin conexión o servidor caído: el borrador se conserva y se puede reintentar. */
export const OFFLINE = "OFFLINE";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch {
    throw new ApiError("No pudimos conectarnos. Revisa tu internet e inténtalo de nuevo.", 0, OFFLINE);
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body.detail ?? body.title ?? "Algo salió mal. Inténtalo de nuevo en un momento.";
    throw new ApiError(detail, response.status, body.code ?? "ERROR");
  }
  return body as T;
}

export const getCategories = () => request<Category[]>("/api/v1/categories");

export type CoverageArea = { id: string; level: string; name: string; bbox: [number, number, number, number] };
export const getCoverage = () => request<CoverageArea[]>("/api/v1/coverage");

export const locate = (lat: number, lon: number) =>
  request<Place>(`/api/v1/territories/locate?lat=${lat}&lon=${lon}`);

/** Token guardado al enviar el reporte: con él, la consulta incluye el mensaje del moderador. */
function reporterToken(code: string): string | null {
  try {
    return localStorage.getItem(`ev-token:${code.trim().toUpperCase()}`);
  } catch {
    return null;
  }
}

export const getReport = (code: string) => {
  const token = reporterToken(code);
  return request<PublicReport>(
    `/api/v1/reports/${encodeURIComponent(code)}`,
    token ? { headers: { "X-Reporter-Token": token } } : undefined,
  );
};

export type SubmitInput = {
  idempotencyKey: string;
  category: string;
  subtype: string | null;
  lat: number;
  lon: number;
  source: "GPS" | "MANUAL" | "GPS_ADJUSTED";
  accuracy: number | null;
  description: string;
  aiConsent: boolean;
  photo: Blob;
};

export function submitReport(input: SubmitInput): Promise<SubmitResult> {
  const form = new FormData();
  form.set("category_code", input.category);
  if (input.subtype) form.set("special_subtype", input.subtype);
  form.set("lat", String(input.lat));
  form.set("lon", String(input.lon));
  form.set("location_source", input.source);
  if (input.accuracy !== null) form.set("location_accuracy_m", String(Math.round(input.accuracy)));
  if (input.description.trim()) form.set("description", input.description.trim());
  form.set("ai_training_consent", String(input.aiConsent));
  form.set("device_id", deviceId());
  form.set("photo", input.photo, "foto.jpg");
  return request<SubmitResult>("/api/v1/reports", {
    method: "POST",
    body: form,
    // La misma clave en cada reintento: el servidor no duplica y devuelve el mismo código.
    headers: { "Idempotency-Key": input.idempotencyKey },
  });
}

/** Identificador aleatorio del dispositivo (no es una huella del navegador): solo antiabuso. */
export function deviceId(): string {
  let id = localStorage.getItem("ev-device");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("ev-device", id);
  }
  return id;
}

export type Indicator = { code: string; label: string; value: number; definition: string };
export const getSummary = () => request<{ indicators: Indicator[]; as_of: string }>("/api/v1/summary");
