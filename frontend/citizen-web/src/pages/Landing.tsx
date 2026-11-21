import { type ReactNode, useEffect, useRef, useState } from "react";
import { getSummary, type Indicator } from "../api";
import { Icon } from "../components/icons";
import { LinkButton } from "../components/ui";
import { ReportLookupForm } from "../components/ReportLookupForm";
import { STATUS_COLORS } from "../status";

/** Presentación pública (raíz del sitio). Dirección visual vigente en docs/UX_UI_DESIGN.md §13.
 * El barrio real es el protagonista; la app en sí empieza en /inicio. */

const STEPS = [
  { title: "Toma una foto", text: "De la basura acumulada, los escombros o los muebles abandonados en la calle." },
  { title: "Marca el lugar", text: "Con tu ubicación o tocando el mapa. No necesitas crear una cuenta." },
  { title: "Sigue el proceso", text: "Con tu código ves cómo avanza, desde la revisión hasta la limpieza." },
];

const JOURNEY = [
  { label: "Pendiente de verificación", color: "yellow", text: "Recibimos tu reporte y un equipo revisa la foto y el lugar." },
  { label: "Problema confirmado", color: "red", text: "El problema es real y queda en el mapa para que se atienda." },
  { label: "En limpieza", color: "blue", text: "Una organización o un grupo del barrio está limpiando." },
  { label: "Limpieza por verificar", color: "blue", text: "Se informó de la limpieza. El equipo revisa cómo quedó el lugar." },
  { label: "Limpieza verificada", color: "green", text: "Comprobamos con fotos que el lugar quedó limpio." },
];

// Lenguaje ciudadano (Q-1): "lugares", nunca "puntos críticos".
const FIGURE_TEXT: Record<string, { label: string; definition: string }> = {
  ACTIVE_CRITICAL_POINTS: { label: "lugares con el problema activo", definition: "Confirmados y aún sin limpieza verificada." },
  RECOVERED_PLACES: { label: "lugares recuperados", definition: "Con la limpieza verificada en los últimos 30 días." },
  REPORTS_LAST_7_DAYS: { label: "reportes esta semana", definition: "Enviados por vecinos en los últimos 7 días." },
};

function Section({ id, title, children, className = "" }: { id: string; title: string; children: ReactNode; className?: string }) {
  return (
    <section aria-labelledby={id} className={`service-section ${className}`}>
      <div className="landing-frame">
        <h2 id={id} className="max-w-xl text-2xl leading-tight text-brand-800">
          {title}
        </h2>
        <div className="min-w-0">{children}</div>
      </div>
    </section>
  );
}

export function Landing() {
  const [figures, setFigures] = useState<Indicator[] | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    title.current?.focus();
    getSummary()
      .then((s) => setFigures(s.indicators))
      .catch(() => setFigures(null));
  }, []);

  return (
    <div>
      <header className="service-intro landing-frame">
        <div>
          <p className="service-territory"><Icon name="pin" className="size-4" /> Medellín <span aria-hidden="true">/</span> Comuna 5</p>
          <h1 ref={title} tabIndex={-1} className="service-title">Reportes de basura en Tejelo</h1>
          <p className="service-description">Avisa dónde hay residuos en la calle y consulta qué ha pasado con el lugar.</p>
        </div>
        <nav aria-label="Servicios del barrio" className="service-shortcuts">
          <LinkButton to="/reportar" variant="primary"><Icon name="camera" />Reportar basura</LinkButton>
          <LinkButton to="/mapa" variant="secondary"><Icon name="map" />Ver el mapa del barrio</LinkButton>
          <a href="#consulta" className="service-shortcut"><Icon name="search" />Consultar mi reporte</a>
        </nav>
      </header>

      <div className="bg-brand-50">
        <div className="landing-frame service-band">
          <div id="consulta" className="service-lookup"><ReportLookupForm /></div>
          <figure className="district-photo">
            <img src="/photos/castilla-calle-960.webp"
              srcSet="/photos/castilla-calle-960.webp 960w, /photos/castilla-calle-1280.webp 1280w"
              sizes="(min-width: 900px) 43vw, 100vw" alt="Calle de Castilla con vista hacia las laderas de Medellín" />
            <figcaption><span>Castilla, Medellín</span>
              <a href="https://commons.wikimedia.org/wiki/File:CASTILLA,_MEDELLIN_-_panoramio.jpg">Foto de José David Román Ramírez</a>
            </figcaption>
          </figure>
        </div>
      </div>

      <Section id="como-funciona" title="Cómo reportar en Tejelo">
        <ol className="service-steps">
          {STEPS.map((s, i) => (
            <li key={s.title}>
              <span aria-hidden="true" className="step-number">{i + 1}</span>
              <div><h3>{s.title}</h3><p>{s.text}</p></div>
            </li>
          ))}
        </ol>
      </Section>

      <Section id="que-pasa" title="Qué pasa después de reportar">
        <ol className="status-register">
          {JOURNEY.map((state) => (
            <li key={state.label}>
              <h3><span aria-hidden="true" style={{ backgroundColor: STATUS_COLORS[state.color] }} />{state.label}</h3>
              <p>{state.text}</p>
            </li>
          ))}
        </ol>
        <p className="mt-6 max-w-2xl text-lg">
          Los vecinos también pueden confirmar si el problema sigue ahí o si ya lo limpiaron. Si la basura vuelve, el lugar se
          reabre y queda registrado.
        </p>
      </Section>

      {/* Solo cuando hay algo que contar: unas cifras en cero no informan y desaniman. */}
      {figures && figures.some((f) => f.value > 0) && (
        <Section id="cifras" title="Lo que llevamos en el barrio" className="bg-white">
          <dl className="grid gap-6 min-[1100px]:grid-cols-3">
            {figures.map((f) => (
              <div key={f.code} className="border-l-4 border-brand-600 pl-4">
                <dt className="text-lg font-semibold">{FIGURE_TEXT[f.code]?.label ?? f.label}</dt>
                <dd className="order-first font-display text-5xl font-bold tracking-tight text-brand-800">{f.value}</dd>
                <dd className="text-base text-muted">{FIGURE_TEXT[f.code]?.definition ?? f.definition}</dd>
              </div>
            ))}
          </dl>
        </Section>
      )}

      <Section id="privacidad" title="Cómo cuidamos tus datos" className="bg-brand-50">
        <ul className="grid gap-6 min-[1100px]:grid-cols-3">
          {[
            ["shield", "Sin cuenta", "Para reportar no te pedimos nombre, correo ni teléfono."],
            ["pin", "Ubicación aproximada", "En el mapa público los lugares aparecen de forma aproximada, para proteger a los vecinos."],
            ["camera", "Fotos revisadas", "Una persona revisa cada foto antes de publicarla. También quitamos los datos de ubicación del archivo."],
          ].map(([icon, title, text]) => (
            <li key={title}>
              <Icon name={icon} className="h-8 w-8 text-brand-700" />
              <h3 className="mt-3 text-xl font-bold">{title}</h3>
              <p className="mt-1 text-lg text-muted">{text}</p>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="antes" title="Antes de empezar">
        <div className="grid gap-6 sm:grid-cols-2">
          <p className="flex gap-3 text-lg">
            <Icon name="phone" className="mt-0.5 h-7 w-7 text-brand-700" />
            <span>
              <strong>No es una línea de emergencias.</strong> Si hay peligro inmediato, llama a la línea <strong>123</strong>.
            </span>
          </p>
          <p className="flex gap-3 text-lg">
            <Icon name="check" className="mt-0.5 h-7 w-7 text-brand-700" />
            <span>
              <strong>Reportar no garantiza la limpieza</strong>, pero ayuda a que el problema se conozca, se priorice y se le haga
              seguimiento.
            </span>
          </p>
        </div>
        <div className="mt-10 grid gap-3 sm:max-w-md">
          <LinkButton to="/inicio" variant="primary">
            Entrar a EcoVision
          </LinkButton>
        </div>
      </Section>

      <footer className="border-t border-brand-100 py-8 text-sm text-muted">
        <div className="landing-frame space-y-1">
          <p>EcoVision Medellín es un proyecto ciudadano de código abierto (licencia Apache-2.0).</p>
          <p>Cartografía de © colaboradores de OpenStreetMap. Fotografía de portada adaptada en tamaño y encuadre bajo <a className="underline" href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>.</p>
          <p>Tipografía Work Sans (SIL OFL).</p>
        </div>
      </footer>
    </div>
  );
}
