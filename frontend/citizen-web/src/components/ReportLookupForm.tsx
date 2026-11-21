import { type FormEvent } from "react";
import { navigate } from "../router";

export function ReportLookupForm() {
  function lookup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = event.currentTarget.elements.namedItem("code") as HTMLInputElement;
    const code = input.value.trim().toUpperCase();
    if (code) navigate(`/r/${encodeURIComponent(code)}`);
    else input.focus();
  }

  return (
    <form onSubmit={lookup} aria-label="Consultar mi reporte" className="lookup-form">
      <h2 className="text-2xl text-brand-800">Seguimiento de reportes</h2>
      <p id="codigo-ayuda" className="mt-2 text-muted">Usa el código que recibiste al enviar tu reporte.</p>
      <label htmlFor="codigo" className="mt-5 mb-2 block text-sm font-semibold">Código del reporte</label>
      <div className="lookup-fields">
        <input id="codigo" name="code" aria-describedby="codigo-ayuda" placeholder="EV-7K3M9Q2A"
          required autoComplete="off" autoCapitalize="characters" spellCheck={false} />
        <button className="ev-control ev-secondary" type="submit">Consultar</button>
      </div>
    </form>
  );
}
