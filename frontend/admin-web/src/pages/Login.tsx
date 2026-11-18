import { type FormEvent, useState } from "react";
import { type ApiError, login, type Me } from "../api";
import { Alert, Button, Heading } from "../ui";

const INPUT = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";

export function Login({ onLogin }: { onLogin: (me: Me) => void }) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      onLogin(await login(String(form.get("email")), String(form.get("password"))));
    } catch (err) {
      setError((err as ApiError).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="mx-auto mt-16 max-w-sm rounded-xl bg-white p-6 shadow">
      <Heading>Panel de EcoVision</Heading>
      <form onSubmit={submit} className="space-y-4">
        <label className="block font-semibold">
          Correo
          <input name="email" type="email" autoComplete="username" required className={INPUT} />
        </label>
        <label className="block font-semibold">
          Contraseña
          <input name="password" type="password" autoComplete="current-password" required className={INPUT} />
        </label>
        {error && <Alert>{error}</Alert>}
        <Button type="submit" disabled={busy} className="w-full">
          {busy ? "Entrando…" : "Entrar"}
        </Button>
      </form>
    </main>
  );
}
