import { type FormEvent, type ReactNode, useCallback, useEffect, useState } from "react";
import { useActions } from "../actions";
import { ModeratedPhoto } from "../BlurEditor";
import {
  addInterventionPhoto,
  type ApiError,
  changeIntervention,
  createIntervention,
  getPoint,
  type Intervention,
  moderatePhoto,
  type PointDetail as Detail,
  verifyCleanup,
} from "../api";
import { Alert, Button, DATE_TIME, Heading, Link, POINT_STATUS } from "../ui";

const INTERVENTION_STATUS = { PLANNED: "Programada", IN_PROGRESS: "En curso", COMPLETED: "Terminada", CANCELLED: "Cancelada" };
const PHASE = { BEFORE: "Antes", AFTER: "Después" };
const PHOTO_STATUS = { PENDING: "sin moderar (privada)", APPROVED: "aprobada (pública)", REJECTED: "rechazada" };
// Motivos del historial (monitoring: CriticalPointEvent, "OPENED" y "RECURRENCE"); un código nuevo se muestra tal cual.
const REASON: Record<string, string> = {
  OPENED: "abierto al aceptar un reporte",
  START_INTERVENTION: "empezó una limpieza",
  COMPLETE_INTERVENTION: "terminó una limpieza",
  CANCEL_INTERVENTION: "se canceló la limpieza",
  CLEANUP_APPROVED: "limpieza aprobada",
  CLEANUP_REJECTED: "limpieza rechazada",
  REOPEN: "reabierto",
  RECURRENCE: "el problema volvió",
};
const FIELD = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="space-y-3 rounded-xl bg-white p-4 shadow">
      <h2 className="text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

const fields = (handler: (form: FormData, el: HTMLFormElement) => void) => (e: FormEvent<HTMLFormElement>) => {
  e.preventDefault();
  handler(new FormData(e.currentTarget), e.currentTarget);
};

/** Un punto crítico: limpiezas (RN-18..20) y verificación de limpieza (RN-12). */
export function PointDetail({ id }: { id: string }) {
  const [p, setP] = useState<Detail | null>(null);
  const load = useCallback(() => getPoint(id).then(setP).catch((e: ApiError) => setNotice({ kind: "error", text: e.message })), [id]);
  const { busy, notice, setNotice, act } = useActions(load, "Otra persona cambió este punto. Te mostramos la versión actual.");
  useEffect(() => {
    load();
  }, [load]);

  if (!p) return notice ? <Alert>{notice.text}</Alert> : <p role="status">Cargando punto…</p>;

  const afterPhotos = p.interventions.flatMap((i) => i.photos.filter((ph) => ph.phase === "AFTER").map((ph) => ({ ...ph, intervention: i })));
  const canRegister = p.status === "CONFIRMED" || p.status === "IN_INTERVENTION";

  return (
    <div className="space-y-4">
      <Link to="/puntos">← Volver a los puntos</Link>
      <Heading>
        Punto crítico <span className="font-mono">{p.public_code}</span>
      </Heading>
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <div className="space-y-4">
          <Panel title="Datos">
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
              <dt className="font-semibold">Estado</dt>
              <dd>{POINT_STATUS[p.status]}</dd>
              <dt className="font-semibold">Barrio</dt>
              <dd>{p.neighborhood}</dd>
              <dt className="font-semibold">Ubicación exacta</dt>
              <dd>
                {p.lat.toFixed(6)}, {p.lon.toFixed(6)}
              </dd>
              <dt className="font-semibold">Abierto</dt>
              <dd>{DATE_TIME.format(new Date(p.opened_at))}</dd>
              <dt className="font-semibold">Reincidencia</dt>
              <dd>{p.recurrence_count === 0 ? "No ha vuelto a aparecer" : `Volvió a aparecer ${p.recurrence_count} ${p.recurrence_count === 1 ? "vez" : "veces"}`}</dd>
              <dt className="font-semibold">Reportes vinculados</dt>
              <dd className="flex flex-wrap gap-3">
                {p.reports.map((r) => (
                  <Link key={r.id} to={`/reportes/${r.id}`} className="font-mono">
                    {r.public_code}
                  </Link>
                ))}
              </dd>
            </dl>
          </Panel>

          <Panel title="Limpiezas">
            {p.interventions.length === 0 && <p>Aún no hay limpiezas registradas.</p>}
            <ul className="space-y-4">
              {p.interventions.map((i) => (
                <InterventionCard key={i.id} i={i} busy={busy} act={act} />
              ))}
            </ul>
          </Panel>

          <Panel title="Historial">
            <ol className="space-y-1">
              {p.history.map((h) => (
                <li key={h.at + h.to_status}>
                  {DATE_TIME.format(new Date(h.at))}: {h.from_status ? `${POINT_STATUS[h.from_status]} → ` : ""}
                  <strong>{POINT_STATUS[h.to_status]}</strong>
                  {h.reason_code && ` · ${REASON[h.reason_code] ?? h.reason_code}`}
                </li>
              ))}
            </ol>
          </Panel>
        </div>

        <div className="space-y-4">
          {p.status === "CLEANUP_PENDING_VERIFICATION" && (
            <Panel title="Verificar la limpieza">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const form = new FormData(e.currentTarget);
                  const decision = (e.nativeEvent as SubmitEvent).submitter?.getAttribute("value") as "APPROVED" | "REJECTED";
                  const notes = String(form.get("notes") ?? "").trim();
                  act(
                    () => verifyCleanup(p.id, p.version, { decision, evidence_media_ids: form.getAll("evidence").map(String), notes: notes || undefined }),
                    decision === "APPROVED" ? "Limpieza verificada: el lugar queda en verde." : "Limpieza rechazada: el lugar vuelve a «Problema confirmado».",
                  );
                }}
                className="space-y-3"
              >
                <fieldset className="space-y-2">
                  <legend className="font-semibold">Fotos de después que lo demuestran (RN-12)</legend>
                  {afterPhotos.length === 0 && <p>No hay fotos de después. Para aprobar, agrega una en la limpieza.</p>}
                  {afterPhotos.map((ph, n) => (
                    <label key={ph.id} className="flex items-center gap-3">
                      <input type="checkbox" name="evidence" value={ph.id} defaultChecked className="h-5 w-5" />
                      <img src={ph.url} alt={`Foto de después ${n + 1}`} className="h-20 w-28 rounded object-cover" />
                      <span>{INTERVENTION_STATUS[ph.intervention.status]}</span>
                    </label>
                  ))}
                </fieldset>
                <label className="block font-semibold">
                  Notas (obligatorias si rechazas)
                  <textarea name="notes" maxLength={2000} rows={3} className={FIELD} />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="submit" value="APPROVED" disabled={busy || afterPhotos.length === 0}>
                    Aprobar limpieza
                  </Button>
                  <Button type="submit" value="REJECTED" variant="danger" disabled={busy}>
                    Rechazar limpieza
                  </Button>
                </div>
              </form>
            </Panel>
          )}

          {canRegister && (
            <Panel title="Registrar una limpieza">
              <form
                onSubmit={fields((f, el) =>
                  act(async () => {
                    await createIntervention({
                      critical_point_id: p.id,
                      responsible_name: String(f.get("responsible")),
                      planned_date: String(f.get("planned") || "") || undefined,
                      observations: String(f.get("observations") || "") || undefined,
                    });
                    el.reset();
                  }, "Limpieza registrada como programada."),
                )}
                className="space-y-3"
              >
                <label className="block font-semibold">
                  Responsable (organización o grupo; no se publica)
                  <input name="responsible" required maxLength={200} className={FIELD} />
                </label>
                <label className="block font-semibold">
                  Fecha prevista
                  <input name="planned" type="date" className={FIELD} />
                </label>
                <label className="block font-semibold">
                  Observaciones
                  <textarea name="observations" maxLength={2000} rows={2} className={FIELD} />
                </label>
                <Button type="submit" disabled={busy}>Registrar limpieza</Button>
              </form>
            </Panel>
          )}

          {p.verifications.length > 0 && (
            <Panel title="Verificaciones anteriores">
              <ul className="space-y-2">
                {p.verifications.map((v) => (
                  <li key={v.id}>
                    {DATE_TIME.format(new Date(v.verified_at))}: <strong>{v.decision === "APPROVED" ? "Aprobada" : "Rechazada"}</strong>
                    {v.notes && ` — ${v.notes}`}
                  </li>
                ))}
              </ul>
            </Panel>
          )}
        </div>
      </div>
    </div>
  );
}

function InterventionCard({ i, busy, act }: { i: Intervention; busy: boolean; act: (fn: () => Promise<unknown>, done: string) => Promise<void> }) {
  const open = i.status === "PLANNED" || i.status === "IN_PROGRESS";
  return (
    <li className="space-y-3 rounded-lg border-2 border-gray-200 p-3">
      <p>
        <strong>{INTERVENTION_STATUS[i.status]}</strong>
        {i.responsible_name && ` · ${i.responsible_name}`}
        {i.planned_date && ` · prevista el ${i.planned_date}`}
      </p>
      {(i.started_at || i.completed_at) && (
        <p className="text-sm text-muted">
          {[i.started_at && `Empezó: ${DATE_TIME.format(new Date(i.started_at))}`, i.completed_at && `Terminó: ${DATE_TIME.format(new Date(i.completed_at))}`]
            .filter(Boolean)
            .join(" · ")}
        </p>
      )}
      {i.observations && <p>{i.observations}</p>}
      {i.photos.length > 0 && (
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {i.photos.map((ph, n) => (
            // El texto ocupa el alto sobrante (flex-1): los botones quedan alineados entre fotos.
            <ModeratedPhoto
              key={ph.id}
              photo={ph}
              alt={`${PHASE[ph.phase]} de la limpieza, foto ${n + 1}`}
              caption={`${PHASE[ph.phase]}, ${PHOTO_STATUS[ph.moderation_status]}`}
              busy={busy}
              act={act}
              approveLabel="Publicar"
              className="text-sm"
            >
              {ph.moderation_status === "APPROVED" && (
                <Button variant="danger" disabled={busy} onClick={() => act(() => moderatePhoto(ph.id, "REJECT"), "Foto retirada.")}>
                  Retirar
                </Button>
              )}
            </ModeratedPhoto>
          ))}
        </ul>
      )}
      {open && (
        <form
          onSubmit={fields((f, el) => {
            const file = f.get("photo");
            if (!(file instanceof File) || file.size === 0) return;
            act(async () => {
              await addInterventionPhoto(i.id, file, f.get("phase") as "BEFORE" | "AFTER");
              el.reset();
            }, "Foto agregada.");
          })}
          className="flex flex-wrap items-end gap-2"
        >
          <label className="font-semibold">
            Foto
            <input name="photo" type="file" accept="image/jpeg,image/png,image/webp" required className="mt-1 block" />
          </label>
          <label className="font-semibold">
            Momento
            <select name="phase" className={FIELD} defaultValue={i.status === "IN_PROGRESS" ? "AFTER" : "BEFORE"}>
              <option value="BEFORE">Antes</option>
              <option value="AFTER">Después</option>
            </select>
          </label>
          <Button type="submit" variant="secondary" disabled={busy}>Agregar foto</Button>
        </form>
      )}
      <div className="flex flex-wrap gap-2">
        {i.status === "PLANNED" && (
          <Button disabled={busy} onClick={() => act(() => changeIntervention(i.id, "start"), "Limpieza iniciada: el lugar está «En limpieza».")}>
            Iniciar limpieza
          </Button>
        )}
        {i.status === "IN_PROGRESS" && (
          <Button disabled={busy} onClick={() => act(() => changeIntervention(i.id, "complete"), "Limpieza terminada: queda por verificar.")}>
            Terminar limpieza
          </Button>
        )}
        {open && (
          <form
            onSubmit={fields((f) => act(() => changeIntervention(i.id, "cancel", { reason: String(f.get("reason")) }), "Limpieza cancelada."))}
            className="flex flex-wrap items-end gap-2"
          >
            <label className="font-semibold">
              Motivo para cancelar
              <input name="reason" required maxLength={1000} className={FIELD} />
            </label>
            <Button type="submit" variant="danger" disabled={busy}>Cancelar limpieza</Button>
          </form>
        )}
      </div>
    </li>
  );
}
