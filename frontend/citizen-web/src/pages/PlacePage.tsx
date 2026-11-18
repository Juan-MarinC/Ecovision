import { useEffect, useState } from "react";
import { type ApiError, getPlace, type PlaceDetail } from "../api";
import { CommunitySummary, StatusBadge, ValidationActions } from "../components/community";
import { Alert, Heading, LinkButton } from "../components/ui";

const DATE = new Intl.DateTimeFormat("es-CO", { dateStyle: "long" });
const DATE_TIME = new Intl.DateTimeFormat("es-CO", { dateStyle: "long", timeStyle: "short" });

function Photos({ urls, alt }: { urls: string[]; alt: string }) {
  if (!urls.length) return null;
  return (
    <div className="grid grid-cols-2 gap-2">
      {urls.map((u, i) => (
        <img key={u} src={u} alt={`${alt} (${i + 1} de ${urls.length})`} loading="lazy" className="w-full rounded-lg" />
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
    <div className="space-y-6">
      <Heading>{place.category?.name ?? "Lugar con residuos"}</Heading>
      <Photos urls={place.photos} alt="Foto del lugar enviada por un vecino" />
      <dl className="space-y-3 rounded-xl bg-brand-50 p-4 text-lg">
        <div>
          <dt className="font-semibold">Estado</dt>
          <dd>
            <StatusBadge status={place.status} />
          </dd>
        </div>
        <div>
          <dt className="font-semibold">Lugar aproximado</dt>
          <dd>
            {place.territory.neighborhood}, {place.territory.commune}
          </dd>
        </div>
        <div>
          <dt className="font-semibold">Reportado por primera vez</dt>
          <dd>{DATE.format(new Date(place.first_reported_at))}</dd>
        </div>
        <div>
          <dt className="font-semibold">Reportes de vecinos</dt>
          <dd>{place.reports_count === 1 ? "1 vecino reportó este lugar" : `${place.reports_count} vecinos reportaron este lugar`}</dd>
        </div>
        {place.recurrence_count > 0 && (
          <div>
            <dt className="font-semibold">¿Volvió a aparecer?</dt>
            <dd>{place.recurrence_count === 1 ? "Sí, una vez después de limpiarse" : `Sí, ${place.recurrence_count} veces después de limpiarse`}</dd>
          </div>
        )}
      </dl>

      <section aria-labelledby="confirmaciones" className="space-y-2">
        <h2 id="confirmaciones" className="text-xl font-bold">Confirmaciones de vecinos</h2>
        <CommunitySummary summary={place.validation_summary} />
      </section>

      {place.interventions.length > 0 && (
        <section aria-labelledby="limpiezas" className="space-y-3">
          <h2 id="limpiezas" className="text-xl font-bold">Limpiezas</h2>
          <ul className="space-y-4">
            {place.interventions.map((iv, n) => (
              <li key={n} className="space-y-2 border-l-4 border-blue-700 pl-3 text-lg">
                <p className="font-semibold">
                  {iv.status}
                  {iv.organization && ` · ${iv.organization}`}
                </p>
                {iv.started_at && <p>Empezó el {DATE.format(new Date(iv.started_at))}</p>}
                {iv.completed_at && <p>Terminó el {DATE.format(new Date(iv.completed_at))}</p>}
                <Photos urls={iv.photos_before} alt="Antes de la limpieza" />
                <Photos urls={iv.photos_after} alt="Después de la limpieza" />
              </li>
            ))}
          </ul>
        </section>
      )}

      <section aria-labelledby="historial" className="space-y-2">
        <h2 id="historial" className="text-xl font-bold">Historial</h2>
        <ol className="space-y-2 text-lg">
          {place.history.map((h) => (
            <li key={h.at + h.label} className="border-l-4 border-brand-600 pl-3">
              <span className="font-semibold">{h.label}</span> — {DATE_TIME.format(new Date(h.at))}
            </li>
          ))}
        </ol>
      </section>

      {/* "Sigue ahí" en un lugar limpio también ayuda: puede ser que el problema volvió. */}
      <ValidationActions kind="critical_point" code={place.code} />
      {resolved && <p className="text-base text-muted">Si el problema volvió, también puedes reportarlo de nuevo.</p>}
      <LinkButton to="/mapa">Volver al mapa</LinkButton>
    </div>
  );
}
