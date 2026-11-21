import { STATUS_COLORS } from "../status";
import type { MapItem } from "../api";
import { StatusBadge } from "./community";
import { navigate } from "../router";

const DAY = new Intl.DateTimeFormat("es-CO", { dateStyle: "medium" });

export function detailPath(item: Pick<MapItem, "kind" | "code">): string {
  return item.kind === "report" ? `/r/${item.code}` : `/lugar/${item.code}`;
}

function distance(m: number): string {
  return m < 1000 ? `a ${Math.round(m)} m` : `a ${(m / 1000).toFixed(1)} km`;
}

/** Tarjeta de la lista: la misma información esencial que el marcador del mapa (UX §4). */
export function ItemCard({ item, action = "Ver detalle" }: { item: MapItem; action?: string }) {
  const to = detailPath(item);
  return (
    // Franja izquierda con el color del estado; el estado también va escrito (WCAG 1.4.1).
    <li
      className="rounded-md border border-l-4 border-brand-200 bg-white p-4"
      style={{ borderLeftColor: STATUS_COLORS[item.status.color] ?? "#4b5563" }}
    >
      <p className="font-display text-xl text-brand-800">{item.category?.name ?? "Residuos"}</p>
      <p className="mt-1">
        <StatusBadge status={item.status} />
      </p>
      <p className="text-base text-muted">
        {item.neighborhood}, actualizado el {DAY.format(new Date(item.updated_at))}
        {item.distance_m !== null && `, ${distance(item.distance_m)} de ti`}
      </p>
      {item.recurrence > 0 && <p className="text-base font-semibold">El problema volvió a aparecer</p>}
      <a
        href={to}
        onClick={(e) => {
          e.preventDefault();
          navigate(to);
        }}
        // El nombre accesible empieza por el texto visible (WCAG 2.5.3) y dice de qué lugar se trata.
        aria-label={`${action}: ${item.category?.name ?? "residuos"} en ${item.neighborhood}`}
        className="mt-3 inline-flex min-h-12 items-center rounded-xl border-2 border-brand-700 px-5 font-semibold text-brand-800 hover:bg-brand-50"
      >
        {action}
      </a>
    </li>
  );
}

/** Pide la ubicación solo cuando la persona pulsa el botón (UX §9). */
export function askPosition(): Promise<[number, number] | null> {
  return new Promise((resolve) => {
    if (!("geolocation" in navigator)) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      (p) => resolve([p.coords.latitude, p.coords.longitude]),
      () => resolve(null),
      { timeout: 15_000, maximumAge: 60_000 },
    );
  });
}
