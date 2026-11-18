import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Mismo origen que la API (cookie de sesión SameSite=Strict y CSRF): en local, el proxy de Vite.
const proxy = { "/api": "http://127.0.0.1:58000" };

export default defineConfig({
  // El proxy Caddy sirve el panel en /admin/ (la PWA ciudadana ocupa la raíz).
  base: "/admin/",
  plugins: [react(), tailwindcss()],
  server: { port: 5174, strictPort: true, proxy },
  preview: { port: 4174, strictPort: true, proxy },
  test: { environment: "jsdom", setupFiles: ["./src/test-setup.ts"], exclude: ["e2e/**", "node_modules/**"] },
});
