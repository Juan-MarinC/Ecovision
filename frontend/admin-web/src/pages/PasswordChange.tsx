import { type FormEvent, useState } from "react";
import { type ApiError, changePassword } from "../api";
import { Alert, Button, Heading } from "../ui";

const INPUT = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";

/** Cambiar la contraseña (ADR-0008). Obligatorio al entrar con una temporal (`forced`); también
 * desde «Mi cuenta». Al cambiarla se cierran las demás sesiones. */
export function PasswordChange({ forced = false, onDone, onLogout }: { forced?: boolean; onDone: () => void; onLogout?: () => void }) {
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const next = String(form.get("new"));
    if (next !== String(form.get("repeat"))) return setError("Las dos contraseñas nuevas no coinciden.");
    setBusy(true);
    setError(null);
    try {
      await changePassword(String(form.get("current")), next);
      setDone(true);
      onDone();
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className={forced ? "mx-auto mt-12 max-w-lg space-y-4 rounded-xl bg-white p-6 shadow" : "max-w-lg space-y-4"}>
      <Heading>{forced ? "Elige tu contraseña" : "Cambiar contraseña"}</Heading>
      <p>
        {forced
          ? "Entraste con una contraseña temporal. Cámbiala por una tuya para usar el panel."
          : "Al cambiarla se cierran tus otras sesiones abiertas."}{" "}
        Usa al menos 12 caracteres; una frase de varias palabras es fácil de recordar y difícil de adivinar.
      </p>
      {error && <Alert>{error}</Alert>}
      {done && !forced && <Alert kind="info">Listo: tu contraseña cambió.</Alert>}
      <form onSubmit={submit} className="space-y-3">
        <label className="block font-semibold">
          {forced ? "Contraseña temporal" : "Contraseña actual"}
          <input name="current" type="password" required autoComplete="current-password" maxLength={128} className={INPUT} />
        </label>
        <label className="block font-semibold">
          Contraseña nueva
          <input name="new" type="password" required minLength={12} maxLength={128} autoComplete="new-password" className={INPUT} />
        </label>
        <label className="block font-semibold">
          Repite la contraseña nueva
          <input name="repeat" type="password" required minLength={12} maxLength={128} autoComplete="new-password" className={INPUT} />
        </label>
        <div className="flex flex-wrap gap-2">
          <Button type="submit" disabled={busy}>
            Guardar contraseña
          </Button>
          {onLogout && (
            <Button variant="secondary" onClick={onLogout}>
              Salir
            </Button>
          )}
        </div>
      </form>
    </section>
  );
}
