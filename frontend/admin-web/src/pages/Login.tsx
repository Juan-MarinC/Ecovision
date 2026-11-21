import { type FormEvent, useEffect, useRef, useState } from "react";
import { ApiError, login, type Me } from "../api";
import { Alert, Button, Heading } from "../ui";

const INPUT = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";

export function Login({ onLogin }: { onLogin: (me: Me) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Segundo paso: la contraseña ya fue correcta y la cuenta tiene TOTP (ADR-0008).
  const [needsCode, setNeedsCode] = useState(false);
  const codeInput = useRef<HTMLInputElement>(null);
  useEffect(() => {
    if (needsCode) codeInput.current?.focus();
  }, [needsCode]);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      onLogin(await login(String(form.get("email")), String(form.get("password")), needsCode ? String(form.get("totp")) : undefined));
    } catch (err) {
      const apiError = err as ApiError;
      if (apiError.code === "MFA_REQUIRED") setNeedsCode(true);
      else setError(apiError.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto mt-10 w-[calc(100%-2rem)] max-w-md border-t-4 border-brand-800 bg-white px-6 py-8 sm:mt-20 sm:px-10">
      <img src="/admin/icon.svg" alt="" width="46" height="46" className="mb-5" />
      <Heading>Panel de EcoVision</Heading>
      <form onSubmit={submit} className="space-y-4">
        <label className="block font-semibold">
          Correo
          <input name="email" type="email" autoComplete="username" required readOnly={needsCode} className={INPUT} />
        </label>
        <label className="block font-semibold">
          Contraseña
          <input name="password" type="password" autoComplete="current-password" required readOnly={needsCode} className={INPUT} />
        </label>
        {needsCode && (
          <label className="block font-semibold">
            Código de tu app de autenticación
            <input
              ref={codeInput}
              name="totp"
              inputMode="numeric"
              autoComplete="one-time-code"
              pattern="[0-9 ]{6,7}"
              maxLength={7}
              required
              aria-describedby="totp-ayuda"
              className={`${INPUT} font-mono text-xl tracking-widest`}
            />
          </label>
        )}
        {needsCode && (
          <p id="totp-ayuda" className="-mt-2 text-sm text-muted">
            Son 6 números y cambian cada 30 segundos.
          </p>
        )}
        {error && <Alert>{error}</Alert>}
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Entrando…" : needsCode ? "Verificar código" : "Entrar"}
        </Button>
      </form>
    </main>
  );
}
