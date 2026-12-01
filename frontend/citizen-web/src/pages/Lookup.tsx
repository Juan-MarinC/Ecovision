import { useEffect, useState } from "react";
import { ApiError, getReport, type PublicReport } from "../api";
import { CommunitySummary, StatusBadge, ValidationActions } from "../components/community";
import { Alert, Heading, LinkButton } from "../components/ui";
import { NO_STATUS_COLOR, STATUS_COLORS } from "../status";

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
        <Heading lead="Revisa que el código esté bien escrito, por ejemplo EV-7K3M9Q2A.">No encontramos ese reporte</Heading>
        <Alert>{error}</Alert>
        <LinkButton to="/consultar" variant="primary">Probar con otro código</LinkButton>
      </div>
    );
  if (!report) return <p role="status" className="text-lg">Buscando tu reporte…</p>;

  return (
    <div className="space-y-8">
      <Heading lead={`${report.category} en ${report.territory.neighborhood}, ${report.territory.commune}.`}>
        Reporte <span className="inline-block">{report.public_code}</span>
      </Heading>
      {/* El estado nunca depende solo del color (UX §2): siempre va con texto. */}
      <p className="status-banner" style={{ borderLeftColor: STATUS_COLORS[report.status.color] ?? NO_STATUS_COLOR }}>
        <span className="note">En qué va</span>
        <StatusBadge status={report.status} />
      </p>
      {report.photos.length > 0 && (
        <div className="grid grid-cols-2 gap-2">
          {report.photos.map((u, i) => (
            <img key={u} src={u} alt={`Foto del reporte (${i + 1} de ${report.photos.length})`} className="w-full rounded-xl" />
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
            <h2 id="confirmaciones" className="text-2xl">Lo que dicen los vecinos</h2>
            <CommunitySummary summary={report.validation_summary} />
          </section>
          <ValidationActions kind="report" code={report.public_code} />
        </>
      )}
      <section aria-labelledby="historial">
        <h2 id="historial" className="mb-3 text-2xl">Qué ha pasado</h2>
        <ol className="timeline">
          {report.history.map((h) => (
            <li key={h.at + h.label}>
              <span className="block font-semibold">{h.label}</span>
              <span className="block note">{DATE.format(new Date(h.at)).replace(/\s([ap])\.\s?m\./, " $1. m.") /* «10:00 p. m.» no se parte entre líneas */}</span>
            </li>
          ))}
        </ol>
      </section>
      <LinkButton to="/mapa">Ver el mapa del barrio</LinkButton>
    </div>
  );
}
