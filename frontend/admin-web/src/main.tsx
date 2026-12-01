import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { type Me, logout, me, setSessionLostHandler } from "./api";
import "./index.css";
import { Dashboard } from "./pages/Dashboard";
import { Login } from "./pages/Login";
import { MfaSetup } from "./pages/MfaSetup";
import { PasswordChange } from "./pages/PasswordChange";
import { PointDetail } from "./pages/PointDetail";
import { Points } from "./pages/Points";
import { ReportDetail } from "./pages/ReportDetail";
import { Reports } from "./pages/Reports";
import { Staff } from "./pages/Staff";
import { navigate, usePath } from "./router";
import { Button, Link } from "./ui";

function App() {
  const path = usePath();
  const [user, setUser] = useState<Me | null | undefined>(undefined);
  useEffect(() => {
    setSessionLostHandler(() => setUser(null));
    me()
      .then(setUser)
      .catch(() => setUser(null));
  }, []);

  if (user === undefined) return <p role="status" className="p-6">Cargando…</p>;
  if (user === null)
    return (
      <Login
        onLogin={(u) => {
          setUser(u);
          navigate(path);
        }}
      />
    );
  // Primero la contraseña temporal (quien entra por primera vez) y luego el segundo factor.
  if (user.password_change_required)
    return <PasswordChange forced onDone={() => me().then(setUser)} onLogout={() => logout().finally(() => setUser(null))} />;
  if (user.mfa_required && !user.mfa_enabled)
    return (
      <MfaSetup
        email={user.email}
        onDone={() => me().then(setUser)}
        onLogout={() => logout().finally(() => setUser(null))}
      />
    );

  const admin = user.roles.some((r) => r.role === "ADMIN");
  const report = /^\/reportes\/([0-9a-f-]{36})$/.exec(path)?.[1];
  const point = /^\/puntos\/([0-9a-f-]{36})$/.exec(path)?.[1];
  let page;
  if (path === "/") page = <Dashboard />;
  else if (path === "/reportes") page = <Reports />;
  else if (report) page = <ReportDetail key={report} id={report} />;
  else if (path === "/puntos") page = <Points />;
  else if (point) page = <PointDetail key={point} id={point} />;
  else if (path === "/personal" && admin) page = <Staff me={user.email} />;
  else if (path === "/cuenta") page = <PasswordChange onDone={() => undefined} />;
  else page = <p>No encontramos esta página.</p>;

  return (
    <>
      <a href="#contenido" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:bg-white focus:p-3">
        Ir al contenido
      </a>
      <header className="border-b border-brand-100 bg-white text-brand-800">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-6 px-4 py-2">
          <span className="flex items-center gap-2 font-display text-xl"><img src="/admin/icon.svg" width="36" height="36" alt="" />EcoVision</span>
          <nav aria-label="Secciones" className="flex gap-4">
            {[
              ["/", "Resumen"],
              ["/reportes", "Reportes"],
              ["/puntos", "Puntos críticos"],
              ...(admin ? [["/personal", "Personal"]] : []),
            ].map(([to, label]) => (
              <Link key={to} to={to} className={`inline-flex min-h-11 items-center ${path === to ? "decoration-4" : "no-underline"}`}>
                {label}
              </Link>
            ))}
          </nav>
          <span className="ml-auto text-sm">{user.email}</span>
          <Link to="/cuenta" className={`inline-flex min-h-11 items-center text-sm ${path === "/cuenta" ? "decoration-4" : ""}`}>
            Cambiar contraseña
          </Link>
          <Button variant="secondary" onClick={() => logout().finally(() => setUser(null))}>
            Salir
          </Button>
        </div>
      </header>
      <main id="contenido" className="mx-auto max-w-6xl px-4 py-6">
        {page}
      </main>
    </>
  );
}

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
