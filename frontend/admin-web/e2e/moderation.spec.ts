import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Login, resumen, cola y verificación con la API simulada (determinista, sin escribir datos). */

const ID = "01a1eccc-683a-759f-a6c8-f8b39098e75f";
const DETAIL = {
  id: ID, public_code: "EV-7K3M9Q2A", category_code: "SPECIAL_HAZARDOUS", category: "Residuos peligrosos o especiales",
  special_subtype: "TIRES", description: "Llantas en el andén", status: "RECEIVED", version: 1, submitted_at: "2026-11-18T12:00:00Z",
  neighborhood: "Tejelo", lat: 6.305, lon: -75.569, location_source: "GPS", location_accuracy_m: 8, critical_point_id: null,
  duplicate_of_code: null, info_request: null, photos: [], duplicate_candidates: [], nearby_points: [],
  history: [{ from_status: null, to_status: "RECEIVED", actor_type: "REPORTER", reason_code: null, at: "2026-11-18T12:00:00Z" }],
};

async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
}

test("iniciar sesión, ver el resumen y decidir un reporte", async ({ page }) => {
  let loggedIn = false;
  let detail = { ...DETAIL };
  const decisions: { body: unknown; ifMatch: string | undefined; csrf: string | undefined }[] = [];
  await page.route("**/api/v1/admin/auth/me", (r) =>
    loggedIn ? r.fulfill({ json: { id: "u", email: "moderador@example.org", roles: [] } }) : r.fulfill({ status: 401, json: { code: "NOT_AUTHENTICATED" } }),
  );
  await page.route("**/api/v1/admin/auth/login", (r) => {
    loggedIn = true;
    return r.fulfill({ json: { csrf_token: "csrf-e2e", user: { id: "u", email: "moderador@example.org", roles: [] } } });
  });
  await page.route("**/api/v1/admin/analytics/dashboard", (r) =>
    r.fulfill({ json: { as_of: "2026-11-18T12:00:00Z", recent_reports: [], indicators: [
      { code: "ACTIVE_CRITICAL_POINTS", label: "Puntos críticos activos", value: 3, definition: "No incluye reportes pendientes." },
      { code: "PENDING_VERIFICATION", label: "Reportes pendientes de verificación", value: 5, definition: "No son puntos críticos." },
    ] } }),
  );
  await page.route("**/api/v1/admin/reports?**", (r) =>
    r.fulfill({ json: { next_cursor: null, items: [{ id: ID, public_code: "EV-7K3M9Q2A", category: DETAIL.category, status: detail.status,
      submitted_at: DETAIL.submitted_at, neighborhood: "Tejelo", photo_count: 1, special: true }] } }),
  );
  await page.route(`**/api/v1/admin/reports/${ID}`, (r) => r.fulfill({ json: detail }));
  await page.route(`**/api/v1/admin/reports/${ID}/decisions`, (r) => {
    const h = r.request().headers();
    decisions.push({ body: r.request().postDataJSON(), ifMatch: h["if-match"], csrf: h["x-csrf-token"] });
    detail = { ...detail, status: "REJECTED", version: 2 };
    return r.fulfill({ json: { status: "REJECTED", version: 2 } });
  });

  await page.goto("/admin/");
  await expect(page.getByRole("heading", { name: "Panel de EcoVision" })).toBeVisible();
  await expectAccessible(page);
  await page.getByLabel("Correo").fill("moderador@example.org");
  await page.getByLabel("Contraseña").fill("contraseña-de-prueba");
  await page.getByRole("button", { name: "Entrar" }).click();

  await expect(page.getByRole("heading", { name: "Resumen" })).toBeFocused();
  await expect(page.getByText("No incluye reportes pendientes.")).toBeVisible(); // definición visible
  await expectAccessible(page);

  await page.getByRole("navigation", { name: "Secciones" }).getByRole("link", { name: "Reportes" }).click();
  await expect(page.getByText("Alta: residuos especiales")).toBeVisible(); // RN-29
  await expectAccessible(page);
  await page.getByRole("link", { name: "EV-7K3M9Q2A" }).click();

  await expect(page.getByRole("heading", { name: /Reporte EV-7K3M9Q2A/ })).toBeFocused();
  await expectAccessible(page);
  await page.getByLabel("Motivo").selectOption("SPAM");
  await page.getByRole("button", { name: "Rechazar reporte" }).click();
  await expect(page.getByText("Reporte rechazado.")).toBeVisible();
  await expect(page.getByText(/Este reporte ya tiene una decisión: Rechazado/)).toBeVisible();
  expect(decisions).toEqual([{ body: { decision: "REJECT", reason: "SPAM" }, ifMatch: '"1"', csrf: "csrf-e2e" }]);
});
