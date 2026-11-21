import { useEffect, useState } from "react";
import { type ApiError, type Dashboard as Data, getDashboard } from "../api";
import { Alert, DATE_TIME, Heading, REPORT_STATUS } from "../ui";

/** Pantalla 1 del panel (UX §5): indicadores con su definición y reportes recientes. */
export function Dashboard() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getDashboard()
      .then(setData)
      .catch((e: ApiError) => setError(e.message));
  }, []);

  if (error) return <Alert>{error}</Alert>;
  if (!data) return <p role="status">Cargando indicadores…</p>;
  return (
    <div className="space-y-6">
      <Heading>Resumen</Heading>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {data.indicators.map((i) => (
          <li key={i.code} className="border-t-2 border-brand-600 bg-white p-4">
            <p className="text-sm font-semibold text-muted">{i.label}</p>
            <p className="text-3xl font-bold text-brand-800">{i.value}</p>
            {/* Definición siempre visible para evitar lecturas equivocadas (UX §5). */}
            <p className="mt-2 text-sm text-muted">{i.definition}</p>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted">Datos al {DATE_TIME.format(new Date(data.as_of))}.</p>
      <section aria-labelledby="recientes">
        <h2 id="recientes" className="mb-2 text-xl font-bold">Reportes recientes</h2>
        <div className="overflow-x-auto"><table className="w-full bg-white text-left">
          <thead>
            <tr className="border-b">
              <th scope="col" className="p-3">Código</th>
              <th scope="col" className="p-3">Categoría</th>
              <th scope="col" className="p-3">Estado</th>
              <th scope="col" className="p-3">Recibido</th>
            </tr>
          </thead>
          <tbody>
            {data.recent_reports.map((r) => (
              <tr key={r.public_code} className="border-b last:border-0">
                <td className="p-3 font-mono">{r.public_code}</td>
                <td className="p-3">{r.category_code}</td>
                <td className="p-3">{REPORT_STATUS[r.status] ?? r.status}</td>
                <td className="p-3">{DATE_TIME.format(new Date(r.submitted_at))}</td>
              </tr>
            ))}
          </tbody>
        </table></div>
      </section>
    </div>
  );
}
