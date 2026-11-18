import { defineConfig, devices } from "@playwright/test";

// E2E en un móvil emulado con el Edge del sistema (canal "msedge"): no hace falta descargar
// navegadores de Playwright. En CI se puede cambiar por el Chromium de Playwright.
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: {
    ...devices["Pixel 7"],
    channel: process.env.PW_CHANNEL ?? "msedge",
    baseURL: "http://127.0.0.1:5173",
    locale: "es-CO",
  },
  webServer: {
    command: "npm run dev -- --host 127.0.0.1",
    url: "http://127.0.0.1:5173",
    reuseExistingServer: true,
    timeout: 120_000,
  },
});
