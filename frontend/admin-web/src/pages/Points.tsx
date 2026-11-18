import { useEffect, useState } from "react";
import { type ApiError, getPoints, type PointStatus, type PointSummary } from "../api";
import { Alert, Button, DATE_TIME, Heading, Link, POINT_STATUS } from "../ui";

const VIEWS: { label: string; statuses: PointStatus[] }[] = [
  { label: "Activos", statuses: ["CONFIRMED", "IN_INTERVENTION", "CLEANUP_PENDING_VERIFICATION"] },
  { label: "Limpieza por verificar", statuses: ["CLEANUP_PENDING_VERIFICATION"] },
  { label: "Solucionados", statuses: ["RESOLVED"] },
];

/** Puntos críticos del territorio (API_DESIGN §3.4), con señales de limpieza (RN-13). */
export function Points() {
  const [view, setView] = useState(0);
  const [items, setItems] = useState<PointSummary[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItems(null);
    getPoints(VIEWS[view].statuses, null)
      .then((r) => {
        setItems(r.items);
        setCursor(r.next_cursor);
      })
      .catch((e: ApiError) => setError(e.message));
  }, [view]);

  const more = () =>
    getPoints(VIEWS[view].statuses, cursor).then((r) => {
      setItems((prev) => [...(prev ?? []), ...r.items]);
      setCursor(r.next_cursor);
    });

  return (
    <div className="space-y-4">
      <Heading>Puntos críticos</Heading>
      <div role="group" aria-label="Qué puntos ver" className="flex flex-wrap gap-2">
        {VIEWS.map((v, i) => (
          <Button key={v.label} variant={i === view ? "primary" : "secondary"} aria-pressed={i === view} onClick={() => setView(i)}>
            {v.label}
          </Button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {items === null ? (
        <p role="status">Cargando puntos…</p>
      ) : items.length === 0 ? (
        <p>No hay puntos en esta vista.</p>
      ) : (
        <table className="w-full rounded-xl bg-white text-left shadow">
          <caption className="sr-only">Puntos críticos</caption>
          <thead>
            <tr className="border-b">
              <th scope="col" className="p-3">Código</th>
              <th scope="col" className="p-3">Estado</th>
              <th scope="col" className="p-3">Barrio</th>
              <th scope="col" className="p-3">Abierto</th>
              <th scope="col" className="p-3">Reincidencia</th>
              <th scope="col" className="p-3">Señales de limpieza</th>
            </tr>
          </thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id} className="border-b last:border-0">
                <td className="p-3">
                  <Link to={`/puntos/${p.id}`} className="font-mono">
                    {p.public_code}
                  </Link>
                </td>
                <td className="p-3">{POINT_STATUS[p.status]}</td>
                <td className="p-3">{p.neighborhood}</td>
                <td className="p-3">{DATE_TIME.format(new Date(p.opened_at))}</td>
                <td className="p-3">{p.recurrence_count === 0 ? "No" : `${p.recurrence_count} ${p.recurrence_count === 1 ? "vez" : "veces"}`}</td>
                <td className="p-3">
                  {p.cleanup_signals > 0 ? (
                    <strong>{p.cleanup_signals === 1 ? "1 vecino dice que parece limpio" : `${p.cleanup_signals} vecinos dicen que parece limpio`}</strong>
                  ) : (
                    "Ninguna"
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {cursor && (
        <Button variant="secondary" onClick={more}>
          Ver más
        </Button>
      )}
    </div>
  );
}
