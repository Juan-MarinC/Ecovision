import { useEffect, useState } from "react";
import { type ApiError, getQueue, type QueueItem, type ReportStatus } from "../api";
import { Alert, Button, DATE_TIME, Heading, Link, REPORT_STATUS } from "../ui";

const VIEWS: { label: string; statuses: ReportStatus[] }[] = [
  { label: "Por revisar", statuses: ["RECEIVED", "UNDER_REVIEW", "NEEDS_INFO"] },
  { label: "Aceptados", statuses: ["ACCEPTED"] },
  { label: "Rechazados y duplicados", statuses: ["REJECTED", "DUPLICATE"] },
];

/** Pantalla 2 del panel (UX §5): residuos especiales primero (RN-29), luego los más recientes. */
export function Reports() {
  const [view, setView] = useState(0);
  const [items, setItems] = useState<QueueItem[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItems(null);
    getQueue(VIEWS[view].statuses, null)
      .then((r) => {
        setItems(r.items);
        setCursor(r.next_cursor);
      })
      .catch((e: ApiError) => setError(e.message));
  }, [view]);

  const more = () =>
    getQueue(VIEWS[view].statuses, cursor).then((r) => {
      setItems((prev) => [...(prev ?? []), ...r.items]);
      setCursor(r.next_cursor);
    });

  return (
    <div className="space-y-4">
      <Heading>Reportes</Heading>
      <div role="group" aria-label="Qué reportes ver" className="flex flex-wrap gap-2">
        {VIEWS.map((v, i) => (
          <Button key={v.label} variant={i === view ? "primary" : "secondary"} aria-pressed={i === view} onClick={() => setView(i)}>
            {v.label}
          </Button>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      {items === null ? (
        <p role="status">Cargando reportes…</p>
      ) : items.length === 0 ? (
        <p>No hay reportes en esta vista.</p>
      ) : (
        <table className="w-full rounded-xl bg-white text-left shadow">
          <caption className="sr-only">Cola de moderación</caption>
          <thead>
            <tr className="border-b">
              <th scope="col" className="p-3">Código</th>
              <th scope="col" className="p-3">Recibido</th>
              <th scope="col" className="p-3">Barrio</th>
              <th scope="col" className="p-3">Categoría</th>
              <th scope="col" className="p-3">Estado</th>
              <th scope="col" className="p-3">Prioridad</th>
              <th scope="col" className="p-3">Fotos</th>
            </tr>
          </thead>
          <tbody>
            {items.map((r) => (
              <tr key={r.id} className="border-b last:border-0">
                <td className="p-3">
                  <Link to={`/reportes/${r.id}`} className="font-mono">
                    {r.public_code}
                  </Link>
                </td>
                <td className="p-3">{DATE_TIME.format(new Date(r.submitted_at))}</td>
                <td className="p-3">{r.neighborhood}</td>
                <td className="p-3">{r.category}</td>
                <td className="p-3">{REPORT_STATUS[r.status]}</td>
                <td className="p-3">{r.special ? <strong className="text-red-800">Alta: residuos especiales</strong> : "Normal"}</td>
                <td className="p-3">{r.photo_count}</td>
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
