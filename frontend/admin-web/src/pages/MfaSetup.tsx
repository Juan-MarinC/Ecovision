import { type FormEvent, useState } from "react";
import { type ApiError, confirmMfa, startMfa } from "../api";
import { Alert, Button, Heading } from "../ui";

const INPUT = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3 font-mono text-xl tracking-widest";

/** Alta obligatoria del segundo factor para ADMIN (ADR-0008). La clave solo se muestra aquí:
 * no se guarda en el navegador. */
export function MfaSetup({ email, onDone, onLogout }: { email: string; onDone: () => void; onLogout: () => void }) {
  const [setup, setSetup] = useState<{ manual_key: string; otpauth_uri: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const generate = async () => {
    setBusy(true);
    setError(null);
    try {
      setSetup(await startMfa());
    } catch (e) {
      setError((e as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  const confirm = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await confirmMfa(String(new FormData(e.currentTarget).get("code")));
      onDone();
    } catch (err) {
      setError((err as ApiError).message);
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto mt-12 max-w-lg space-y-4 rounded-xl bg-white p-6 shadow">
      <Heading>Protege tu cuenta con un segundo factor</Heading>
      <p>
        Las cuentas de administración ({email}) necesitan un código temporal además de la contraseña. Usa una app de
        autenticación como Aegis, Google Authenticator o Microsoft Authenticator.
      </p>
      {!setup ? (
        <Button onClick={generate} disabled={busy}>
          Empezar
        </Button>
      ) : (
        <>
          <ol className="list-decimal space-y-3 pl-6">
            <li>
              En la app, elige <strong>«Introducir una clave de configuración»</strong> y escribe esta clave (tipo «basada en
              tiempo»):
              <p className="mt-2 select-all rounded-lg bg-gray-100 p-3 text-center font-mono text-lg" aria-label="Clave de configuración">
                {setup.manual_key}
              </p>
              <a href={setup.otpauth_uri} className="mt-1 inline-block font-semibold text-brand-800 underline underline-offset-4">
                O ábrela directamente si estás en el teléfono
              </a>
            </li>
            <li>Escribe el código de 6 números que muestra la app para confirmar.</li>
          </ol>
          <form onSubmit={confirm} className="space-y-3">
            <label className="block font-semibold">
              Código de la app
              <input name="code" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9 ]{6,7}" maxLength={7} required className={INPUT} />
            </label>
            <Button type="submit" disabled={busy}>
              Activar segundo factor
            </Button>
          </form>
        </>
      )}
      {error && <Alert>{error}</Alert>}
      <p className="text-sm text-muted">Si pierdes el teléfono, quien opera el servidor puede restablecerlo con el comando reset-mfa.</p>
      <Button variant="secondary" onClick={onLogout}>
        Salir
      </Button>
    </main>
  );
}
