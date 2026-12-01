import { useEffect, useState } from "react";
import { type ApiError, getPlace, type PlaceDetail } from "../api";
import { BeforeAfter } from "../components/BeforeAfter";
import { CommunitySummary, StatusBadge, ValidationActions } from "../components/community";
import { PhotoViewer } from "../components/PhotoViewer";
import { Alert, Heading, LinkButton } from "../components/ui";
import { NO_STATUS_COLOR, STATUS_COLORS } from "../status";

const DATE = new Intl.DateTimeFormat("es-CO", { dateStyle: "long" });
const DATE_TIME = new Intl.DateTimeFormat("es-CO", { dateStyle: "long", timeStyle: "short" });

function Photos({ urls, alt }: { urls: string[]; alt: string }) {
  if (!urls.length) return null;
  return (
    <div className={`grid gap-4 ${urls.length > 1 ? "sm:grid-cols-2" : ""}`}>
      {urls.map((u, i) => (
        <PhotoViewer key={u} src={u} alt={`${alt} (${i + 1} de ${urls.length})`} />
      ))}
    </div>
  );
}

/** Ficha de un lugar (UX §4 Pantalla 4): un elemento con un estado; sin datos de personas. */
export function PlacePage({ code }: { code: string }) {
  const [place, setPlace] = useState<PlaceDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getPlace(code)
      .then(setPlace)
      .catch((e: ApiError) => setError(e.message));
  }, [code]);

  if (error)
    return (
      <div className="space-y-4">
        <Heading>No encontramos ese lugar</Heading>
        <Alert>{error}</Alert>
        <LinkButton to="/mapa">Volver al mapa</LinkButton>
      </div>
    );
  if (!place) return <p role="status" className="text-lg">Cargando el lugar…</p>;

  const resolved = place.status.code === "RESOLVED";
  return (
    <div className="space-y-8">
      <Heading lead={`${place.territory.neighborhood}, ${place.territory.commune}. Reportado por primera vez el ${DATE.format(new Date(place.first_reported_at))}.`}>
        {place.category?.name ?? "Lugar con residuos"}
      </Heading>
      <p className="status-banner" style={{ borderLeftColor: STATUS_COLORS[place.status.color] ?? NO_STATUS_COLOR }}>
        <span className="note">Cómo está ahora</span>
        <StatusBadge status={place.status} />
      </p>
      <Photos urls={place.photos} alt="Foto del lugar enviada por un vecino" />
      <dl className="facts">
        <div>
          <dt className="text-base font-semibold text-muted">Lugar aproximado</dt>
          <dd>
            {place.territory.neighborhood}, {place.territory.commune}
          </dd>
        </div>
        <div>
          <dt className="text-base font-semibold text-muted">Reportes de vecinos</dt>
          <dd>{place.reports_count === 1 ? "1 vecino reportó este lugar" : `${place.reports_count} vecinos reportaron este lugar`}</dd>
        </div>
        {place.recurrence_count > 0 && (
          <div>
            <dt className="text-base font-semibold text-muted">¿Volvió a aparecer?</dt>
            <dd>{place.recurrence_count === 1 ? "Sí, una vez después de limpiarse" : `Sí, ${place.recurrence_count} veces después de limpiarse`}</dd>
          </div>
        )}
      </dl>

      <section aria-labelledby="confirmaciones" className="space-y-2">
        <h2 id="confirmaciones" className="text-2xl">Lo que dicen los vecinos</h2>
        <CommunitySummary summary={place.validation_summary} />
      </section>

      {place.interventions.length > 0 && (
        <section aria-labelledby="limpiezas" className="space-y-3">
          <h2 id="limpiezas" className="text-2xl">Limpiezas</h2>
          <ul className="space-y-4">
            {place.interventions.map((iv, n) => (
              <li key={n} className="space-y-3">
                <p className="font-semibold">
                  {iv.status}
                  {iv.organization && `, a cargo de ${iv.organization}`}
                </p>
                {iv.started_at && <p>Empezó el {DATE.format(new Date(iv.started_at))}</p>}
                {iv.completed_at && <p>Terminó el {DATE.format(new Date(iv.completed_at))}</p>}
                {iv.photos_before.length > 0 && iv.photos_after.length > 0 ? (
                  <>
                    <BeforeAfter before={iv.photos_before[0]} after={iv.photos_after[0]} />
                    <Photos urls={iv.photos_before.slice(1)} alt="Antes de la limpieza" />
                    <Photos urls={iv.photos_after.slice(1)} alt="Después de la limpieza" />
                  </>
                ) : (
                  <>
                    <Photos urls={iv.photos_before} alt="Antes de la limpieza" />
                    <Photos urls={iv.photos_after} alt="Después de la limpieza" />
                  </>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="historial" className="space-y-2">
        <h2 id="historial" className="text-2xl">Qué ha pasado</h2>
        <ol className="timeline">
          {place.history.map((h) => (
            <li key={h.at + h.label}>
              <span className="block font-semibold">{h.label}</span>
              <span className="block note">{DATE_TIME.format(new Date(h.at)).replace(/\s([ap])\.\s?m\./, " $1. m.") /* «10:00 p. m.» no se parte entre líneas */}</span>
            </li>
          ))}
        </ol>
      </section>

      {/* "Sigue ahí" en un lugar limpio también ayuda: puede ser que el problema volvió. */}
      <ValidationActions kind="critical_point" code={place.code} />
      {resolved && <p className="note">Si el problema volvió, también puedes reportarlo de nuevo.</p>}
      <LinkButton to="/mapa">Volver al mapa del barrio</LinkButton>
    </div>
  );
}
