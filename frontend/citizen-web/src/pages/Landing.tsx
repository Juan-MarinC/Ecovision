import { type ReactNode, useEffect, useState } from "react";
import { getSummary, type Indicator } from "../api";
import { StatusBadge } from "../components/community";
import { Heading, LinkButton } from "../components/ui";

/** Presentación pública (raíz del sitio): qué es EcoVision, cómo funciona y qué pasa con un
 * reporte. La app en sí empieza en /inicio, que es también donde abre la PWA instalada. */

const STEPS = [
  { icon: "📷", title: "Toma una foto", text: "De la basura acumulada, los escombros o los muebles abandonados en la calle." },
  { icon: "📍", title: "Marca el lugar", text: "Con tu ubicación o tocando el mapa. No necesitas crear una cuenta." },
  { icon: "🔎", title: "Sigue el proceso", text: "Recibes un código para ver cómo avanza, desde la revisión hasta la limpieza." },
];

const JOURNEY = [
  { status: { code: "PENDING_VERIFICATION", label: "Pendiente de verificación", color: "yellow" }, text: "Recibimos tu reporte. Un equipo revisa la foto y el lugar." },
  { status: { code: "CONFIRMED", label: "Problema confirmado", color: "red" }, text: "El problema es real y queda en el mapa para que se atienda." },
  { status: { code: "IN_CLEANUP", label: "En limpieza", color: "blue" }, text: "Una organización o grupo del barrio está limpiando el lugar." },
  { status: { code: "RESOLVED", label: "Limpieza verificada", color: "green" }, text: "Comprobamos con fotos que el lugar quedó limpio." },
];

// Lenguaje ciudadano (Q-1): "lugares", nunca "puntos críticos". Las definiciones técnicas
// completas siguen en el panel del personal.
const FIGURE_TEXT: Record<string, { label: string; definition: string }> = {
  ACTIVE_CRITICAL_POINTS: { label: "Lugares con el problema activo", definition: "Confirmados y aún sin limpieza verificada." },
  RECOVERED_PLACES: { label: "Lugares recuperados", definition: "Con la limpieza verificada en los últimos 30 días." },
  REPORTS_LAST_7_DAYS: { label: "Reportes de la semana", definition: "Enviados por vecinos en los últimos 7 días." },
};

function Section({ title, children, tone = "plain" }: { title: string; children: ReactNode; tone?: "plain" | "soft" }) {
  return (
    <section aria-label={title} className={tone === "soft" ? "-mx-4 space-y-4 bg-brand-50 px-4 py-8" : "space-y-4 py-2"}>
      <h2 className="text-2xl font-bold text-brand-800">{title}</h2>
      {children}
    </section>
  );
}

export function Landing() {
  const [figures, setFigures] = useState<Indicator[] | null>(null);
  useEffect(() => {
    getSummary()
      .then((s) => setFigures(s.indicators))
      .catch(() => setFigures(null));
  }, []);

  return (
    <div className="space-y-10">
      <header className="-mx-4 -mt-6 bg-gradient-to-b from-brand-800 to-brand-700 px-4 pb-10 pt-8 text-white">
        <p className="inline-block rounded-full bg-white/15 px-3 py-1 text-base font-semibold">
          Piloto en el barrio Tejelo · Comuna 5, Castilla · Medellín
        </p>
        <div className="mt-5 [&_h1]:text-white">
          <Heading>Recuperemos nuestras calles, entre todos</Heading>
        </div>
        <p className="text-lg leading-relaxed text-brand-50">
          EcoVision es una plataforma ciudadana para avisar dónde hay basura en el espacio público, ver cómo se atiende cada
          caso y ayudar a que los lugares recuperados sigan limpios.
        </p>
        <div className="mt-6 space-y-3">
          <LinkButton to="/inicio" variant="secondary">
            Entrar a EcoVision
          </LinkButton>
          <a
            href="#como-funciona"
            className="flex min-h-12 items-center justify-center rounded-xl px-5 py-3 text-lg font-semibold text-white underline underline-offset-4"
          >
            Cómo funciona
          </a>
        </div>
      </header>

      <Section title="Cómo funciona">
        <ol id="como-funciona" className="space-y-3">
          {STEPS.map((s, i) => (
            <li key={s.title} className="flex gap-4 rounded-xl border-2 border-gray-200 p-4">
              <span aria-hidden="true" className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-100 text-2xl">
                {s.icon}
              </span>
              <div>
                <p className="text-lg font-bold">
                  {i + 1}. {s.title}
                </p>
                <p className="text-lg text-muted">{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
        <p className="text-lg">Todo el recorrido toma menos de un minuto.</p>
      </Section>

      <Section title="Qué pasa con tu reporte" tone="soft">
        <p className="text-lg">Cada lugar tiene un estado con color y nombre, para que cualquiera sepa en qué va:</p>
        <ol className="space-y-4">
          {JOURNEY.map((j) => (
            <li key={j.status.code} className="rounded-xl bg-white p-4 shadow-sm">
              <StatusBadge status={j.status} />
              <p className="mt-1 text-lg text-muted">{j.text}</p>
            </li>
          ))}
        </ol>
        <p className="text-lg">
          Los vecinos también pueden confirmar si un problema sigue ahí o si ya lo limpiaron. Si la basura vuelve, el lugar se
          reabre y queda registrado.
        </p>
      </Section>

      {/* Solo cuando hay algo que contar: unas cifras en cero no informan y desaniman. */}
      {figures && figures.some((f) => f.value > 0) && (
        <Section title="Hasta hoy">
          <ul className="grid gap-3 sm:grid-cols-3">
            {figures.map((f) => (
              <li key={f.code} className="rounded-xl border-2 border-gray-200 p-4">
                <p className="text-4xl font-bold text-brand-800">{f.value}</p>
                <p className="text-lg font-semibold">{FIGURE_TEXT[f.code]?.label ?? f.label}</p>
                <p className="text-base text-muted">{FIGURE_TEXT[f.code]?.definition ?? f.definition}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}

      <Section title="Tu privacidad importa">
        <ul className="space-y-3 text-lg">
          <li>
            <strong>Sin cuenta ni datos personales.</strong> Para reportar no te pedimos nombre, correo ni teléfono.
          </li>
          <li>
            <strong>Ubicación aproximada.</strong> En el mapa público los lugares aparecen con una ubicación aproximada para
            proteger a los vecinos y sus viviendas.
          </li>
          <li>
            <strong>Fotos revisadas.</strong> Ninguna foto se publica sin que una persona la revise antes; quitamos los datos
            ocultos que traen las fotos, como la ubicación del teléfono.
          </li>
        </ul>
      </Section>

      <Section title="Antes de empezar" tone="soft">
        <ul className="space-y-3 text-lg">
          <li>
            <strong>No es una línea de emergencias.</strong> Si hay peligro inmediato, llama a la línea <strong>123</strong>.
          </li>
          <li>
            <strong>Reportar no garantiza la limpieza</strong>, pero ayuda a que el problema se conozca, se priorice y se le haga
            seguimiento.
          </li>
        </ul>
      </Section>

      <div className="space-y-3">
        <LinkButton to="/inicio" variant="primary">
          Entrar a EcoVision
        </LinkButton>
        <LinkButton to="/reportar">Reportar basura ahora</LinkButton>
      </div>

      <footer className="border-t-2 border-gray-200 pt-6 text-base text-muted">
        <p>EcoVision Medellín es un proyecto ciudadano de código abierto (licencia Apache-2.0).</p>
        <p>Mapa: © colaboradores de OpenStreetMap.</p>
      </footer>
    </div>
  );
}
