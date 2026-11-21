import { Icon } from "../components/icons";
import { useEffect, useState } from "react";
import { type CoverageArea, getCoverage } from "../api";
import { Heading } from "../components/ui";
import { ReportLookupForm } from "../components/ReportLookupForm";
import { navigate } from "../router";

const ACTIONS = [
  { to: "/reportar", icon: "camera", title: "Reportar basura", text: "Toma una foto y marca el lugar. Puedes hacerlo sin crear una cuenta." },
  { to: "/mapa", icon: "map", title: "Ver mapa ambiental", text: "Mira qué lugares del barrio tienen basura y en qué va cada uno." },
  { to: "/ayudar", icon: "community", title: "Ayudar a mi comunidad", text: "Confirma si un problema sigue ahí o si ya lo limpiaron." },
];

/** Pantalla 1 (UX §4): tres acciones principales; sin estadísticas ni herramientas complejas. */
export function Home() {
  const [coverage, setCoverage] = useState<CoverageArea[] | null>(null);
  useEffect(() => {
    getCoverage().then(setCoverage).catch(() => setCoverage(null));
  }, []);
  return (
    <div className="space-y-6">
      <Heading>¿Qué quieres hacer en el barrio?</Heading>
      {coverage && (
        <p className="-mt-2 flex items-center gap-2 text-lg text-muted">
          <Icon name="pin" className="h-5 w-5 shrink-0 text-brand-600" />
          {coverage.length
            ? `Por ahora recibimos reportes en: ${coverage.map((a) => a.name).join(", ")}.`
            : "Muy pronto empezaremos a recibir reportes en el barrio piloto."}
        </p>
      )}
      <nav aria-label="Acciones principales" className="grid gap-3 sm:grid-cols-2">
        {ACTIONS.map((a, i) => (
          <a
            key={a.to}
            href={a.to}
            onClick={(e) => {
              e.preventDefault();
              navigate(a.to);
            }}
            className={`flex min-w-0 items-start gap-4 p-4 max-sm:[html[data-text=xl]_&]:flex-col ${i === 0
              ? "rounded-lg bg-brand-800 text-white hover:bg-brand-700 sm:col-span-2"
              : "border-t border-brand-200 hover:bg-brand-50"}`}
          >
            <span className="pt-1">
              <Icon name={a.icon} className="h-7 w-7" />
            </span>
            <span className="min-w-0">
              <span className={`block font-semibold ${i === 0 ? "text-2xl" : "text-xl text-brand-800"}`}>{a.title}</span>
              <span className={`mt-1 block text-base ${i === 0 ? "text-brand-50" : "text-muted"}`}>{a.text}</span>
            </span>
          </a>
        ))}
      </nav>

      <section className="service-lookup rounded-md bg-brand-50 p-5"><ReportLookupForm /></section>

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
