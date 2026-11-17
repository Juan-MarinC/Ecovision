# ADR-0009 — Dos aplicaciones frontend: portal ciudadano (PWA) y panel administrativo

**Estado:** Aceptado · **Fecha:** 2026-11-17

## Contexto
El documento de UX exige dos experiencias claramente diferenciadas. El portal ciudadano debe funcionar bien en móviles de gama baja y con mala conexión. El panel tiene tablas, filtros y analítica.

## Decisión
Monorepo frontend con `citizen-web` (PWA), `admin-web` (SPA de escritorio) y paquetes compartidos `packages/ui` (componentes accesibles y tokens de diseño) y `packages/api-client` (generado desde el OpenAPI). Ambas con React + TypeScript + Vite + Tailwind.

## Alternativas consideradas
- **Una sola SPA con rutas `/admin` cargadas de forma diferida:** menos configuración, pero mezcla el alcance de la PWA y la CSP, y facilita que se cuelen dependencias pesadas en el bundle ciudadano. Rechazada.
- **SSR (p. ej., framework con renderizado en servidor):** mejora la primera carga, pero añade un runtime Node en producción. No es necesario para una PWA con un shell pequeño. Rechazada por ahora.

## Consecuencias
+ Bundle ciudadano mínimo, PWA y CSP independientes, despliegue de estáticos.
+ Componentes accesibles compartidos y coherentes.
− Dos configuraciones de build (mitigado por el monorepo).

## Historial
| Fecha | Estado | Nota |
|---|---|---|
| 2026-11-17 | Propuesto | Versión inicial |
| 2026-11-17 | **Aceptado** | Aceptación formal por el responsable del proyecto (puerta G1), sin objeciones. |
