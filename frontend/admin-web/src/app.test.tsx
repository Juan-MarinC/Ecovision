import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { decide, login, type ReportDetail as Detail } from "./api";
import { ReportDetail } from "./pages/ReportDetail";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  sessionStorage.clear();
});

const DETAIL: Detail = {
  id: "01a1eccc-683a-759f-a6c8-f8b39098e75f", public_code: "EV-7K3M9Q2A", category_code: "ACCUMULATED_WASTE",
  category: "Basura acumulada", special_subtype: null, description: "Bolsas en la esquina", status: "UNDER_REVIEW", version: 2,
  submitted_at: "2026-11-18T12:00:00Z", neighborhood: "Tejelo", lat: 6.305, lon: -75.569, location_source: "GPS",
  location_accuracy_m: 8, critical_point_id: null, duplicate_of_code: null, info_request: null,
  photos: [{ id: "m1", url: "/api/v1/admin/reports/x/photos/m1", moderation_status: "PENDING" }],
  history: [{ from_status: null, to_status: "RECEIVED", actor_type: "REPORTER", reason_code: null, at: "2026-11-18T12:00:00Z" }],
  duplicate_candidates: [],
  nearby_points: [{ id: "p1", public_code: "PC-AAAA1111", status: "RESOLVED", distance_m: 12, suggested_mode: "REOPEN" }],
};

function respond(...bodies: [unknown, number?][]) {
  const fn = vi.fn(async (_url: string, _init?: RequestInit) => {
    const [body, status = 200] = bodies.length > 1 ? (bodies.shift() as [unknown, number?]) : bodies[0];
    return new Response(JSON.stringify(body), { status });
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

describe("cliente del panel", () => {
  it("guarda el CSRF del login y lo envía con la versión (If-Match) en cada decisión", async () => {
    const fetchMock = respond([{ csrf_token: "csrf-1", user: { id: "u", email: "a@b.c", roles: [] } }], [{ status: "ACCEPTED", version: 3 }]);
    await login("a@b.c", "secreto");
    await decide("r1", 2, { decision: "ACCEPT", point_mode: "NEW" });
    const headers = new Headers(fetchMock.mock.calls[1][1]?.headers);
    expect(headers.get("X-CSRF-Token")).toBe("csrf-1");
    expect(headers.get("If-Match")).toBe('"2"');
    expect(JSON.parse(String(fetchMock.mock.calls[1][1]?.body))).toEqual({ decision: "ACCEPT", point_mode: "NEW" });
  });
});

describe("verificación de un reporte", () => {
  it("propone reabrir un punto solucionado cercano (RN-11) y envía esa decisión", async () => {
    const fetchMock = respond([DETAIL], [{ status: "ACCEPTED", version: 3 }], [{ ...DETAIL, status: "ACCEPTED", version: 3 }]);
    render(<ReportDetail id={DETAIL.id} />);
    fireEvent.click(await screen.findByRole("radio", { name: /Reabrir PC-AAAA1111/ }));
    fireEvent.click(screen.getByRole("button", { name: "Aceptar reporte" }));
    expect(await screen.findByText("Reporte aceptado.")).toBeInTheDocument();
    // El aviso aparece ya con el estado nuevo: no quedan acciones sobre una versión vieja.
    expect(screen.getByText(/Este reporte ya tiene una decisión: Aceptado/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Aceptar reporte" })).not.toBeInTheDocument();
    expect(JSON.parse(String(fetchMock.mock.calls[1][1]?.body))).toEqual({ decision: "ACCEPT", point_mode: "REOPEN", point_id: "p1" });
  });

  it("si otra persona cambió el reporte, avisa y recarga la versión actual", async () => {
    respond([DETAIL], [{ code: "VERSION_CONFLICT", detail: "cambió" }, 412], [{ ...DETAIL, status: "REJECTED", version: 3 }]);
    render(<ReportDetail id={DETAIL.id} />);
    fireEvent.click(await screen.findByRole("button", { name: "Rechazar reporte" }));
    expect(await screen.findByText(/Otra persona cambió este reporte/)).toBeInTheDocument();
    expect(await screen.findByText(/Este reporte ya tiene una decisión: Rechazado/)).toBeInTheDocument();
  });

  it("muestra la foto privada con su estado y la opción de aprobarla", async () => {
    respond([DETAIL]);
    render(<ReportDetail id={DETAIL.id} />);
    expect(await screen.findByAltText("Foto 1 del reporte EV-7K3M9Q2A")).toBeInTheDocument();
    expect(screen.getByText("Sin moderar (privada)")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Aprobar y publicar" })).toBeEnabled();
  });
});

describe("punto crítico", () => {
  const POINT = {
    id: "01a1eccc-65a1-76a7-b0b7-bb1bf02b80c4", public_code: "PC-GFN4ADWZ", status: "CLEANUP_PENDING_VERIFICATION" as const,
    version: 3, recurrence_count: 0, neighborhood: "Tejelo", lat: 6.305, lon: -75.569, opened_at: "2026-11-18T12:00:00Z",
    resolved_at: null, reports: [{ id: "r1", public_code: "EV-7K3M9Q2A", submitted_at: "2026-11-18T12:00:00Z" }],
    interventions: [{ id: "i1", status: "COMPLETED" as const, organization_id: null, responsible_name: "JAC", planned_date: null,
      started_at: "2026-11-18T13:00:00Z", completed_at: "2026-11-18T14:00:00Z", observations: null, version: 3,
      photos: [{ id: "after-1", phase: "AFTER" as const, url: "/x", moderation_status: "PENDING" as const }] }],
    verifications: [], history: [],
  };

  it("aprueba la limpieza con las fotos de después como evidencia y la versión vista (RN-12)", async () => {
    const { PointDetail } = await import("./pages/PointDetail");
    const fetchMock = respond([POINT], [{ status: "RESOLVED", version: 4 }], [{ ...POINT, status: "RESOLVED", version: 4 }]);
    render(<PointDetail id={POINT.id} />);
    fireEvent.click(await screen.findByRole("button", { name: "Aprobar limpieza" }));
    expect(await screen.findByText("Limpieza verificada: el lugar queda en verde.")).toBeInTheDocument();
    const [url, init] = fetchMock.mock.calls[1];
    expect(url).toBe(`/api/v1/admin/critical-points/${POINT.id}/cleanup-verification`);
    expect(new Headers(init?.headers).get("If-Match")).toBe('"3"');
    expect(JSON.parse(String(init?.body))).toEqual({ decision: "APPROVED", evidence_media_ids: ["after-1"] });
    expect(screen.queryByRole("button", { name: "Aprobar limpieza" })).not.toBeInTheDocument();
  });

  it("una limpieza programada se puede iniciar desde la ficha", async () => {
    const { PointDetail } = await import("./pages/PointDetail");
    const planned = { ...POINT, status: "CONFIRMED" as const, interventions: [{ ...POINT.interventions[0], status: "PLANNED" as const, photos: [] }] };
    const fetchMock = respond([planned], [{ status: "IN_PROGRESS", version: 2 }], [planned]);
    render(<PointDetail id={POINT.id} />);
    fireEvent.click(await screen.findByRole("button", { name: "Iniciar limpieza" }));
    expect(await screen.findByText(/Limpieza iniciada/)).toBeInTheDocument();
    expect(fetchMock.mock.calls[1][0]).toBe("/api/v1/admin/interventions/i1/start");
  });
});

describe("segundo factor (ADR-0008)", () => {
  it("si la cuenta tiene TOTP, pide el código y lo reenvía con las mismas credenciales", async () => {
    const { Login } = await import("./pages/Login");
    const user = { id: "u", email: "a@b.c", roles: [], mfa_enabled: true, mfa_required: true };
    const fetchMock = respond([{ code: "MFA_REQUIRED", detail: "Escribe el código" }, 401], [{ csrf_token: "c", user }]);
    const onLogin = vi.fn();
    render(<Login onLogin={onLogin} />);
    fireEvent.change(screen.getByLabelText("Correo"), { target: { value: "a@b.c" } });
    fireEvent.change(screen.getByLabelText("Contraseña"), { target: { value: "secreto-largo" } });
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    const code = await screen.findByLabelText("Código de tu app de autenticación");
    expect(code).toHaveFocus();
    fireEvent.change(code, { target: { value: "123456" } });
    fireEvent.click(screen.getByRole("button", { name: "Verificar código" }));
    await vi.waitFor(() => expect(onLogin).toHaveBeenCalledWith(user));
    expect(JSON.parse(String(fetchMock.mock.calls[1][1]?.body))).toEqual({ email: "a@b.c", password: "secreto-largo", totp_code: "123456" });
  });
});
