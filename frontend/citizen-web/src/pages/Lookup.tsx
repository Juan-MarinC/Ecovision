import { useEffect, useState } from "react";
import { ApiError, getReport, type PublicReport } from "../api";
import { CommunitySummary, StatusBadge, ValidationActions } from "../components/community";
import { Alert, Heading, LinkButton } from "../components/ui";

const DATE = new Intl.DateTimeFormat("es-CO", { dateStyle: "long", timeStyle: "short" });

/** Pantalla 6 (UX §4): estado e historial públicos, sin cuenta. */
export function Lookup({ code }: { code: string }) {
  const [report, setReport] = useState<PublicReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getReport(code)
      .then(setReport)
      .catch((e: ApiError) => setError(e.message));
  }, [code]);

  if (error)
    return (
      <div className="space-y-4">
        <Heading>No encontramos ese reporte</Heading>
        <Alert>{error}</Alert>
        <p className="text-lg">Revisa que el código esté bien escrito, por ejemplo EV-7K3M9Q2A.</p>
        <LinkButton to="/inicio">Volver al inicio</LinkButton>
      </div>
    );
  if (!report) return <p role="status" className="text-lg">Buscando tu reporte…</p>;

  return (
    <div className="space-y-5">
      <Heading>Reporte {report.public_code}</Heading>
      <dl className="space-y-3 rounded-xl bg-brand-50 p-4 text-lg">
        <div>
          <dt className="font-semibold">Estado</dt>
          {/* El estado nunca depende solo del color (UX §2): siempre va con texto. */}
          <dd>
            <StatusBadge status={report.status} />
          </dd>
        </div>
        <div>
          <dt className="font-semibold">Tipo de problema</dt>
          <dd>{report.category}</dd>
        </div>
        <div>
          <dt className="font-semibold">Lugar</dt>
          <dd>
            {report.territory.neighborhood}, {report.territory.commune}
          </dd>
        </div>
      </dl>
      {report.photos.length > 0 && (
        <div className="grid grid-cols-2 gap-2">
          {report.photos.map((u, i) => (
            <img key={u} src={u} alt={`Foto del reporte (${i + 1} de ${report.photos.length})`} className="w-full rounded-lg" />
          ))}
        </div>
      )}
      {report.info_request && <Alert kind="warning">{report.info_request}</Alert>}
      {report.critical_point_code && (
        <LinkButton to={`/lugar/${report.critical_point_code}`}>Ver cómo va el lugar</LinkButton>
      )}
      {report.merged_into && (
        <>
          <Alert kind="info">Otro vecino ya había reportado este mismo lugar: unimos los reportes para seguirlo juntos.</Alert>
          <LinkButton to={`/lugar/${report.merged_into}`}>Ver el lugar</LinkButton>
        </>
      )}
      {report.status.code === "PENDING_VERIFICATION" && (
        <>
          <section aria-labelledby="confirmaciones" className="space-y-2">
            <h2 id="confirmaciones" className="text-xl font-bold">Confirmaciones de vecinos</h2>
            <CommunitySummary summary={report.validation_summary} />
          </section>
          <ValidationActions kind="report" code={report.public_code} />
        </>
      )}
      <section aria-labelledby="historial">
        <h2 id="historial" className="mb-2 text-xl font-bold">Historial</h2>
        <ol className="space-y-2 text-lg">
          {report.history.map((h) => (
            <li key={h.at + h.label} className="border-l-4 border-brand-600 pl-3">
              <span className="font-semibold">{h.label}</span> — {DATE.format(new Date(h.at))}
            </li>
          ))}
        </ol>
      </section>
      <LinkButton to="/inicio">Volver al inicio</LinkButton>
    </div>
  );
}
