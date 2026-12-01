import { useEffect, useState } from "react";
import { type CoverageArea, getCoverage } from "../api";
import { Icon } from "../components/icons";
import { ReportLookupForm } from "../components/ReportLookupForm";
import { Heading, Link } from "../components/ui";

const ACTIONS = [
  { to: "/reportar", icon: "camera", title: "Reportar basura", text: "Toma una foto y marca el lugar. Sin cuenta y en un minuto." },
  { to: "/mapa", icon: "map", title: "Ver el mapa del barrio", text: "Mira qué lugares tienen basura y en qué va cada uno." },
  { to: "/ayudar", icon: "community", title: "Confirmar lugares", text: "Si pasas por un lugar reportado, cuéntanos si sigue sucio o ya lo limpiaron." },
];

/** Pantalla 1 (UX §4): lo que se puede hacer, en filas grandes; la primera es la acción principal. */
export function Home() {
  const [coverage, setCoverage] = useState<CoverageArea[] | null>(null);
  useEffect(() => {
    getCoverage().then(setCoverage).catch(() => setCoverage(null));
  }, []);
  return (
    <div className="space-y-10">
      <Heading
        lead={
          coverage &&
          (coverage.length
            ? `Por ahora recibimos reportes en ${coverage.map((a) => a.name).join(", ")}.`
            : "Muy pronto empezaremos a recibir reportes en el barrio piloto.")
        }
      >
        ¿Qué quieres hacer?
      </Heading>
      <nav aria-label="Acciones principales" className="service-rows">
        {ACTIONS.map((a, i) => (
          <Link key={a.to} to={a.to} className={`service-row ${i === 0 ? "primary" : ""}`}>
            <span className="service-row-icon"><Icon name={a.icon} /></span>
            <span>
              <strong>{a.title}</strong>
              <small>{a.text}</small>
            </span>
          </Link>
        ))}
      </nav>
      <section className="panel"><ReportLookupForm /></section>
      <p className="note">
        Reportar no garantiza que una entidad limpie el lugar, pero ayuda a que el problema se conozca y se le haga
        seguimiento. <Link to="/" className="text-link">Cómo funciona EcoVision</Link>
      </p>
    </div>
  );
}
