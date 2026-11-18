import { useSyncExternalStore } from "react";

/** Navegación mínima con la History API bajo /admin (pocas pantallas, sin dependencias). */
export const BASE = "/admin";
const listeners = new Set<() => void>();
window.addEventListener("popstate", () => listeners.forEach((l) => l()));

export function navigate(path: string): void {
  const full = BASE + path;
  if (full !== location.pathname + location.search) history.pushState(null, "", full);
  listeners.forEach((l) => l());
  window.scrollTo(0, 0);
}

/** Ruta relativa al panel ("/", "/reportes", "/reportes/<id>"). */
export function usePath(): string {
  const path = useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => location.pathname,
  );
  return path.startsWith(BASE) ? path.slice(BASE.length) || "/" : path;
}
