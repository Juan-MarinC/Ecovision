import { type ButtonHTMLAttributes, type ReactNode, useEffect, useRef, useState } from "react";
import { navigate } from "../router";

/** Componentes accesibles base (UX §8): áreas táctiles ≥ 48 px, foco visible, texto claro. */

type Variant = "primary" | "secondary" | "ghost";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-brand-700 text-white hover:bg-brand-800 disabled:bg-gray-400",
  secondary: "bg-white text-brand-800 border-2 border-brand-700 hover:bg-brand-50 disabled:text-gray-500 disabled:border-gray-400",
  ghost: "text-brand-800 underline underline-offset-4 hover:bg-brand-50",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type="button"
      className={`min-h-12 w-full rounded-xl px-5 py-3 text-lg font-semibold ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

export function LinkButton({ to, variant = "secondary", children }: { to: string; variant?: Variant; children: ReactNode }) {
  return (
    <a
      href={to}
      onClick={(e) => {
        e.preventDefault();
        navigate(to);
      }}
      className={`flex min-h-12 w-full items-center justify-center rounded-xl px-5 py-3 text-center text-lg font-semibold ${VARIANTS[variant]}`}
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

/** Título de pantalla que recibe el foco al aparecer: quien usa lector de pantalla sabe dónde está. */
export function Heading({ children, step }: { children: ReactNode; step?: number }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => ref.current?.focus(), []);
  return (
    <div className="mb-4">
      {step && <p className="text-base font-semibold text-muted">Paso {step} de 4</p>}
      <h1 ref={ref} tabIndex={-1} className="text-2xl font-bold text-brand-800 outline-none sm:text-3xl">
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
    <div role="group" aria-label="Tamaño del texto" className="flex gap-1">
      {SIZES.map((s) => (
        <button
          key={s.key}
          type="button"
          aria-pressed={size === s.key}
          onClick={() => setSize(s.key)}
          className={`min-h-12 min-w-12 rounded-lg border-2 border-white px-2 font-bold ${size === s.key ? "bg-white text-brand-800" : "text-white"}`}
        >
          {/* El nombre accesible empieza por el texto visible (WCAG 2.5.3): "A+ texto grande". */}
          {s.label}
          <span className="sr-only"> {s.name.toLowerCase()}</span>
        </button>
      ))}
    </div>
  );
}

export function Layout({ children }: { children: ReactNode }) {
  return (
    <>
      <a href="#contenido" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-white focus:p-3">
        Ir al contenido
      </a>
      <header className="bg-brand-800 text-white">
        <div className="mx-auto flex max-w-xl items-center justify-between gap-2 px-4 py-2">
          <a
            href="/inicio"
            onClick={(e) => {
              e.preventDefault();
              navigate("/inicio");
            }}
            className="flex min-h-12 items-center gap-2 text-xl font-bold"
          >
            <img src="/icon.svg" alt="" className="h-9 w-9" />
            EcoVision
          </a>
          <TextSize />
        </div>
      </header>
      <main id="contenido" className="mx-auto max-w-xl px-4 py-6">
        {children}
      </main>
    </>
  );
}
