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

export type PublicReport = {
  public_code: string;
  category: string;
  status: Status;
  submitted_at: string;
  territory: { neighborhood: string; commune: string };
  info_request: string | null;
  history: { at: string; label: string }[];
};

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
