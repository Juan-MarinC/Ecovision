import { defineConfig, devices } from "@playwright/test";

// El panel se usa en computador: escritorio con el Edge del sistema en local y Chromium en CI.
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  use: {
    ...devices["Desktop Chrome"],
    channel: process.env.PW_CHANNEL ?? (process.env.CI ? undefined : "msedge"),
    // E2E_BASE_URL=http://127.0.0.1:58080 prueba la build de producción tras el proxy (CSP real).
    baseURL: process.env.E2E_BASE_URL ?? "http://127.0.0.1:5174",
    locale: "es-CO",
  },
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1",
        url: "http://127.0.0.1:5174/admin/",
        reuseExistingServer: true,
        timeout: 120_000,
      },
});
