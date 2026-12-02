import { Icon } from "./icons";
import { useRef, useState } from "react";
import { ApiError, type Community, OFFLINE, type Status, validate, type ValidationKind } from "../api";
import { NO_STATUS_COLOR, STATUS_COLORS } from "../status";
import { compressPhoto } from "../photo";
import { Alert, Button } from "./ui";

/** Estado con color, forma y texto: nunca depende solo del color (UX §2, WCAG 1.4.1). */
export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className="inline-flex items-center gap-2 font-bold">
      <span
        aria-hidden="true"
        className="inline-block h-4 w-4 rounded-full border-2 border-page ring-1 ring-muted"
        style={{ backgroundColor: STATUS_COLORS[status.color] ?? NO_STATUS_COLOR }}
      />
      {status.label}
    </span>
  );
}

/** Lo que aportaron los vecinos, sin decir quién (UX §4 Pantalla 5). */
export function CommunitySummary({ summary }: { summary: Community | null }) {
  if (!summary || (summary.still_present === 0 && summary.appears_clean === 0))
    return <p className="text-lg text-muted">Aún no hay confirmaciones de vecinos.</p>;
  const still = summary.still_present === 1 ? "1 vecino confirmó" : `${summary.still_present} vecinos confirmaron`;
  const clean = summary.appears_clean === 1 ? "1 vecino cree" : `${summary.appears_clean} vecinos creen`;
  return (
    <ul className="space-y-1 text-lg">
      {summary.still_present > 0 && <li>{still} que sigue ahí.</li>}
      {summary.appears_clean > 0 && <li>{clean} que ya lo limpiaron.</li>}
    </ul>
  );
}

/** Acciones de la ficha (UX §4 Pantalla 4). Aportan evidencia; no cambian el estado (RN-13). */
export function ValidationActions({ kind, code }: { kind: "report" | "critical_point"; code: string }) {
  const [result, setResult] = useState<{ kind: "info" | "error"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const camera = useRef<HTMLInputElement>(null);
  // Una clave por tipo hasta que el servidor responda: si se cortó la red, el reintento no duplica.
  const keys = useRef<Partial<Record<ValidationKind, string>>>({});

  const send = async (v: ValidationKind, photo?: Blob) => {
    setBusy(true);
    const key = (keys.current[v] ??= crypto.randomUUID());
    try {
      const r = await validate(kind, code, v, key, photo);
      delete keys.current[v];
      setResult({ kind: "info", text: r.message });
    } catch (e) {
      if ((e as ApiError).code !== OFFLINE) delete keys.current[v];
      setResult({ kind: "error", text: (e as ApiError).message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby={`ayuda-${code}`} className="panel space-y-3">
      <h2 id={`ayuda-${code}`} className="text-2xl">
        ¿Pasaste por aquí hace poco?
      </h2>
      <p className="text-muted">Cuéntanos cómo lo viste. No necesitas cuenta.</p>
      <Button variant="secondary" disabled={busy} onClick={() => send("STILL_PRESENT")}>
        Sí, todavía está ahí
      </Button>
      <Button variant="secondary" disabled={busy} onClick={() => send("APPEARS_CLEAN")}>
        Creo que ya lo limpiaron
      </Button>
      <Button variant="secondary" disabled={busy} onClick={() => camera.current?.click()}>
        <Icon name="camera" />Agregar fotografía
      </Button>
      <input
        ref={camera}
        type="file"
        accept="image/*"
        capture="environment"
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={async (e) => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (!file) return;
          try {
            await send("PHOTO_ONLY", await compressPhoto(file));
          } catch (err) {
            setResult({ kind: "error", text: (err as Error).message });
          }
        }}
      />
      {result && <Alert kind={result.kind}>{result.text}</Alert>}
      <p className="text-base text-muted">
        Tu confirmación ayuda al equipo a revisar el lugar. No cambia el estado por sí sola.
      </p>
    </section>
  );
}
