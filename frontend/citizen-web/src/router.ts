import { useSyncExternalStore } from "react";
import { flushSync } from "react-dom";

/** Navegación mínima con la History API: la app tiene pocas pantallas y no necesita más. */
const listeners = new Set<() => void>();
window.addEventListener("popstate", () => listeners.forEach((l) => l()));

export function navigate(path: string): void {
  const go = () => {
    if (path !== location.pathname) history.pushState(null, "", path);
    // flushSync: la vista nueva debe estar en el DOM cuando el navegador toma la segunda captura.
    flushSync(() => listeners.forEach((l) => l()));
    window.scrollTo(0, 0);
  };
  // Transición nativa entre pantallas (View Transitions API); sin soporte o con movimiento reducido, cambio directo.
  if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) document.startViewTransition(go);
  else go();
}

export function usePath(): string {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => location.pathname,
  );
}
