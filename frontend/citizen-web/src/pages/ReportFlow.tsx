import { Icon } from "../components/icons";
import { lazy, Suspense, useEffect, useRef, useState } from "react";
import { ApiError, type Category, getCategories, OFFLINE, submitReport, type SubmitResult } from "../api";
import { Alert, Button, Heading, LIFT, LinkButton } from "../components/ui";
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
      <div className="space-y-4">
        <Heading>Tienes un reporte sin terminar</Heading>
        <p className="text-lg">Guardamos lo que llevabas en este teléfono.</p>
        <Button onClick={() => (setDraft(pending), setPending(null))}>Continuar mi reporte</Button>
        <Button variant="secondary" onClick={() => (void clearDraft(), setDraft(emptyDraft()), setPending(null))}>
          Empezar uno nuevo
        </Button>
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
    <section className="space-y-4">
      <Heading step={1}>¿Qué encontraste?</Heading>
      <ul className="space-y-3">
        {categories.map((c) => (
          <li key={c.code}>
            <button
              type="button"
              onClick={() => onPick(c)}
              // Con A++ en móvil el icono va encima: al lado, el texto quedaba en ~140 px y desbordaba.
              className={`flex min-h-16 w-full items-center gap-4 rounded-md max-sm:[html[data-text=xl]_&]:flex-col max-sm:[html[data-text=xl]_&]:items-start border border-brand-200 bg-white p-4 text-left hover:border-brand-800 hover:bg-brand-50 ${LIFT}`}
            >
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-md bg-brand-50">
                <Icon name={c.icon} className="h-6 w-6 text-brand-700" />
              </span>
              <span className="min-w-0">
                <span className="block text-xl font-semibold leading-tight text-brand-800">{c.name}</span>
                <span className="block text-base text-muted">{c.help}</span>
              </span>
            </button>
          </li>
        ))}
      </ul>
      <LinkButton to="/animal" variant="ghost">¿Encontraste un animal muerto?</LinkButton>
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
      <Heading step={1}>Antes de seguir, cuídate</Heading>
      {/* RN-27 y RN-28: los textos vienen del servidor para corregirlos sin publicar otra versión. */}
      <Alert kind="warning">{props.category.safety_warning}</Alert>
      {props.category.emergency_notice && <Alert kind="info">{props.category.emergency_notice}</Alert>}
      <fieldset className="space-y-2">
        <legend className="text-lg font-semibold">¿Sabes qué es? (opcional)</legend>
        {(props.category.subtypes ?? []).map((s) => (
          <label key={s} className="flex min-h-12 items-center gap-3 rounded-xl border border-brand-200 bg-white px-3 text-lg">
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
      <Button onClick={props.onNext}>Entendido, continuar</Button>
      <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
    </section>
  );
}

function PhotoStep(props: { photo: Blob | null; onPhoto: (b: Blob) => void; onBack: () => void; onNext: () => void }) {
  const camera = useRef<HTMLInputElement>(null);
  const gallery = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!props.photo) return setUrl(null);
    const u = URL.createObjectURL(props.photo);
    setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [props.photo]);

  const pick = async (file: File | undefined) => {
    if (!file) return;
    setBusy(true);
    props.onPhoto(await compressPhoto(file));
    setBusy(false);
  };

  return (
    <section className="space-y-4">
      <Heading step={2}>Toma una foto</Heading>
      <p className="text-lg">La foto ayuda a confirmar el problema. Antes de publicarla la revisamos y no mostramos rostros ni placas.</p>
      <input ref={camera} type="file" accept="image/*" capture="environment" className="sr-only" tabIndex={-1}
        aria-hidden="true" onChange={(e) => pick(e.target.files?.[0])} />
      <input ref={gallery} type="file" accept="image/jpeg,image/png,image/webp,image/*" className="sr-only" tabIndex={-1}
        aria-hidden="true" onChange={(e) => pick(e.target.files?.[0])} />
      <Button onClick={() => camera.current?.click()} disabled={busy}>
        <Icon name="camera" />Tomar foto
      </Button>
      <Button variant="secondary" onClick={() => gallery.current?.click()} disabled={busy}>
        Elegir una foto de mi teléfono
      </Button>
      {busy && <p role="status" className="text-lg">Preparando la foto…</p>}
      {url && <img src={url} alt="Vista previa de la foto que vas a enviar" className="w-full rounded-2xl border border-brand-200" />}
      <Button onClick={props.onNext} disabled={!props.photo || busy}>Continuar</Button>
      <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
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
      <Heading step={4}>Revisa y envía</Heading>
      <dl className="space-y-2 rounded-xl bg-brand-50 p-4 text-lg">
        <div><dt className="font-semibold">Tipo de problema</dt><dd>{props.category.name}</dd></div>
        <div><dt className="font-semibold">Foto</dt><dd>Lista</dd></div>
        <div><dt className="font-semibold">Ubicación</dt><dd>Marcada en el mapa</dd></div>
      </dl>
      <div>
        <label htmlFor="descripcion" className="block text-lg font-semibold">Comentario (opcional)</label>
        <textarea
          id="descripcion"
          aria-describedby="descripcion-ayuda"
          maxLength={MAX_DESCRIPTION}
          rows={3}
          value={draft.description}
          onChange={(e) => props.onChange({ description: e.target.value })}
          className="mt-1 w-full rounded-lg border-2 border-muted p-3 text-lg"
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
      <Button onClick={send} disabled={sending}>{sending ? "Enviando…" : "Enviar reporte"}</Button>
      <Button variant="secondary" onClick={props.onBack} disabled={sending}>Atrás</Button>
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
      <Heading>¡Gracias! Recibimos tu reporte</Heading>
      <p className="text-lg">
        Lugar: {result.territory.neighborhood}, {result.territory.commune}. Estado: <strong>{result.status.label}</strong>.
      </p>
      <div className="rounded-2xl border-2 border-dashed border-brand-600 bg-white p-5 text-center">
        <p className="text-lg">Tu código para consultarlo:</p>
        <p className="font-mono text-3xl font-bold tracking-wider text-brand-800">{result.public_code}</p>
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
