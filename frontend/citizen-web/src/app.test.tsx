import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, getReport, OFFLINE } from "./api";
import { Home } from "./pages/Home";
import { ReportFlow } from "./pages/ReportFlow";
import { scaledSize } from "./photo";

afterEach(() => vi.unstubAllGlobals());

function mockFetch(body: unknown, status = 200) {
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(body), { status })));
}

describe("compresión de foto", () => {
  it("reduce solo lo que supera el lado máximo y conserva la proporción", () => {
    expect(scaledSize(4000, 3000)).toEqual({ width: 1600, height: 1200 });
    expect(scaledSize(800, 600)).toEqual({ width: 800, height: 600 });
  });
});

describe("cliente de API", () => {
  it("muestra al ciudadano el detalle del error RFC 9457", async () => {
    mockFetch({ code: "NOT_FOUND", title: "No encontramos lo que buscas", detail: "No encontramos un reporte con ese código" }, 404);
    await expect(getReport("EV-XXXX")).rejects.toMatchObject({ status: 404, code: "NOT_FOUND", message: "No encontramos un reporte con ese código" });
  });

  it("distingue la falta de conexión para conservar el borrador", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => Promise.reject(new TypeError("Failed to fetch"))));
    const error = await getReport("EV-XXXX").catch((e: ApiError) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).code).toBe(OFFLINE);
  });
});

describe("portada", () => {
  it("ofrece las tres acciones principales (UX §4)", () => {
    render(<Home />);
    const nav = screen.getByRole("navigation", { name: "Acciones principales" });
    expect(nav).toHaveTextContent("Reportar basura");
    expect(nav).toHaveTextContent("Ver mapa ambiental");
    expect(nav).toHaveTextContent("Ayudar a mi comunidad");
  });
});

describe("flujo de reporte", () => {
  const categories = [
    { code: "ACCUMULATED_WASTE", name: "Basura acumulada", help: "Bolsas", icon: "trash-bag", handling: "STANDARD", safety_warning: null, emergency_notice: null, subtypes: null },
    { code: "SPECIAL_HAZARDOUS", name: "Residuos peligrosos o especiales", help: "Pilas", icon: "hazard", handling: "SPECIAL",
      safety_warning: "No toques ni muevas estos residuos.", emergency_notice: "Llama a la línea 123.", subtypes: ["UNKNOWN", "TIRES"] },
  ];

  it("antes de la foto exige confirmar la advertencia de residuos peligrosos (RN-27, RN-28)", async () => {
    mockFetch(categories);
    render(<ReportFlow />);
    fireEvent.click(await screen.findByRole("button", { name: /Residuos peligrosos o especiales/ }));
    expect(await screen.findByRole("heading", { name: "Antes de seguir, cuídate" })).toBeInTheDocument();
    expect(screen.getByText("No toques ni muevas estos residuos.")).toBeInTheDocument();
    expect(screen.getByText("Llama a la línea 123.")).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "No estoy seguro" })).toBeChecked(); // subtipo opcional (DP-2)
  });

  it("ofrece la orientación para animales muertos sin pedir datos (RN-32)", async () => {
    mockFetch(categories);
    render(<ReportFlow />);
    expect(await screen.findByRole("link", { name: "¿Encontraste un animal muerto?" })).toHaveAttribute("href", "/animal");
  });
});

describe("participación ciudadana", () => {
  it("resume los aportes de vecinos sin decir quién (UX §4 Pantalla 5)", async () => {
    const { CommunitySummary } = await import("./components/community");
    render(<CommunitySummary summary={{ still_present: 2, appears_clean: 1, last_at: null }} />);
    expect(screen.getByText("2 vecinos confirmaron que sigue ahí.")).toBeInTheDocument();
    expect(screen.getByText("1 vecino cree que ya lo limpiaron.")).toBeInTheDocument();
  });

  it("una confirmación envía el dispositivo y muestra el mensaje amable del servidor", async () => {
    const { ValidationActions } = await import("./components/community");
    const fetchMock = vi.fn(async (_url: string, _init?: RequestInit) =>
      new Response(JSON.stringify({ code: "ALREADY_VALIDATED_RECENTLY", detail: "Ya nos contaste esto hoy." }), { status: 429 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<ValidationActions kind="critical_point" code="PC-ABC" />);
    fireEvent.click(screen.getByRole("button", { name: "Sí, todavía está ahí" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Ya nos contaste esto hoy.");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/v1/critical-points/PC-ABC/validations");
    const body = init?.body as FormData;
    expect(body.get("kind")).toBe("STILL_PRESENT");
    expect(body.get("device_id")).toBeTruthy();
  });

  it("la tarjeta de la lista lleva el estado en texto y enlaza a su ficha", async () => {
    const { ItemCard } = await import("./components/items");
    const item = {
      kind: "critical_point" as const, code: "PC-ABC", status: { code: "CONFIRMED", label: "Problema confirmado", color: "red" },
      category: { code: "ACCUMULATED_WASTE", name: "Basura acumulada" }, recurrence: 1, lat: 0, lon: 0,
      neighborhood: "Tejelo", updated_at: "2026-11-18T12:00:00Z", distance_m: 120,
    };
    render(<ul><ItemCard item={item} /></ul>);
    expect(screen.getByText("Problema confirmado")).toBeInTheDocument();
    expect(screen.getByText("El problema volvió a aparecer")).toBeInTheDocument();
    expect(screen.getByText(/a 120 m/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Ver detalle: Basura acumulada en Tejelo/ })).toHaveAttribute("href", "/lugar/PC-ABC");
  });
});
