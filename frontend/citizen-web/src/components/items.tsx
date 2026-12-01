import { NO_STATUS_COLOR, STATUS_COLORS } from "../status";
import type { MapItem } from "../api";
import { StatusBadge } from "./community";
import { Link } from "./ui";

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
    <li className="place-card" style={{ borderLeftColor: STATUS_COLORS[item.status.color] ?? NO_STATUS_COLOR }}>
      <h3>{item.category?.name ?? "Residuos"}</h3>
      <p><StatusBadge status={item.status} /></p>
      <p className="note">
        {item.neighborhood}, actualizado el {DAY.format(new Date(item.updated_at))}
        {item.distance_m !== null && `, ${distance(item.distance_m)} de ti`}
      </p>
      {item.recurrence > 0 && <p className="font-semibold">El problema volvió a aparecer</p>}
      <Link
        to={to}
        // El nombre accesible empieza por el texto visible (WCAG 2.5.3) y dice de qué lugar se trata.
        aria-label={`${action}: ${item.category?.name ?? "residuos"} en ${item.neighborhood}`}
        className="text-link inline-flex min-h-12 items-center justify-self-start"
      >
        {action}
      </Link>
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
