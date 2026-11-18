import { defineConfig, devices } from "@playwright/test";

// E2E en un móvil emulado con el Edge del sistema (canal "msedge"): no hace falta descargar
// navegadores de Playwright. En CI se puede cambiar por el Chromium de Playwright.
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: {
    ...devices["Pixel 7"],
    // Local: el Edge del sistema. En CI (CI=true): el Chromium de Playwright.
    channel: process.env.PW_CHANNEL ?? (process.env.CI ? undefined : "msedge"),
    // E2E_BASE_URL=http://127.0.0.1:58080 prueba la build de producción tras el proxy (CSP real).
    baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:5173",
    locale: "es-CO",
  },
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1",
        url: "http://127.0.0.1:5173",
        reuseExistingServer: true,
        timeout: 120_000,
      },
});
