import { type AnchorHTMLAttributes, type ButtonHTMLAttributes, type ReactNode, useEffect, useRef, useState } from "react";
import { navigate } from "../router";

/** Componentes accesibles base (UX §8): áreas táctiles ≥ 48 px, foco visible, texto claro. */

type Variant = "primary" | "secondary" | "ghost";
export const LIFT = "motion-safe:transition-colors";
const VARIANTS: Record<Variant, string> = {
  primary: "ev-primary",
  secondary: "ev-secondary",
  ghost: "ev-ghost",
};

/** Sello (botón principal): la etiqueta va en una ventana de una línea para que pueda rodar una vez (index.css). */
export function Label({ variant, children }: { variant: Variant; children: ReactNode }) {
  return variant === "primary" ? <span className="ev-roll"><span>{children}</span></span> : <>{children}</>;
}

export function Button({
  variant = "primary",
  className = "",
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button type="button" className={`ev-control w-full ${VARIANTS[variant]} ${className}`} {...props}>
      <Label variant={variant}>{children}</Label>
    </button>
  );
}

/** Enlace interno: navega sin recargar, salvo si la persona abre en otra pestaña (Ctrl, Cmd, Mayús, Alt). */
export function Link({ to, className, children, ...rest }: { to: string; className?: string; children: ReactNode } & Omit<
  AnchorHTMLAttributes<HTMLAnchorElement>,
  "href"
>) {
  return (
    <a
      href={to}
      className={className}
      onClick={(e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        navigate(to);
      }}
      {...rest}
    >
      {children}
    </a>
  );
}

export function LinkButton({ to, variant = "secondary", wide = true, children }: { to: string; variant?: Variant; wide?: boolean; children: ReactNode }) {
  return (
    <Link to={to} className={`ev-control text-center ${wide ? "w-full" : ""} ${VARIANTS[variant]}`}>
      <Label variant={variant}>{children}</Label>
    </Link>
  );
}

/** Mensajes que el lector de pantalla anuncia: error (assertive) o información (polite). */
export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "warning"; children: ReactNode }) {
  const styles = {
    error: "border-st-confirmed",
    info: "border-st-cleanup",
    warning: "border-st-pending",
  }[kind];
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded border-l-8 bg-surface p-4 text-lg text-ink ${styles}`}>
      {children}
    </div>
  );
}

const STEP_NAMES = ["Qué es", "Foto", "Lugar", "Enviar"];

/** Título de pantalla que recibe el foco al aparecer: quien usa lector de pantalla sabe dónde está. */
export function Heading({ children, step, lead }: { children: ReactNode; step?: number; lead?: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => ref.current?.focus({ preventScroll: true }), []); // entra animado: sin preventScroll el navegador haría scroll
  return (
    <div className="mb-6">
      {step && (
        <>
          {/* Progreso visual; el texto «Paso N de 4» es lo que se anuncia. */}
          <ol aria-hidden="true" className="steps-bar">
            {STEP_NAMES.map((name, i) => (
              <li key={name} className={i < step ? "done" : ""}>{name}</li>
            ))}
          </ol>
          <p className="font-semibold text-muted">Paso {step} de 4</p>
        </>
      )}
      <h1 ref={ref} tabIndex={-1} className={`${step ? "question-title" : "page-title"} ev-settle outline-none`}>
        {children}
      </h1>
      {lead && <p className="lead mt-3">{lead}</p>}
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
          // Medidas en px (no rem): la franja no debe crecer al agrandar el texto.
          className="text-[16px] leading-none"
        >
          {/* El nombre accesible empieza por el texto visible (WCAG 2.5.3): "A+ texto grande". */}
          {s.label}
          <span className="sr-only"> {s.name.toLowerCase()}</span>
        </button>
      ))}
    </div>
  );
}

const NAV = [
  ["/mapa", "Mapa del barrio"],
  ["/ayudar", "Ayudar"],
  ["/consultar", "Mi reporte"],
] as const;

function SiteNav({ path }: { path: string }) {
  return (
    <nav aria-label="Secciones del portal" className="site-nav">
      {NAV.map(([to, label]) => (
        <Link key={to} to={to} aria-current={path === to ? "page" : undefined}>
          {label}
        </Link>
      ))}
    </nav>
  );
}

/** Estructura común (UX §15): franja útil, cabecera con «Reportar» siempre a mano, contenido y pie. */
export function Layout({ children, path }: { children: ReactNode; path: string }) {
  return (
    <>
      <a href="#contenido" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-page focus:p-3">
        Ir al contenido
      </a>
      <div className="utility">
        <div className="frame">
          <span>¿Hay peligro? Llama al <strong>123</strong>.</span>
          <TextSize />
        </div>
      </div>
      <header className="masthead">
        <div className="frame masthead-row">
          <Link to="/" className="wordmark">
            <img src="/icon.svg" alt="" width="32" height="32" />
            EcoVision <small>Tejelo</small>
          </Link>
          <SiteNav path={path} />
          {path !== "/reportar" && (
            <Link to="/reportar" className="ev-control ev-primary header-cta">
              <Label variant="primary">Reportar</Label>
            </Link>
          )}
        </div>
        {/* En móvil la navegación va en su propia fila (con display:none una de las dos sale del árbol accesible). */}
        <div className="nav-row">
          <div className="frame"><SiteNav path={path} /></div>
        </div>
      </header>
      <main id="contenido" className={path === "/" ? "" : path === "/mapa" ? "frame map-page" : "page"}>
        {children}
      </main>
      <footer className="site-footer">
        <div className="frame grid gap-6 md:grid-cols-[1.2fr_1fr]">
          <div className="space-y-2">
            <p className="wordmark">EcoVision</p>
            <p className="max-w-[46ch]">
              Un proyecto ciudadano de código abierto para que los vecinos de Tejelo cuenten dónde hay basura y sigan cómo
              se atiende. No es una línea de emergencias: si hay peligro, llama al 123.
            </p>
          </div>
          <div className="space-y-2 text-sm">
            <p>Cartografía © colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>.</p>
            <p>
              Foto de Castilla: José David Román Ramírez,{" "}
              <a href="https://creativecommons.org/licenses/by/3.0/">CC BY 3.0</a>, recortada y comprimida.
            </p>
            <p>Tipografía Work Sans (SIL OFL). Código bajo licencia Apache-2.0.</p>
          </div>
        </div>
      </footer>
    </>
  );
}
