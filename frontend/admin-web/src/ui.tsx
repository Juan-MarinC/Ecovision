import { type ButtonHTMLAttributes, type ReactNode, useEffect, useRef } from "react";
import { navigate } from "./router";

/** Componentes base accesibles del panel: foco visible, objetivos ≥ 44 px, texto claro. */

type Variant = "primary" | "secondary" | "danger";
const VARIANTS: Record<Variant, string> = {
  primary: "bg-brand-700 text-white hover:bg-brand-800 disabled:bg-gray-400",
  secondary: "bg-white text-brand-800 border border-brand-600 hover:bg-brand-50 disabled:text-gray-500 disabled:border-gray-400",
  danger: "bg-white text-red-800 border-2 border-red-700 hover:bg-red-50 disabled:text-gray-500 disabled:border-gray-400",
};

export function Button({ variant = "primary", className = "", ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return <button type="button" className={`min-h-11 cursor-pointer rounded-md px-4 py-2 font-semibold transition-colors disabled:cursor-not-allowed ${VARIANTS[variant]} ${className}`} {...props} />;
}

export function Link({ to, children, className = "" }: { to: string; children: ReactNode; className?: string }) {
  return (
    <a
      href={`/admin${to}`}
      onClick={(e) => {
        if (e.ctrlKey || e.metaKey || e.shiftKey) return; // abrir en otra pestaña sigue funcionando
        e.preventDefault();
        navigate(to);
      }}
      className={`font-semibold text-brand-800 underline underline-offset-4 ${className}`}
    >
      {children}
    </a>
  );
}

export function Alert({ kind = "error", children }: { kind?: "error" | "info" | "warning"; children: ReactNode }) {
  const styles = {
    error: "border-red-700 bg-red-50 text-red-900",
    info: "border-blue-700 bg-blue-50 text-blue-900",
    warning: "border-amber-700 bg-amber-50 text-amber-950",
  }[kind];
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-lg border-l-8 p-3 ${styles}`}>
      {children}
    </div>
  );
}

/** Título que recibe el foco al cambiar de pantalla (lectores de pantalla). */
export function Heading({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => ref.current?.focus(), []);
  return (
    <h1 ref={ref} tabIndex={-1} className="mb-4 text-2xl font-bold text-brand-800 outline-none">
      {children}
    </h1>
  );
}

/** Clases de los campos de formulario del panel (texto, selección, área). */
export const FIELD = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";

/** Bloque blanco con título: agrupa una parte de una ficha. */
export function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section aria-label={title} className="space-y-3 rounded-xl bg-white p-4 shadow">
      <h2 className="text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

export const DATE_TIME = new Intl.DateTimeFormat("es-CO", { dateStyle: "medium", timeStyle: "short" });

/** Nombres en español de los estados internos (el panel sí los muestra). */
export const REPORT_STATUS: Record<string, string> = {
  RECEIVED: "Recibido",
  UNDER_REVIEW: "En revisión",
  NEEDS_INFO: "Esperando información",
  ACCEPTED: "Aceptado",
  REJECTED: "Rechazado",
  DUPLICATE: "Duplicado",
};

export const POINT_STATUS: Record<string, string> = {
  CONFIRMED: "Problema confirmado",
  IN_INTERVENTION: "En limpieza",
  CLEANUP_PENDING_VERIFICATION: "Limpieza por verificar",
  RESOLVED: "Limpieza verificada",
};
