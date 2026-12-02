import AxeBuilder from "@axe-core/playwright";
import { type Browser, expect, type Page, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

/** T-4.9 — Ciclo de vida completo con las DOS interfaces reales, contra el stack completo tras el
 * proxy (sin simular la API): reporte ciudadano → aceptación → punto rojo → limpieza → limpieza por
 * verificar → verificación → verde → nuevo reporte → reapertura con reincidencia 1.
 * Los datos son sintéticos (e2e/seed.py, territorio en el Atlántico sur) y se borran al terminar. */

const BASE = process.env.E2E_BASE_URL;
const ROOT = resolve(import.meta.dirname, "../../..");
type Seed = { source: string; email: string; password: string; lat: number; lon: number };

function compose(...args: string[]): string {
  return execFileSync("docker", ["compose", "-f", resolve(ROOT, "compose.yaml"), "exec", "-T", "api", "python", "-", ...args], {
    input: readFileSync(resolve(ROOT, "e2e/seed.py")),
    encoding: "utf-8",
  });
}

test.describe("ciclo de vida completo", () => {
  test.skip(!BASE, "Necesita el stack completo tras el proxy (E2E_BASE_URL)");
  test.setTimeout(180_000);
  let seed: Seed;

  test.beforeAll(() => {
    seed = JSON.parse(compose("seed").trim().split("\n").at(-1) as string);
  });
  test.afterAll(() => {
    if (seed) compose("cleanup", seed.source, seed.email);
  });

  async function jpeg(page: Page): Promise<Buffer> {
    // Foto sintética real (la API la decodifica y la vuelve a codificar).
    const dataUrl = await page.evaluate(() => {
      const c = document.createElement("canvas");
      c.width = 640;
      c.height = 480;
      const g = c.getContext("2d") as CanvasRenderingContext2D;
      g.fillStyle = "#4b7f52";
      g.fillRect(0, 0, 640, 480);
      g.fillStyle = "#8b5a2b";
      g.fillRect(200, 220, 240, 160);
      return c.toDataURL("image/jpeg", 0.85);
    });
    return Buffer.from(dataUrl.split(",")[1], "base64");
  }

  async function citizenReports(browser: Browser): Promise<string> {
    const ctx = await browser.newContext({
      viewport: { width: 412, height: 915 },
      isMobile: true,
      hasTouch: true,
      locale: "es-CO",
      geolocation: { latitude: seed.lat, longitude: seed.lon, accuracy: 8 },
      permissions: ["geolocation"],
    });
    const page = await ctx.newPage();
    await page.goto(`${BASE}/reportar`);
    await page.getByRole("button", { name: /Basura acumulada/ }).click();
    await page.locator('input[accept^="image/jpeg"]').setInputFiles({ name: "foto.jpg", mimeType: "image/jpeg", buffer: await jpeg(page) });
    await page.getByRole("button", { name: "Continuar" }).click();
    await page.getByRole("button", { name: "Usar mi ubicación" }).click();
    await expect(page.getByText("Estás en Barrio E2E, Comuna E2E.")).toBeVisible();
    await page.getByRole("button", { name: "Continuar" }).click();
    await page.getByRole("button", { name: "Enviar reporte" }).click();
    await expect(page.getByRole("heading", { name: "¡Gracias! Recibimos tu reporte" })).toBeVisible();
    const code = (await page.getByText(/^EV-[0-9A-Z]{8}$/).innerText()).trim();
    await ctx.close();
    return code;
  }

  test("del reporte ciudadano a la limpieza verificada y la reapertura", async ({ browser }) => {
    const first = await citizenReports(browser);

    // --- Moderador: acepta, limpia y verifica desde el panel -------------------------------------
    const staff = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: "es-CO" });
    const admin = await staff.newPage();
    await admin.goto(`${BASE}/admin/reportes`);
    await admin.getByLabel("Correo").fill(seed.email);
    await admin.getByLabel("Contraseña").fill(seed.password);
    await admin.getByRole("button", { name: "Entrar" }).click();
    await admin.getByRole("link", { name: first }).click();
    // Modo sombra (F5a): el worker pasa la foto al ai-engine y la sugerencia aparece en segundos.
    await expect(async () => {
      await admin.reload();
      await expect(admin.getByText(/Sugerencia automática:/)).toBeVisible({ timeout: 1000 });
    }).toPass({ timeout: 30_000 });
    await admin.getByRole("button", { name: "Aprobar y publicar" }).click();
    await expect(admin.getByText("Foto aprobada: ya es pública.")).toBeVisible();
    await admin.getByRole("button", { name: "Empezar revisión" }).click();
    await expect(admin.getByText("Reporte en revisión.")).toBeVisible();
    await admin.getByRole("button", { name: "Aceptar reporte" }).click();
    await expect(admin.getByText("Reporte aceptado.")).toBeVisible();

    await admin.getByRole("navigation", { name: "Secciones" }).getByRole("link", { name: "Puntos críticos" }).click();
    await admin.locator("tbody a").first().click(); // el moderador solo ve su territorio sintético
    const pointCode = (await admin.getByRole("heading", { name: /Punto crítico/ }).innerText()).match(/PC-[0-9A-Z]{8}/)?.[0];
    expect(pointCode).toBeTruthy();
    await admin.getByLabel(/Responsable/).fill("Grupo de prueba E2E");
    await admin.getByRole("button", { name: "Registrar limpieza" }).click();
    await admin.getByRole("button", { name: "Iniciar limpieza" }).click();
    await expect(admin.getByText(/Limpieza iniciada/)).toBeVisible();
    await admin.locator('input[name="photo"]').setInputFiles({ name: "despues.jpg", mimeType: "image/jpeg", buffer: await jpeg(admin) });
    await admin.getByLabel("Momento").selectOption("AFTER");
    await admin.getByRole("button", { name: "Agregar foto" }).click();
    await expect(admin.getByText("Foto agregada.")).toBeVisible();
    await admin.getByRole("button", { name: "Terminar limpieza" }).click();
    await expect(admin.getByText(/Limpieza terminada/)).toBeVisible();
    await admin.getByRole("button", { name: "Publicar" }).click();
    await expect(admin.getByText("Foto aprobada: ya es pública.")).toBeVisible();
    await admin.getByRole("button", { name: "Aprobar limpieza" }).click();
    await expect(admin.getByText("Limpieza verificada: el lugar queda en verde.")).toBeVisible();

    // --- Ciudadano: lo ve en verde, con la foto de después y sin datos de personas ----------------
    const pub = await (await browser.newContext({ locale: "es-CO" })).newPage();
    await pub.goto(`${BASE}/r/${first}`);
    await expect(pub.getByText("Limpieza verificada").first()).toBeVisible();
    await expect(pub.getByAltText(/Foto del reporte/)).toBeVisible();
    await pub.getByRole("link", { name: "Ver cómo va el lugar" }).click();
    await expect(pub.getByAltText(/Después de la limpieza/)).toBeVisible();
    await expect(pub.getByText("Grupo de prueba E2E")).toHaveCount(0); // el responsable no se publica
    const axe = await new AxeBuilder({ page: pub }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations.map((v) => v.id)).toEqual([]);

    // --- El problema vuelve: nuevo reporte y reapertura con reincidencia 1 ------------------------
    const second = await citizenReports(browser);
    await admin.goto(`${BASE}/admin/reportes`);
    await admin.getByRole("link", { name: second }).click();
    await admin.getByRole("radio", { name: new RegExp(`Reabrir ${pointCode}`) }).check();
    await admin.getByRole("button", { name: "Aceptar reporte" }).click();
    await expect(admin.getByText("Reporte aceptado.")).toBeVisible();

    // Otro vecino (navegador nuevo): las fichas públicas se cachean 30 s (API_DESIGN §2.3).
    const neighbour = await (await browser.newContext({ locale: "es-CO" })).newPage();
    await neighbour.goto(`${BASE}/lugar/${pointCode}`);
    await expect(neighbour.getByText("Problema confirmado").first()).toBeVisible();
    await expect(neighbour.getByText("Sí, una vez después de limpiarse")).toBeVisible();
    await expect(neighbour.getByText("El problema volvió a aparecer")).toBeVisible();
    await expect(neighbour.getByText("2 vecinos reportaron este lugar")).toBeVisible();
  });
});
