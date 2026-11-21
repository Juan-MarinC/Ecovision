import { type ButtonHTMLAttributes, type ReactNode, useEffect, useRef, useState } from "react";
import { navigate } from "../router";

/** Componentes accesibles base (UX §8): áreas táctiles ≥ 48 px, foco visible, texto claro. */

type Variant = "primary" | "secondary" | "ghost";
export const LIFT = "motion-safe:transition-colors";
const VARIANTS: Record<Variant, string> = {
  primary: "ev-primary",
  secondary: "ev-secondary",
  ghost: "ev-ghost",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`ev-control w-full ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

export function LinkButton({ to, variant = "secondary", children }: { to: string; variant?: Variant; children: ReactNode }) {
  return (
    <a
      href={to}
      onClick={(e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        navigate(to);
      }}
      className={`ev-control w-full text-center ${VARIANTS[variant]}`}
    >
      {children}
    </a>
  );
}

/** Mensajes que el lector de pantalla anuncia: error (assertive) o información (polite). */
export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "warning"; children: ReactNode }) {
  const styles = {
    error: "border-red-700 bg-red-50 text-red-900",
    info: "border-blue-700 bg-blue-50 text-blue-900",
    warning: "border-amber-700 bg-amber-50 text-amber-950",
  }[kind];
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-xl border-l-8 p-4 text-lg ${styles}`}>
      {children}
    </div>
  );
}

const STEP_NAMES = ["Qué es", "Foto", "Lugar", "Enviar"];

/** Título de pantalla que recibe el foco al aparecer: quien usa lector de pantalla sabe dónde está. */
export function Heading({ children, step }: { children: ReactNode; step?: number }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => ref.current?.focus(), []);
  return (
    <div className="mb-4">
      {step && (
        <>
          {/* Progreso visual; el texto «Paso N de 4» es lo que se anuncia. */}
          <ol aria-hidden="true" className="mb-3 grid grid-cols-4 gap-2 py-2">
            {STEP_NAMES.map((name, i) => (
              <li key={name} className={`text-sm font-semibold ${i < step ? "text-brand-700" : "text-muted"}`}>
                <span className={`mb-2 block h-1 ${i < step ? "bg-brand-700" : "bg-brand-100"}`} />
                {name}
              </li>
            ))}
          </ol>
          <p className="text-base font-semibold text-muted">Paso {step} de 4</p>
        </>
      )}
      <h1 ref={ref} tabIndex={-1} className="text-3xl leading-[1.08] text-balance text-brand-800 outline-none sm:text-4xl">
        {children}
      </h1>
    </div>
  );
}

const SIZES = [
  { key: "", label: "A", name: "Texto normal" },
  { key: "lg", label: "A+", name: "Texto grande" },
  { key: "xl", label: "A++", name: "Texto muy grande" },
] as const;

/** Opción para aumentar el tamaño de la letra (UX §8), recordada en el dispositivo. */
export function TextSize() {
  const [size, setSize] = useState(() => localStorage.getItem("ev-text") ?? "");
  useEffect(() => {
    if (size) document.documentElement.dataset.text = size;
    else delete document.documentElement.dataset.text;
    localStorage.setItem("ev-text", size);
  }, [size]);
  return (
    <div role="group" aria-label="Tamaño del texto" className="type-controls">
      {SIZES.map((s) => (
        <button
          key={s.key}
          type="button"
          aria-pressed={size === s.key}
          onClick={() => setSize(s.key)}
          // 48 px fijos (no rem): con la raíz a 18 px, min-w-12 medía 54 px y partía el header en dos filas.
          className="size-[48px] shrink-0 text-[16px] leading-none font-semibold"
        >
          {/* El nombre accesible empieza por el texto visible (WCAG 2.5.3): "A+ texto grande". */}
          {s.label}
          <span className="sr-only"> {s.name.toLowerCase()}</span>
        </button>
      ))}
    </div>
  );
}

/** La portada y el mapa aprovechan el escritorio. Los formularios conservan una columna de lectura. */
export function Layout({ children, path }: { children: ReactNode; path: string }) {
  return (
    <>
      <a href="#contenido" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-white focus:p-3">
        Ir al contenido
      </a>
      <header className="service-header">
        <div className="landing-frame flex items-center justify-between gap-3">
          <a href="/" className="service-wordmark">
            <img src="/icon.svg" alt="" width="32" height="32" />
            <span>EcoVision</span>
          </a>
          <nav aria-label="Secciones del portal" className="service-navigation">
            {[[ "/", "Portada" ], ["/inicio", "Servicios"], ["/mapa", "Mapa"], ["/ayudar", "Comunidad"]].map(([to, label]) =>
              <a key={to} href={to} aria-current={path === to ? "page" : undefined}>{label}</a>
            )}
          </nav>
          <TextSize />
        </div>
      </header>
      <main id="contenido" className={path === "/" ? "" : path === "/mapa" ? "landing-frame map-workspace" : "service-page"}>
        {children}
      </main>
    </>
  );
}
