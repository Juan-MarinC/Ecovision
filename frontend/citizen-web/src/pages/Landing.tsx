import { type CSSProperties, useEffect, useRef, useState } from "react";
import { getSummary, type Indicator } from "../api";
import { Chapters } from "../components/Chapters";
import { DissolveSection } from "../components/DissolveSection";
import { HeroTrail } from "../components/HeroTrail";
import { Icon } from "../components/icons";
import { ReportLookupForm } from "../components/ReportLookupForm";
import { Link, LinkButton } from "../components/ui";

/** Portada (UX_UI_DESIGN §15): titular de periódico de barrio, el barrio real como protagonista y el servicio a
 * un toque. El único momento de movimiento no pedido es la disolución hacia la foto, ligada al scroll. */

const STEPS = [
  { title: "Toma una foto", text: "De la basura, los escombros o los muebles que dejaron en la calle." },
  { title: "Marca el lugar", text: "Con tu ubicación o tocando el mapa. No te pedimos nombre ni correo." },
  { title: "Guarda tu código", text: "Con él ves en qué va tu reporte, desde la revisión hasta la limpieza." },
];

const JOURNEY = [
  { label: "Pendiente de verificación", color: "yellow", text: "Recibimos tu reporte. Una persona del equipo revisa la foto y el lugar." },
  { label: "Problema confirmado", color: "red", text: "El problema es real. Queda en el mapa para que alguien lo atienda." },
  { label: "En limpieza", color: "blue", text: "Una organización o un grupo del barrio está limpiando el lugar." },
  { label: "Limpieza por verificar", color: "blue", text: "Nos avisaron que ya limpiaron. El equipo revisa cómo quedó." },
  { label: "Limpieza verificada", color: "green", text: "Comprobamos con fotos que el lugar quedó limpio." },
];

// Lenguaje ciudadano (Q-1): "lugares", nunca "puntos críticos".
// El barrido del titular se ve una vez por carga de la página, no cada vez que se vuelve a la portada.
let heroPlayed = false;
const HERO_LINES = ["Si ves basura", "en la calle,", "cuéntaselo"];

const FIGURE_TEXT: Record<string, { label: string; definition: string }> = {
  ACTIVE_CRITICAL_POINTS: { label: "lugares con el problema activo", definition: "Confirmados y aún sin limpieza verificada." },
  RECOVERED_PLACES: { label: "lugares recuperados", definition: "Con la limpieza verificada en los últimos 30 días." },
  REPORTS_LAST_7_DAYS: { label: "reportes esta semana", definition: "Enviados por vecinos en los últimos 7 días." },
};

export function Landing() {
  const [figures, setFigures] = useState<Indicator[] | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const [play] = useState(() => !heroPlayed);
  useEffect(() => {
    heroPlayed = true;
    title.current?.focus({ preventScroll: true }); // el título entra animado desde abajo: sin esto, el navegador hace scroll hasta él
    getSummary()
      .then((s) => setFigures(s.indicators))
      .catch(() => setFigures(null));
  }, []);
  // Solo cifras reales y distintas de cero: unas cifras en cero no informan y desaniman.
  const shown = figures?.filter((f) => f.value > 0) ?? [];

  return (
    <div>
      <section className={`hero frame${play ? " hero-play" : ""}`} aria-labelledby="titular">
        <div className="hero-grid">
          <div>
            {/* Una línea por bloque del barrido (MANIFESTO); los espacios mantienen el nombre accesible intacto. */}
            <h1 id="titular" ref={title} tabIndex={-1} className="hero-title outline-none">
              {HERO_LINES.map((line, i) => (
                <span key={line} className="ln" style={{ "--i": i } as CSSProperties}>
                  <span className="t">{line}</span>{" "}
                </span>
              ))}
              <span className="ln" style={{ "--i": HERO_LINES.length } as CSSProperties}>
                <span className="t">al <span className="enf">barrio.</span></span>
              </span>
            </h1>
            <p className="lead mt-6">
              Toma una foto, marca el lugar y sigue cómo se atiende. Sin crear cuenta y en menos de un minuto.
            </p>
            <div className="hero-actions">
              <LinkButton to="/reportar" variant="primary" wide={false}><Icon name="camera" />Reportar basura</LinkButton>
              <LinkButton to="/mapa" wide={false}>Ver el mapa del barrio</LinkButton>
            </div>
          </div>
          <aside className="hero-side" aria-labelledby="hoy">
            {shown.length > 0 ? (
              <>
                <h2 id="hoy">Tejelo hoy</h2>
                <dl className="figure-list">
                  {shown.map((f) => (
                    <div key={f.code}>
                      <dt className="font-semibold">{FIGURE_TEXT[f.code]?.label ?? f.label}</dt>
                      <dd className="num">{f.value}</dd>
                      <dd className="note">{FIGURE_TEXT[f.code]?.definition ?? f.definition}</dd>
                    </div>
                  ))}
                </dl>
              </>
            ) : (
              <>
                <h2 id="hoy">Dónde funciona</h2>
                <p className="mt-2 text-muted">
                  Por ahora recibimos reportes en el barrio Tejelo, comuna 5 (Castilla), en Medellín. Es un piloto: si
                  funciona, llegará a más barrios.
                </p>
              </>
            )}
          </aside>
        </div>
        <HeroTrail />
      </section>

      {/* El barrio real como protagonista: el papel se abre con el scroll y deja ver la calle (MOTION_RESEARCH §7). */}
      <section aria-labelledby="barrio">
        <DissolveSection
          paper={
            <>
              <h2 id="barrio" className="dissolve-title">El barrio se cuida entre vecinos.</h2>
              <p className="dissolve-text">Cada reporte ayuda a que un problema se conozca, se atienda y no vuelva.</p>
            </>
          }
          photo={
            <img src="/photos/castilla-calle-960.webp"
              srcSet="/photos/castilla-calle-960.webp 960w, /photos/castilla-calle-1280.webp 1280w"
              sizes="100vw" alt="Calle de Castilla con vista hacia las laderas de Medellín" />
          }
          caption={
            <>
              <span>Castilla, Medellín</span>
              <a href="https://commons.wikimedia.org/wiki/File:CASTILLA,_MEDELLIN_-_panoramio.jpg">Foto de José David Román Ramírez</a>
            </>
          }
        />
      </section>

      <section className="section frame" aria-labelledby="como-funciona">
        <h2 id="como-funciona" className="section-title">Reportar toma un minuto</h2>
        <ol className="steps">
          {STEPS.map((s, i) => (
            <li key={s.title}>
              <span aria-hidden="true" className="step-num">{i + 1}</span>
              <div><h3>{s.title}</h3><p>{s.text}</p></div>
            </li>
          ))}
        </ol>
      </section>

      <section className="section bg-surface" aria-labelledby="despues">
        <div className="frame">
          <h2 id="despues" className="section-title">¿Y después qué pasa?</h2>
          <p className="lead mt-4">Cada lugar del mapa pasa por estos estados. El color y el nombre te dicen en qué va.</p>
          <Chapters items={JOURNEY} label="Estados de un lugar, del reporte a la limpieza" />
          <p className="mt-6 max-w-[60ch] text-muted">
            Los vecinos pueden confirmar si el problema sigue ahí o si ya lo limpiaron. Si la basura vuelve, el lugar se
            reabre y queda registrado.
          </p>
        </div>
      </section>

      <section className="section frame" aria-label="Consulta y privacidad">
        <div className="split">
          <div id="consulta"><ReportLookupForm /></div>
          <div aria-labelledby="datos" role="region">
            <h2 id="datos" className="text-3xl">Tus datos, cuidados</h2>
            <ul className="mt-5 space-y-5">
              {[
                ["shield", "Sin cuenta", "Para reportar no te pedimos nombre, correo ni teléfono."],
                ["pin", "Ubicación aproximada", "En el mapa público los lugares aparecen cerca de donde están, no en la puerta de una casa."],
                ["camera", "Fotos revisadas", "Una persona revisa cada foto antes de publicarla. Quitamos la ubicación guardada en el archivo."],
              ].map(([icon, t, text]) => (
                <li key={t} className="grid grid-cols-[auto_1fr] gap-3">
                  <Icon name={icon} className="mt-0.5 h-7 w-7 text-accent" />
                  <div><h3 className="text-xl">{t}</h3><p className="mt-1 text-muted">{text}</p></div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section className="section bg-surface" aria-labelledby="todo">
        <div className="frame grid gap-6 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <h2 id="todo" className="section-title">Hay más formas de ayudar</h2>
            <p className="lead mt-4">
              Confirma si un lugar sigue sucio, mira el mapa o consulta un reporte. Reportar no garantiza la limpieza, pero
              hace que el problema se vea y se le haga seguimiento.
            </p>
          </div>
          <Link to="/inicio" className="ev-control ev-secondary justify-self-start">Ver todo lo que puedes hacer</Link>
        </div>
      </section>
    </div>
  );
}
