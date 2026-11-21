import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Mapa, lista, ficha y "Ayudar a mi comunidad" en un móvil emulado, con la API simulada. */

const POINT = {
  kind: "critical_point", code: "PC-3J8D2W1M", status: { code: "CONFIRMED", label: "Problema confirmado", color: "red" },
  category: { code: "ACCUMULATED_WASTE", name: "Basura acumulada" }, recurrence: 1, lat: 6.305, lon: -75.569,
  neighborhood: "Tejelo", updated_at: "2026-11-18T12:00:00Z", distance_m: null,
};
const PENDING = {
  ...POINT, kind: "report", code: "EV-7K3M9Q2A", recurrence: 0,
  status: { code: "PENDING_VERIFICATION", label: "Pendiente de verificación", color: "yellow" },
};
const PLACE = {
  code: POINT.code, status: POINT.status, category: POINT.category, territory: { neighborhood: "Tejelo", commune: "Castilla" },
  public_location: { lat: 6.305, lon: -75.569 }, first_reported_at: "2026-11-10T12:00:00Z", reports_count: 3, recurrence_count: 1,
  photos: [], validation_summary: { still_present: 2, appears_clean: 0, last_at: "2026-11-18T12:00:00Z" },
  interventions: [{ status: "Terminada", started_at: "2026-11-11T12:00:00Z", completed_at: "2026-11-12T12:00:00Z",
    organization: "Emvarias", photos_before: [], photos_after: [] }],
  history: [{ at: "2026-11-10T12:00:00Z", label: "Problema confirmado" }, { at: "2026-11-15T12:00:00Z", label: "El problema volvió a aparecer" }],
};

async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
}

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/categories", (r) =>
    r.fulfill({ json: [{ code: "ACCUMULATED_WASTE", name: "Basura acumulada", help: "", icon: "", handling: "STANDARD",
      safety_warning: null, emergency_notice: null, subtypes: null }] }),
  );
  await page.route("**/api/v1/map/features**", (r) =>
    r.fulfill({ json: { type: "FeatureCollection", truncated: false, features: [POINT, PENDING].map((i) => ({
      type: "Feature", geometry: { type: "Point", coordinates: [i.lon, i.lat] }, properties: i })) } }),
  );
  await page.route("**/api/v1/critical-points/PC-3J8D2W1M", (r) => r.fulfill({ json: PLACE }));
});

test("mapa con lista equivalente, filtros y ficha con confirmación", async ({ page }) => {
  const listRequests: string[] = [];
  await page.route("**/api/v1/map/items**", (r) => {
    listRequests.push(r.request().url());
    return r.fulfill({ json: { items: [POINT, PENDING], next_cursor: null } });
  });
  let sent: string | null = null;
  await page.route("**/api/v1/critical-points/PC-3J8D2W1M/validations", (r) => {
    sent = r.request().postData();
    return r.fulfill({ status: 201, json: { id: "x", message: "Gracias. Tu confirmación ayuda a revisar este lugar." } });
  });

  await page.goto("/inicio");
  await page.getByRole("link", { name: "Ver mapa ambiental" }).click();
  await expect(page.getByRole("heading", { name: "Mapa ambiental" })).toBeFocused();
  await expect(page.getByRole("region", { name: /Mapa de lugares reportados/ })).toBeVisible();
  await expectAccessible(page);

  await page.getByRole("button", { name: "Lista" }).click();
  await expect(page.getByRole("button", { name: "Lista" })).toHaveAttribute("aria-pressed", "true");
  const list = page.getByRole("list", { name: "Lugares" });
  await expect(list.getByText("Problema confirmado")).toBeVisible(); // estado en texto, no solo color
  await expect(list.getByText("Pendiente de verificación")).toBeVisible();
  await expectAccessible(page);

  await page.getByLabel("Estado").selectOption("CONFIRMED");
  await expect.poll(() => listRequests.at(-1)).toContain("status=CONFIRMED");

  await page.getByRole("link", { name: /Ver detalle: Basura acumulada en Tejelo/ }).first().click();
  await expect(page.getByRole("heading", { name: "Basura acumulada" })).toBeFocused();
  await expect(page.getByText("3 vecinos reportaron este lugar")).toBeVisible();
  await expect(page.getByText("2 vecinos confirmaron que sigue ahí.")).toBeVisible();
  await expect(page.getByText("El problema volvió a aparecer")).toBeVisible();
  await expect(page.getByText(/Terminada, a cargo de Emvarias/)).toBeVisible();
  await expectAccessible(page);

  await page.getByRole("button", { name: "Sí, todavía está ahí" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Gracias" })).toBeVisible();
  expect(sent).toContain("STILL_PRESENT");
  expect(sent).toContain('name="device_id"');
});

test("ayudar a mi comunidad lista lo que necesita confirmación", async ({ page }) => {
  await page.route("**/api/v1/community/needs-verification**", (r) => r.fulfill({ json: { items: [PENDING], next_cursor: null } }));
  await page.goto("/ayudar");
  await expect(page.getByRole("heading", { name: "Ayudar a mi comunidad" })).toBeFocused();
  const list = page.getByRole("list", { name: "Lugares que necesitan confirmación" });
  await expect(list.getByText("Pendiente de verificación")).toBeVisible();
  await expect(list.getByRole("link", { name: /Confirmar cómo está/ })).toHaveAttribute("href", "/r/EV-7K3M9Q2A");
  await expectAccessible(page);
});

test("la presentación explica el proyecto y lleva a la app", async ({ page }) => {
  await page.route("**/api/v1/summary", (r) =>
    r.fulfill({ json: { as_of: "2026-11-18T12:00:00Z", indicators: [
      { code: "ACTIVE_CRITICAL_POINTS", label: "Puntos críticos activos", value: 4, definition: "No incluye reportes pendientes." },
    ] } }),
  );
  await page.route("**/api/v1/coverage", (r) => r.fulfill({ json: [] }));
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "Reportes de basura en Tejelo" })).toBeFocused();
  await expect(page.getByRole("region", { name: "Cómo reportar en Tejelo" })).toContainText("Toma una foto");
  await expect(page.getByRole("region", { name: "Qué pasa después de reportar" })).toContainText("Limpieza verificada");
  await expect(page.getByText("lugares con el problema activo")).toBeVisible(); // sin jerga (Q-1)
  await expect(page.getByText("Confirmados y aún sin limpieza verificada.")).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("link", { name: "Entrar a EcoVision" }).click();
  await expect(page).toHaveURL(/\/inicio$/);
  await expect(page.getByRole("navigation", { name: "Acciones principales" })).toBeVisible();
});
