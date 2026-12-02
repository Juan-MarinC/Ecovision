import { type FormEvent, useCallback, useEffect, useState } from "react";
import {
  type ApiError,
  decide,
  type Decision,
  getReport,
  moderatePhoto,
  type PhotoAnalysis,
  type ReportDetail as Detail,
  startReview,
} from "../api";
import { useActions } from "../actions";
import { ModeratedPhoto } from "../BlurEditor";
import { Alert, Button, DATE_TIME, FIELD, Heading, Link, Panel, POINT_STATUS, REPORT_STATUS } from "../ui";

const REJECT_REASONS: [string, string][] = [
  ["NOT_WASTE", "No es basura en el espacio público"],
  ["OUT_OF_SCOPE", "Fuera de la zona o del alcance"],
  ["INSUFFICIENT_EVIDENCE", "La foto no muestra el problema"],
  ["INAPPROPRIATE", "Contenido inapropiado"],
  ["SPAM", "Spam o abuso"],
];
const REASON_LABEL = new Map<string, string>(REJECT_REASONS); // el historial muestra el motivo, no su código
const PHOTO_STATUS = { PENDING: "Sin moderar (privada)", APPROVED: "Aprobada (pública)", REJECTED: "Rechazada" };
const QUALITY_ISSUES: Record<string, string> = {
  BLURRY: "se ve borrosa",
  DARK: "está oscura",
  OVEREXPOSED: "tiene demasiada luz",
  SMALL: "es muy pequeña",
};
const AND = new Intl.ListFormat("es", { type: "conjunction" });

/** Modo sombra (ADR-0003): orienta al moderador, nunca decide ni se muestra al ciudadano. */
function AutomaticHint({ analysis }: { analysis?: PhotoAnalysis | null }) {
  if (!analysis) return null;
  const issues = analysis.quality?.issues ?? [];
  const text =
    analysis.status === "FAILED"
      ? "no se pudo analizar esta foto."
      : issues.length
        ? `la foto ${AND.format(issues.map((i) => QUALITY_ISSUES[i] ?? i))}.`
        : "foto nítida y con buena luz.";
  return (
    <span className="mt-1 block text-sm text-muted">
      <span className="font-semibold">Sugerencia automática:</span> {text}
    </span>
  );
}

/** Pantalla 3 del panel (UX §5): verificar y decidir. Cada decisión lleva la versión vista
 * (If-Match) y queda en el historial y la auditoría. */
export function ReportDetail({ id }: { id: string }) {
  const [r, setR] = useState<Detail | null>(null);
  const load = useCallback(() => getReport(id).then(setR).catch((e: ApiError) => setNotice({ kind: "error", text: e.message })), [id]);
  const { busy, notice, setNotice, act } = useActions(load, "Otra persona cambió este reporte. Te mostramos la versión actual.");
  useEffect(() => {
    load();
  }, [load]);

  if (!r) return notice ? <Alert>{notice.text}</Alert> : <p role="status">Cargando reporte…</p>;

  const send = (d: Decision, done: string) => act(() => decide(r.id, r.version, d), done);
  const open = r.status === "RECEIVED" || r.status === "UNDER_REVIEW";
  const onForm = (handler: (form: FormData) => void) => (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    handler(new FormData(e.currentTarget));
  };

  return (
    <div className="space-y-4">
      <Link to="/reportes">← Volver a la cola</Link>
      <Heading>
        Reporte <span className="font-mono">{r.public_code}</span>
      </Heading>
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <div className="space-y-4">
          <Panel title="Fotos">
            <ul className="grid gap-3 sm:grid-cols-2">
              {r.photos.map((p, i) => (
                <ModeratedPhoto
                  key={p.id}
                  photo={p}
                  alt={`Foto ${i + 1} del reporte ${r.public_code}`}
                  caption={
                    <>
                      <span className="text-sm">{PHOTO_STATUS[p.moderation_status]}</span>
                      <AutomaticHint analysis={p.analysis} />
                    </>
                  }
                  busy={busy}
                  act={act}
                  approveLabel="Aprobar y publicar"
                >
                  {p.moderation_status !== "REJECTED" && (
                    <Button variant="danger" disabled={busy} onClick={() => act(() => moderatePhoto(p.id, "REJECT"), "Foto rechazada.")}>
                      {p.moderation_status === "APPROVED" ? "Retirar publicación" : "Rechazar"}
                    </Button>
                  )}
                </ModeratedPhoto>
              ))}
            </ul>
            <p className="text-sm text-muted">Antes de aprobar, revisa que no se vean rostros, placas ni interiores de viviendas. Si se ven, usa «Desenfocar zonas».</p>
          </Panel>
          <Panel title="Datos">
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
              <dt className="font-semibold">Estado</dt>
              <dd>{REPORT_STATUS[r.status]}</dd>
              <dt className="font-semibold">Categoría</dt>
              <dd>
                {r.category}
                {r.special_subtype && ` (${r.special_subtype})`}
              </dd>
              <dt className="font-semibold">Recibido</dt>
              <dd>{DATE_TIME.format(new Date(r.submitted_at))}</dd>
              <dt className="font-semibold">Barrio</dt>
              <dd>{r.neighborhood}</dd>
              <dt className="font-semibold">Ubicación exacta</dt>
              <dd>
                {r.lat.toFixed(6)}, {r.lon.toFixed(6)} ({r.location_source}
                {r.location_accuracy_m !== null && `, ±${Math.round(r.location_accuracy_m)} m`})
              </dd>
              <dt className="font-semibold">Descripción</dt>
              <dd className="whitespace-pre-line">{r.description ?? "Sin descripción"}</dd>
              {r.info_request && (
                <>
                  <dt className="font-semibold">Información pedida</dt>
                  <dd>{r.info_request}</dd>
                </>
              )}
              {r.duplicate_of_code && (
                <>
                  <dt className="font-semibold">Duplicado de</dt>
                  <dd className="font-mono">{r.duplicate_of_code}</dd>
                </>
              )}
            </dl>
          </Panel>
          <Panel title="Historial">
            <ol className="space-y-1">
              {r.history.map((h) => (
                <li key={h.at + h.to_status}>
                  {DATE_TIME.format(new Date(h.at))}: {h.from_status ? `${REPORT_STATUS[h.from_status]} → ` : ""}
                  <strong>{REPORT_STATUS[h.to_status]}</strong> ({h.actor_type === "STAFF" ? "personal" : h.actor_type === "REPORTER" ? "quien reportó" : "sistema"}
                  {h.reason_code && `, ${REASON_LABEL.get(h.reason_code)?.toLowerCase() ?? h.reason_code}`})
                </li>
              ))}
            </ol>
          </Panel>
        </div>

        <div className="space-y-4">
          {r.status === "RECEIVED" && (
            <Button disabled={busy} className="w-full" onClick={() => act(() => startReview(r.id, r.version), "Reporte en revisión.")}>
              Empezar revisión
            </Button>
          )}
          {open && (
            <Panel title="Aceptar">
              <form onSubmit={onForm((f) => {
                const [mode, pointId] = String(f.get("point")).split(":");
                send({ decision: "ACCEPT", point_mode: mode as "NEW" | "LINK" | "REOPEN", point_id: pointId || undefined }, "Reporte aceptado.");
              })} className="space-y-2">
                <fieldset className="space-y-2">
                  <legend className="font-semibold">¿A qué punto crítico pertenece?</legend>
                  <label className="flex min-h-11 items-center gap-2">
                    <input type="radio" name="point" value="NEW:" defaultChecked /> Crear un punto crítico nuevo
                  </label>
                  {r.nearby_points.map((p) => (
                    <label key={p.id} className="flex min-h-11 items-center gap-2">
                      <input type="radio" name="point" value={`${p.suggested_mode}:${p.id}`} />
                      {/* Un solo bloque de texto: en el flex, cada trozo suelto se volvía una columna. */}
                      <span>
                        {p.suggested_mode === "REOPEN" ? "Reabrir" : "Vincular a"} <span className="font-mono">{p.public_code}</span> (
                        {POINT_STATUS[p.status]}, a {Math.round(p.distance_m)} m)
                      </span>
                    </label>
                  ))}
                </fieldset>
                <Button type="submit" disabled={busy}>Aceptar reporte</Button>
              </form>
            </Panel>
          )}
          {open && r.duplicate_candidates.length > 0 && (
            <Panel title="Marcar como duplicado">
              <form onSubmit={onForm((f) => send({ decision: "MARK_DUPLICATE", duplicate_of: String(f.get("original")) }, "Marcado como duplicado."))} className="space-y-2">
                <fieldset className="space-y-2">
                  <legend className="font-semibold">Reporte original (a 30 m o menos, últimos 30 días)</legend>
                  {r.duplicate_candidates.map((c, i) => (
                    <label key={c.id} className="flex min-h-11 items-center gap-2">
                      <input type="radio" name="original" value={c.id} defaultChecked={i === 0} />
                      <span>
                        <span className="font-mono">{c.public_code}</span> ({REPORT_STATUS[c.status]}, a {Math.round(c.distance_m)} m)
                      </span>
                    </label>
                  ))}
                </fieldset>
                <Button type="submit" variant="secondary" disabled={busy}>Marcar como duplicado</Button>
              </form>
            </Panel>
          )}
          {r.status === "UNDER_REVIEW" && (
            <Panel title="Pedir más información">
              <form onSubmit={onForm((f) => send({ decision: "REQUEST_INFO", message: String(f.get("message")) }, "Pedimos más información a quien reportó."))} className="space-y-2">
                <label className="block font-semibold">
                  Mensaje para quien reportó (lo verá con su código)
                  <textarea name="message" required maxLength={500} rows={3} className={FIELD} />
                </label>
                <Button type="submit" variant="secondary" disabled={busy}>Pedir información</Button>
              </form>
            </Panel>
          )}
          {(open || r.status === "NEEDS_INFO") && (
            <Panel title="Rechazar">
              <form onSubmit={onForm((f) => send({ decision: "REJECT", reason: String(f.get("reason")) }, "Reporte rechazado."))} className="space-y-2">
                <label className="block font-semibold">
                  Motivo
                  <select name="reason" required className={FIELD}>
                    {REJECT_REASONS.map(([code, label]) => (
                      <option key={code} value={code}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <Button type="submit" variant="danger" disabled={busy}>Rechazar reporte</Button>
              </form>
            </Panel>
          )}
          {!open && r.status !== "NEEDS_INFO" && (
            <Alert kind="info">Este reporte ya tiene una decisión: {REPORT_STATUS[r.status]}.</Alert>
          )}
          {r.status === "NEEDS_INFO" && <Alert kind="info">Esperando a que quien reportó agregue una foto.</Alert>}
        </div>
      </div>
    </div>
  );
}
