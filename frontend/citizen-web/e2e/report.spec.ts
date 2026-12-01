import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Recorrido prioritario (UX §11) en un móvil emulado. La API se simula para que la prueba sea
 * determinista y no escriba datos; el mapa base sí se sirve de verdad si el entorno local corre. */

// Foto sintética mínima que el navegador sí decodifica (PNG 2x2): el paso de foto rechaza lo que no puede abrir.
const PHOTO = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEklEQVR4nGOMqghgYGBgYgADAA3MASa2HI+SAAAAAElFTkSuQmCC", "base64");

const CATEGORIES = [
  { code: "ACCUMULATED_WASTE", name: "Basura acumulada", help: "Bolsas o basura de la casa amontonada o regada", icon: "trash-bag",
    handling: "STANDARD", safety_warning: null, emergency_notice: null, subtypes: null },
  { code: "SPECIAL_HAZARDOUS", name: "Residuos peligrosos o especiales", help: "Electrónicos, pilas, llantas", icon: "hazard",
    handling: "SPECIAL", safety_warning: "No toques ni muevas estos residuos. Toma la foto desde una distancia segura.",
    emergency_notice: "Si hay peligro inmediato, llama a la línea de emergencias 123.", subtypes: ["UNKNOWN", "TIRES"] },
];

async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
}

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/categories", (r) => r.fulfill({ json: CATEGORIES }));
  await page.route("**/api/v1/territories/locate**", (r) =>
    r.fulfill({ json: { neighborhood: { name: "Tejelo" }, commune: { name: "Castilla" }, municipality: { name: "Medellín" }, reporting_enabled: true } }),
  );
});

test("reportar basura de punta a punta, accesible y resistente a cortes de red", async ({ page }) => {
  const keys: string[] = [];
  let attempts = 0;
  await page.route("**/api/v1/reports", async (route) => {
    keys.push(route.request().headers()["idempotency-key"]);
    if (++attempts === 1) return route.abort("internetdisconnected"); // se cae la red al enviar
    expect(route.request().postData()).toContain('name="category_code"');
    await route.fulfill({
      status: 201,
      json: { public_code: "EV-7K3M9Q2A", reporter_token: "t", status: { code: "PENDING_VERIFICATION", label: "Pendiente de verificación", color: "yellow" },
        submitted_at: "2026-11-17T12:00:00Z", territory: { neighborhood: "Tejelo", commune: "Castilla" }, lookup_url: "/r/EV-7K3M9Q2A" },
    });
  });

  await page.goto("/inicio");
  await expectAccessible(page);
  await page.getByRole("navigation", { name: "Acciones principales" }).getByRole("link", { name: /Reportar basura/ }).click();

  await expect(page.getByRole("heading", { name: "¿Qué encontraste?" })).toBeFocused();
  await expectAccessible(page);
  await page.getByRole("button", { name: /Basura acumulada/ }).click();

  await expect(page.getByRole("heading", { name: "¿Tienes una foto?" })).toBeVisible();
  await page.locator('input[accept^="image/jpeg"]').setInputFiles({ name: "foto.png", mimeType: "image/png", buffer: PHOTO });
  await expect(page.getByAltText("Vista previa de la foto que vas a enviar")).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Continuar" }).click();

  await expect(page.getByRole("heading", { name: "¿Dónde está?" })).toBeVisible();
  await page.getByText("¿Te cuesta arrastrar?").click();
  await page.getByRole("button", { name: "Norte ↑" }).click(); // alternativa sin arrastrar el mapa
  await expect(page.getByText("Estás en Tejelo, Castilla.")).toBeVisible();
  await page.getByRole("button", { name: "Continuar" }).click();

  await expect(page.getByRole("heading", { name: "¿Lo enviamos?" })).toBeVisible();
  await expect(page.getByRole("checkbox")).not.toBeChecked(); // consentimiento IA no premarcado (DP-7)
  await expectAccessible(page);
  await page.getByRole("button", { name: "Enviar reporte" }).click();
  await expect(page.getByRole("alert")).toContainText("Tu reporte sigue guardado en este teléfono");

  await page.getByRole("button", { name: "Enviar reporte" }).click(); // reintento
  await expect(page.getByRole("heading", { name: "¡Gracias! Recibimos tu reporte" })).toBeVisible();
  await expect(page.getByText("EV-7K3M9Q2A")).toBeVisible();
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBe(keys[1]); // misma clave: el servidor no duplica el reporte
  await expectAccessible(page);
});

test("el borrador sobrevive a cerrar la app", async ({ page }) => {
  await page.goto("/reportar");
  await page.getByRole("button", { name: /Basura acumulada/ }).click();
  await page.locator('input[accept^="image/jpeg"]').setInputFiles({ name: "foto.png", mimeType: "image/png", buffer: PHOTO });
  await expect(page.getByAltText("Vista previa de la foto que vas a enviar")).toBeVisible();

  await page.reload();
  await expect(page.getByRole("heading", { name: "Tienes un reporte sin terminar" })).toBeVisible();
  await page.getByRole("button", { name: "Continuar mi reporte" }).click();
  await expect(page.getByAltText("Vista previa de la foto que vas a enviar")).toBeVisible(); // la foto sigue ahí
});

test("residuos peligrosos muestran la advertencia antes de la foto", async ({ page }) => {
  await page.goto("/reportar");
  await page.getByRole("button", { name: /Residuos peligrosos/ }).click();
  await expect(page.getByText(/No toques ni muevas estos residuos/)).toBeVisible();
  await expect(page.getByText(/línea de emergencias 123/)).toBeVisible();
  await expectAccessible(page);
});

test("el mapa del paso 3 carga sin errores y pide teselas del mapa base propio", async ({ page }) => {
  const head = await page.request.head("/tiles/basemap/basemap.pmtiles");
  test.skip(!head.ok(), "Mapa base no subido (upload-basemap); p. ej., en CI");
  const errors: string[] = [];
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", (e) => errors.push(e.message));
  const tiles = page.waitForResponse((r) => r.url().includes("/tiles/basemap/basemap.pmtiles") && r.status() === 206);

  await page.goto("/reportar");
  await page.getByRole("button", { name: /Basura acumulada/ }).click();
  await page.locator('input[accept^="image/jpeg"]').setInputFiles({ name: "foto.png", mimeType: "image/png", buffer: PHOTO });
  await page.getByRole("button", { name: "Continuar" }).click();
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  await tiles; // lectura parcial (range) del PMTiles servido por SeaweedFS
  await page.waitForTimeout(1500); // margen para que el worker procese y pinte
  // Medido en Edge a 412 px: mapa sin teselas ≈ 18 KB; Tejelo con calles y edificios ≈ 128 KB.
  // Detecta que el mapa salga en blanco (worker, teselas o estilo rotos).
  const shot = await page.locator(".maplibregl-canvas").screenshot();
  expect(shot.length).toBeGreaterThan(50_000);
  expect(errors).toEqual([]);
  await expect(page.getByRole("application").getByText("OpenStreetMap")).toBeVisible(); // atribución ODbL visible en el mapa
});

test("el texto se puede agrandar y se recuerda", async ({ page }) => {
  await page.goto("/inicio");
  await page.getByRole("button", { name: /texto muy grande/ }).click();
  await expect(page.locator("html")).toHaveAttribute("data-text", "xl");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-text", "xl");
});
