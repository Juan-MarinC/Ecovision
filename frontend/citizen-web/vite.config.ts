import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import { VitePWA } from "vite-plugin-pwa";

// En desarrollo la API y las teselas se sirven por el mismo origen (sin CORS), igual que hará
// el proxy en producción (ARCHITECTURE §1).
const proxy = {
  "/api": "http://127.0.0.1:58000",
  "/tiles": "http://127.0.0.1:8333",
  "/media-public": "http://127.0.0.1:8333",
};

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: "autoUpdate",
      manifest: {
        name: "EcoVision Medellín",
        short_name: "EcoVision",
        description: "Reporta basura en el espacio público y ayuda a recuperar tu barrio.",
        lang: "es-CO",
        start_url: "/inicio",
        display: "standalone",
        // Guayacán: arranque y barra del navegador oscuros, como el portal (sin destello blanco al abrir la app).
        background_color: "#13211d",
        theme_color: "#0b1512",
        icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        // Solo la "cáscara" de la app; la API y las teselas nunca se cachean aquí.
        // /admin es otra aplicación (el panel): el service worker ciudadano no debe servirla.
        navigateFallbackDenylist: [/^\/api\//, /^\/tiles\//, /^\/media-public\//, /^\/admin/],
        globPatterns: ["**/*.{js,css,html,svg}"],
        // El mapa (~1 MB) no se precachea: gastaría datos móviles de quien quizá nunca lo abra.
        globIgnores: ["**/LocationPicker-*", "**/PublicMap-*", "**/map-*"],
      },
    }),
  ],
  // MapLibre es grande pero va en un chunk aparte que solo se carga al abrir un mapa.
  build: { chunkSizeWarningLimit: 1200 },
  server: { port: 5173, strictPort: true, proxy },
  preview: { port: 4173, strictPort: true, proxy },
  test: { environment: "jsdom", setupFiles: ["./src/test-setup.ts"], exclude: ["e2e/**", "node_modules/**"] },
});
