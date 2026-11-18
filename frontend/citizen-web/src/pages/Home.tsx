import { useEffect, useRef, useState } from "react";
import { type CoverageArea, getCoverage } from "../api";
import { Alert, Heading, LinkButton } from "../components/ui";
import { navigate } from "../router";

/** Pantalla 1 (UX §4): tres acciones principales; sin estadísticas ni herramientas complejas. */
export function Home() {
  const [code, setCode] = useState("");
  const input = useRef<HTMLInputElement>(null);
  const [coverage, setCoverage] = useState<CoverageArea[] | null>(null);
  useEffect(() => {
    getCoverage().then(setCoverage).catch(() => setCoverage(null));
  }, []);
  return (
    <div className="space-y-6">
      <Heading>Entre todos podemos recuperar nuestros espacios</Heading>
      {coverage && (
        <Alert kind="info">
          {coverage.length
            ? `Por ahora recibimos reportes en: ${coverage.map((a) => a.name).join(", ")}.`
            : "Muy pronto empezaremos a recibir reportes en el barrio piloto."}
        </Alert>
      )}
      <nav aria-label="Acciones principales" className="space-y-3">
        <LinkButton to="/reportar" variant="primary">
          <span aria-hidden="true" className="mr-2">📷</span>Reportar basura
        </LinkButton>
        <LinkButton to="/mapa">
          <span aria-hidden="true" className="mr-2">🗺️</span>Ver mapa ambiental
        </LinkButton>
        <LinkButton to="/ayudar">
          <span aria-hidden="true" className="mr-2">🤝</span>Ayudar a mi comunidad
        </LinkButton>
      </nav>

      <form
        className="rounded-xl bg-brand-50 p-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (code.trim()) navigate(`/r/${encodeURIComponent(code.trim())}`);
          else input.current?.focus();
        }}
      >
        <label htmlFor="codigo" className="block text-lg font-semibold">
          ¿Ya hiciste un reporte? Consulta cómo va
        </label>
        <p id="codigo-ayuda" className="text-base text-muted">El código empieza por EV, por ejemplo EV-7K3M9Q2A.</p>
        <div className="mt-2 flex flex-wrap gap-2">
          <input
            ref={input}
            id="codigo"
            aria-describedby="codigo-ayuda"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            autoComplete="off"
            className="min-h-12 min-w-0 flex-1 basis-40 rounded-lg border-2 border-gray-500 px-3 text-lg uppercase"
          />
          <button type="submit" className="min-h-12 rounded-lg bg-brand-700 px-4 text-lg font-semibold text-white">
            Consultar
          </button>
        </div>
      </form>

      <a
        href="/"
        onClick={(e) => {
          e.preventDefault();
          navigate("/");
        }}
        className="inline-flex min-h-12 items-center text-lg font-semibold text-brand-800 underline underline-offset-4"
      >
        ¿Qué es EcoVision y cómo funciona?
      </a>
      <p className="text-base text-muted">
        Publicar un reporte no garantiza que una entidad limpie el lugar: ayuda a que el problema se conozca y se le haga seguimiento.
      </p>
    </div>
  );
}
