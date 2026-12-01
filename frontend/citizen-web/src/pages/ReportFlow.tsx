import { Icon } from "../components/icons";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ApiError, type Category, getCategories, OFFLINE, submitReport, type SubmitResult } from "../api";
import { Alert, Button, Heading, LinkButton } from "../components/ui";
import { clearDraft, type Draft, emptyDraft, loadDraft, saveDraft } from "../draft";
import { compressPhoto } from "../photo";

// El mapa se carga solo al llegar al paso 3: la portada queda ligera en móviles de gama baja.
const LocationPicker = lazy(() => import("../components/LocationPicker"));

const SUBTYPES: Record<string, string> = {
  UNKNOWN: "No estoy seguro",
  ELECTRONIC: "Electrónicos",
  BATTERIES: "Pilas o baterías",
  TIRES: "Llantas",
  CHEMICALS_OILS: "Químicos o aceites",
  MEDICAL_BIOHAZARD: "Medicamentos o jeringas",
  ASBESTOS: "Asbesto",
};
const MAX_DESCRIPTION = 500;

/** Pantalla 2 (UX §4): tipo de problema → foto → ubicación → confirmación. */
export function ReportFlow() {
  const [draft, setDraft] = useState<Draft | null>(null);
  const [pending, setPending] = useState<Draft | null>(null); // borrador previo sin terminar
  const [categories, setCategories] = useState<Category[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<SubmitResult | null>(null);

  useEffect(() => {
    loadDraft().then((d) => (d && d.step > 1 ? setPending(d) : setDraft(emptyDraft())));
    getCategories()
      .then(setCategories)
      .catch((e: ApiError) => setError(e.message));
  }, []);

  const update = (patch: Partial<Draft>) =>
    setDraft((d) => {
      const next = { ...(d as Draft), ...patch };
      void saveDraft(next);
      return next;
    });

  if (done) return <Done result={done} />;
  if (pending)
    return (
      <div>
        <Heading lead="Guardamos lo que llevabas en este teléfono. Puedes seguir donde lo dejaste.">Tienes un reporte sin terminar</Heading>
        <div className="actions">
          <Button onClick={() => (setDraft(pending), setPending(null))}>Continuar mi reporte</Button>
          <Button variant="secondary" onClick={() => (void clearDraft(), setDraft(emptyDraft()), setPending(null))}>
            Empezar uno nuevo
          </Button>
        </div>
      </div>
    );
  if (!draft) return <p role="status">Cargando…</p>;

  const category = categories.find((c) => c.code === draft.category);
  const go = (step: number) => update({ step });

  return (
    <div className="space-y-5">
      {error && <Alert>{error}</Alert>}
      {draft.step === 1 && (
        <CategoryStep
          categories={categories}
          onPick={(c) => update({ category: c.code, subtype: null, step: c.handling === "SPECIAL" ? 1.5 : 2 })}
        />
      )}
      {draft.step === 1.5 && category && (
        <SafetyStep
          category={category}
          subtype={draft.subtype}
          onSubtype={(subtype) => update({ subtype })}
          onBack={() => go(1)}
          onNext={() => go(2)}
        />
      )}
      {draft.step === 2 && (
        <PhotoStep
          photo={draft.photo}
          onPhoto={(photo) => update({ photo })}
          onBack={() => go(category?.handling === "SPECIAL" ? 1.5 : 1)}
          onNext={() => go(3)}
        />
      )}
      {draft.step === 3 && (
        <section className="space-y-4">
          <Heading step={3}>¿Dónde está?</Heading>
          <Suspense fallback={<p role="status">Cargando el mapa…</p>}>
            <LocationPicker
              lat={draft.lat}
              lon={draft.lon}
              onChange={(lat, lon, source, accuracy) => update({ lat, lon, source, accuracy })}
              onBack={() => go(2)}
              onNext={() => go(4)}
            />
          </Suspense>
        </section>
      )}
      {draft.step === 4 && category && draft.photo && draft.lat !== null && draft.lon !== null && (
        <ConfirmStep
          draft={draft}
          category={category}
          onChange={update}
          onBack={() => go(3)}
          onDone={async (result) => {
            await clearDraft();
            localStorage.setItem(`ev-token:${result.public_code}`, result.reporter_token);
            setDone(result);
          }}
        />
      )}
    </div>
  );
}

function CategoryStep({ categories, onPick }: { categories: Category[]; onPick: (c: Category) => void }) {
  return (
    <section>
      <Heading step={1} lead="Elige lo que más se parezca. Lo revisamos antes de publicarlo.">¿Qué encontraste?</Heading>
      <ul className="option-list">
        {categories.map((c) => (
          <li key={c.code}>
            {/* Con A++ en móvil el icono va encima: al lado, el texto quedaba en ~140 px y desbordaba. */}
            <button type="button" onClick={() => onPick(c)} className="option max-sm:[html[data-text=xl]_&]:grid-cols-1">
              <span className="service-row-icon"><Icon name={c.icon} /></span>
              <span className="min-w-0">
                <strong>{c.name}</strong>
                <small>{c.help}</small>
              </span>
            </button>
          </li>
        ))}
      </ul>
      <p className="mt-5"><LinkButton to="/animal" variant="ghost" wide={false}>¿Encontraste un animal muerto?</LinkButton></p>
    </section>
  );
}

function SafetyStep(props: {
  category: Category;
  subtype: string | null;
  onSubtype: (s: string) => void;
  onBack: () => void;
  onNext: () => void;
}) {
  return (
    <section className="space-y-4">
      <Heading step={1} lead="Algunos residuos pueden hacerte daño. Lee esto antes de acercarte.">Antes de seguir, cuídate</Heading>
      {/* RN-27 y RN-28: los textos vienen del servidor para corregirlos sin publicar otra versión. */}
      <Alert kind="warning">{props.category.safety_warning}</Alert>
      {props.category.emergency_notice && <Alert kind="info">{props.category.emergency_notice}</Alert>}
      <fieldset className="space-y-2">
        <legend className="text-lg font-semibold">¿Sabes qué es? (opcional)</legend>
        {(props.category.subtypes ?? []).map((s) => (
          <label key={s} className="flex min-h-12 items-center gap-3 border-b border-line px-1 text-lg">
            <input
              type="radio"
              name="subtipo"
              className="h-6 w-6"
              checked={(props.subtype ?? "UNKNOWN") === s}
              onChange={() => props.onSubtype(s)}
            />
            {SUBTYPES[s] ?? s}
          </label>
        ))}
      </fieldset>
      <div className="actions">
        <Button onClick={props.onNext}>Entendido, continuar</Button>
        <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
      </div>
    </section>
  );
}

function PhotoStep(props: { photo: Blob | null; onPhoto: (b: Blob) => void; onBack: () => void; onNext: () => void }) {
  const camera = useRef<HTMLInputElement>(null);
  const gallery = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!props.photo) return setUrl(null);
    const u = URL.createObjectURL(props.photo);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [props.photo]);

  const pick = async (input: HTMLInputElement) => {
    const file = input.files?.[0];
    input.value = ""; // permite volver a elegir el mismo archivo
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      props.onPhoto(await compressPhoto(file));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="space-y-4">
      <Heading step={2} lead="La foto ayuda a confirmar el problema. La revisamos antes de publicarla y no mostramos rostros ni placas.">
        ¿Tienes una foto?
      </Heading>
      <input ref={camera} type="file" accept="image/*" capture="environment" className="sr-only" tabIndex={-1}
        aria-hidden="true" onChange={(e) => pick(e.target)} />
      <input ref={gallery} type="file" accept="image/jpeg,image/png,image/webp,image/*" className="sr-only" tabIndex={-1}
        aria-hidden="true" onChange={(e) => pick(e.target)} />
      <Button onClick={() => camera.current?.click()} disabled={busy}>
        <Icon name="camera" />Tomar foto
      </Button>
      <Button variant="secondary" onClick={() => gallery.current?.click()} disabled={busy}>
        Elegir una foto que ya tengo
      </Button>
      {busy && <p role="status" className="text-lg">Preparando la foto…</p>}
      {error && <Alert>{error}</Alert>}
      {url && <img src={url} alt="Vista previa de la foto que vas a enviar" className="w-full rounded-xl border border-line" />}
      <div className="actions">
        <Button onClick={props.onNext} disabled={!props.photo || busy}>Continuar</Button>
        <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
      </div>
    </section>
  );
}

function ConfirmStep(props: {
  draft: Draft;
  category: Category;
  onChange: (p: Partial<Draft>) => void;
  onBack: () => void;
  onDone: (r: SubmitResult) => Promise<void>;
}) {
  const { draft } = props;
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = async () => {
    setSending(true);
    setError(null);
    try {
      await props.onDone(
        await submitReport({
          idempotencyKey: draft.idempotencyKey,
          category: draft.category as string,
          subtype: draft.subtype,
          lat: draft.lat as number,
          lon: draft.lon as number,
          source: draft.source,
          accuracy: draft.accuracy,
          description: draft.description,
          aiConsent: draft.aiConsent,
          photo: draft.photo as Blob,
        }),
      );
    } catch (e) {
      const err = e as ApiError;
      setError(err.code === OFFLINE ? `${err.message} Tu reporte sigue guardado en este teléfono.` : err.message);
      setSending(false);
    }
  };

  return (
    <section className="space-y-4" aria-busy={sending}>
      <Heading step={4} lead="Mira que todo esté bien. Puedes volver atrás para cambiar algo.">¿Lo enviamos?</Heading>
      <dl className="facts">
        <div><dt>Qué es</dt><dd>{props.category.name}</dd></div>
        <div><dt>Foto</dt><dd>Lista</dd></div>
        <div><dt>Lugar</dt><dd>Marcado en el mapa</dd></div>
      </dl>
      <div>
        <label htmlFor="descripcion" className="block font-semibold">¿Algo más que debamos saber? (opcional)</label>
        <textarea
          id="descripcion"
          aria-describedby="descripcion-ayuda"
          maxLength={MAX_DESCRIPTION}
          rows={3}
          value={draft.description}
          onChange={(e) => props.onChange({ description: e.target.value })}
          className="field mt-2"
        />
        <p id="descripcion-ayuda" className="text-base text-muted">
          {draft.description.length} de {MAX_DESCRIPTION} caracteres. No escribas nombres ni datos personales.
        </p>
      </div>
      {/* DP-7: consentimiento separado, opcional y NO premarcado. */}
      <label className="flex items-start gap-3 text-lg">
        <input
          type="checkbox"
          className="mt-1 h-6 w-6 shrink-0"
          checked={draft.aiConsent}
          onChange={(e) => props.onChange({ aiConsent: e.target.checked })}
        />
        <span>Permito usar mi foto para mejorar la detección automática de basura (opcional, puedo retirarlo).</span>
      </label>
      {error && <Alert>{error}</Alert>}
      <div className="actions">
        <Button onClick={send} disabled={sending}>{sending ? "Enviando…" : "Enviar reporte"}</Button>
        <Button variant="secondary" onClick={props.onBack} disabled={sending}>Atrás</Button>
      </div>
    </section>
  );
}

function Done({ result }: { result: SubmitResult }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard?.writeText(result.public_code);
    setCopied(true);
  };
  return (
    <section className="space-y-5">
      <Heading lead={<>Está en {result.territory.neighborhood}, {result.territory.commune}, con estado <strong>{result.status.label}</strong>.</>}>
        ¡Gracias! Recibimos tu reporte
      </Heading>
      <div className="panel">
        <p className="font-semibold">Guarda este código para ver en qué va:</p>
        <p className="mt-1 text-4xl font-extrabold tracking-[0.04em] text-ink tabular-nums">{result.public_code}</p>
      </div>
      <Button onClick={copy}>{copied ? "Código copiado" : "Copiar código"}</Button>
      {copied && <p role="status" className="sr-only">Código copiado</p>}
      {"share" in navigator && (
        <Button
          variant="secondary"
          onClick={() => navigator.share({ title: "Mi reporte en EcoVision", text: `Código ${result.public_code}` }).catch(() => {})}
        >
          Compartir o guardar
        </Button>
      )}
      <LinkButton to={`/r/${result.public_code}`}>Ver cómo va mi reporte</LinkButton>
      <LinkButton to="/inicio" variant="ghost">Volver al inicio</LinkButton>
    </section>
  );
}
