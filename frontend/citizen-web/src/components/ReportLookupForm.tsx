import { type FormEvent } from "react";
import { navigate } from "../router";
import { Label } from "./ui";

/** Consulta por código: el código lo recibe quien reporta al enviar (no hay cuenta). */
export function ReportLookupForm({ title = "¿Ya reportaste? Mira cómo va", level = 2 }: { title?: string; level?: 1 | 2 }) {
  function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem("code") as HTMLInputElement;
    const code = input.value.trim().toUpperCase();
    if (code) navigate(`/r/${encodeURIComponent(code)}`);
    else input.focus();
  }
  const Title = level === 1 ? "h1" : "h2";
  return (
    <form onSubmit={lookup} aria-labelledby="consulta-titulo" className="lookup-form">
      <Title id="consulta-titulo" className={level === 1 ? "page-title" : "text-3xl"}>{title}</Title>
      <p id="codigo-ayuda" className="mt-2 text-muted">Escribe el código que te dimos al enviar el reporte. Empieza por EV.</p>
      <label htmlFor="codigo" className="mt-5 mb-2 block font-semibold">Código del reporte</label>
      <div className="lookup-fields">
        <input id="codigo" name="code" className="field" aria-describedby="codigo-ayuda" placeholder="EV-7K3M9Q2A"
          required autoComplete="off" autoCapitalize="characters" spellCheck={false} />
        <button className="ev-control ev-primary" type="submit"><Label variant="primary">Consultar</Label></button>
      </div>
    </form>
  );
}
