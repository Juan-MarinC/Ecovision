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
