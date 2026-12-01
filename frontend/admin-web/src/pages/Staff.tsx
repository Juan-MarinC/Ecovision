import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useActions } from "../actions";
import {
  type ApiError,
  createStaff,
  getStaff,
  getTerritories,
  grantRole,
  type NewRole,
  resetPassword,
  revokeRole,
  setStaffStatus,
  type StaffMember,
  type StaffRole,
  type TerritoryOption,
} from "../api";
import { Alert, Button, DATE_TIME, Heading } from "../ui";

const FIELD = "mt-1 block min-h-11 w-full rounded-lg border-2 border-gray-500 px-3";
const ROLE: Record<StaffRole, string> = {
  ADMIN: "Administración",
  MODERATOR: "Moderación",
  ANALYST: "Análisis (solo lectura)",
  ORG_OPERATOR: "Operación de una organización",
};
// Las organizaciones aún no se gestionan desde el panel: el rol de operador no se ofrece aquí.
const OFFERED: StaffRole[] = ["MODERATOR", "ANALYST", "ADMIN"];

/** Selector de alcance: comunas y, dentro de cada una, sus barrios. */
function TerritorySelect({ territories, role, name = "territory_id" }: { territories: TerritoryOption[]; role: StaffRole; name?: string }) {
  const groups = useMemo(() => {
    const communes = territories.filter((t) => t.level === "COMMUNE");
    return communes.map((c) => ({ commune: c, children: territories.filter((t) => t.parent_id === c.id) }));
  }, [territories]);
  if (role === "ADMIN") return null; // global por definición
  return (
    <label className="block font-semibold">
      Territorio
      <select name={name} required={role === "MODERATOR"} className={FIELD} defaultValue="">
        <option value="" disabled={role === "MODERATOR"}>
          {role === "MODERATOR" ? "Elige una comuna o un barrio" : "Toda la ciudad"}
        </option>
        {groups.map(({ commune, children }) => (
          <optgroup key={commune.id} label={commune.name}>
            <option value={commune.id}>Toda la comuna {commune.name}</option>
            {children.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </label>
  );
}

function roleFrom(form: FormData): NewRole {
  const role = String(form.get("role")) as StaffRole;
  const territory = String(form.get("territory_id") ?? "");
  return { role, territory_id: role === "ADMIN" || !territory ? null : territory };
}

/** Contraseña temporal: se muestra una sola vez y hay que entregarla por un canal privado. */
function TemporaryPassword({ email, password, onClose }: { email: string; password: string; onClose: () => void }) {
  return (
    <div role="status" className="space-y-2 rounded-lg border-l-8 border-amber-700 bg-amber-50 p-4 text-amber-950">
      <p className="font-semibold">Contraseña temporal de {email}</p>
      <p aria-label="Contraseña temporal" className="select-all rounded bg-white p-3 text-center font-mono text-xl tracking-wider">
        {password}
      </p>
      <p className="text-sm">
        Entrégala en persona o por un mensaje privado: no se volverá a mostrar. Al entrar, la persona tendrá que cambiarla.
      </p>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => void navigator.clipboard?.writeText(password)}>
          Copiar
        </Button>
        <Button variant="secondary" onClick={onClose}>
          Ya la entregué
        </Button>
      </div>
    </div>
  );
}

/** Gestión del personal (API_DESIGN §3.6): solo ADMIN. */
export function Staff({ me }: { me: string }) {
  const [staff, setStaff] = useState<StaffMember[] | null>(null);
  const [territories, setTerritories] = useState<TerritoryOption[]>([]);
  const [newRole, setNewRole] = useState<StaffRole>("MODERATOR");
  const [grantFor, setGrantFor] = useState<string | null>(null);
  const [grantRoleKind, setGrantRoleKind] = useState<StaffRole>("MODERATOR");
  const [secret, setSecret] = useState<{ email: string; password: string } | null>(null);
  const load = useCallback(() => getStaff().then(setStaff).catch((e: ApiError) => setNotice({ kind: "error", text: e.message })), []);
  const { busy, notice, setNotice, act } = useActions(load, "Otra persona cambió el personal. Te mostramos la versión actual.");
  useEffect(() => {
    load();
    getTerritories().then(setTerritories).catch(() => setTerritories([]));
  }, [load]);

  const create = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const el = e.currentTarget;
    const form = new FormData(el);
    const email = String(form.get("email")).trim();
    await act(async () => {
      const r = await createStaff({ email, display_name: String(form.get("display_name")).trim() || null, ...roleFrom(form) });
      setSecret({ email, password: r.temporary_password });
      el.reset();
      setNewRole("MODERATOR");
    }, `Agregamos a ${email}.`);
  };

  if (!staff) return notice ? <Alert>{notice.text}</Alert> : <p role="status">Cargando personal…</p>;

  return (
    <div className="space-y-4">
      <Heading>Personal</Heading>
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}
      {secret && <TemporaryPassword {...secret} onClose={() => setSecret(null)} />}

      <section aria-label="Agregar persona" className="space-y-3 rounded-xl bg-white p-4 shadow">
        <h2 className="text-lg font-bold">Agregar persona</h2>
        <form onSubmit={create} className="grid gap-3 md:grid-cols-2">
          <label className="block font-semibold">
            Correo
            <input name="email" type="email" required maxLength={254} autoComplete="off" className={FIELD} />
          </label>
          <label className="block font-semibold">
            Nombre (opcional)
            <input name="display_name" maxLength={120} autoComplete="off" className={FIELD} />
          </label>
          <label className="block font-semibold">
            Rol
            <select name="role" className={FIELD} value={newRole} onChange={(e) => setNewRole(e.target.value as StaffRole)}>
              {OFFERED.map((r) => (
                <option key={r} value={r}>
                  {ROLE[r]}
                </option>
              ))}
            </select>
          </label>
          <TerritorySelect territories={territories} role={newRole} />
          {newRole === "ADMIN" && (
            <p className="text-sm md:col-span-2">La administración es global y exige un segundo factor (TOTP) al entrar.</p>
          )}
          <div className="md:col-span-2">
            <Button type="submit" disabled={busy}>
              Agregar y generar contraseña temporal
            </Button>
          </div>
        </form>
      </section>

      <section aria-label="Personas del personal" className="overflow-x-auto rounded-xl bg-white shadow">
        <table className="w-full text-left">
          <caption className="sr-only">Personal del panel con sus roles y su estado</caption>
          <thead>
            <tr>
              <th scope="col" className="p-3">Persona</th>
              <th scope="col" className="p-3">Roles</th>
              <th scope="col" className="p-3">Estado</th>
              <th scope="col" className="p-3">Último acceso</th>
              <th scope="col" className="p-3">Acciones</th>
            </tr>
          </thead>
          <tbody>
            {staff.map((u) => {
              const self = u.email === me;
              const active = u.status === "ACTIVE";
              return (
                <tr key={u.id} className={`border-t align-top ${active ? "" : "text-gray-600"}`}>
                  <td className="p-3">
                    <span className="block font-semibold">{u.display_name ?? u.email}</span>
                    {u.display_name && <span className="block text-sm">{u.email}</span>}
                    {self && <span className="text-sm">(tú)</span>}
                  </td>
                  <td className="p-3">
                    <ul className="space-y-1">
                      {u.roles.map((r) => (
                        <li key={r.id} className="flex flex-wrap items-center gap-2">
                          <span>
                            {ROLE[r.role]}
                            {r.territory_name && ` · ${r.territory_name}`}
                            {r.organization_name && ` · ${r.organization_name}`}
                            {!r.territory_name && r.role === "ANALYST" && " · toda la ciudad"}
                          </span>
                          {!(self && r.role === "ADMIN") && (
                            <Button
                              variant="danger"
                              className="min-h-9 px-2 py-1 text-sm"
                              disabled={busy}
                              aria-label={`Quitar el rol ${ROLE[r.role]}${r.territory_name ? ` en ${r.territory_name}` : ""} a ${u.email}`}
                              onClick={() => confirm(`¿Quitar este rol a ${u.email}?`) && act(() => revokeRole(u.id, r.id), "Rol quitado.")}
                            >
                              Quitar
                            </Button>
                          )}
                        </li>
                      ))}
                      {u.roles.length === 0 && <li className="text-sm">Sin roles: no puede hacer nada en el panel.</li>}
                    </ul>
                    {grantFor === u.id ? (
                      <form
                        className="mt-2 space-y-2 rounded-lg border p-2"
                        onSubmit={(e) => {
                          e.preventDefault();
                          const form = new FormData(e.currentTarget);
                          act(() => grantRole(u.id, roleFrom(form)), "Rol agregado.").then(() => setGrantFor(null));
                        }}
                      >
                        <label className="block font-semibold">
                          Rol
                          <select name="role" className={FIELD} value={grantRoleKind} onChange={(e) => setGrantRoleKind(e.target.value as StaffRole)}>
                            {OFFERED.map((r) => (
                              <option key={r} value={r}>
                                {ROLE[r]}
                              </option>
                            ))}
                          </select>
                        </label>
                        <TerritorySelect territories={territories} role={grantRoleKind} />
                        <div className="flex gap-2">
                          <Button type="submit" disabled={busy}>
                            Agregar rol
                          </Button>
                          <Button variant="secondary" onClick={() => setGrantFor(null)}>
                            Cancelar
                          </Button>
                        </div>
                      </form>
                    ) : (
                      <Button variant="secondary" className="mt-2 min-h-9 px-2 py-1 text-sm" onClick={() => setGrantFor(u.id)}>
                        Agregar rol
                      </Button>
                    )}
                  </td>
                  <td className="p-3 text-sm">
                    <span className="block font-semibold">{active ? "Activa" : "Desactivada"}</span>
                    {u.password_change_required && <span className="block">Debe cambiar la contraseña</span>}
                    <span className="block">{u.mfa_enabled ? "Con segundo factor" : "Sin segundo factor"}</span>
                  </td>
                  <td className="whitespace-nowrap p-3 text-sm">{u.last_login_at ? DATE_TIME.format(new Date(u.last_login_at)) : "Nunca"}</td>
                  <td className="p-3">
                    {!self && (
                      <div className="flex flex-col items-start gap-2">
                        <Button
                          variant="secondary"
                          className="min-h-9 px-2 py-1 text-sm"
                          disabled={busy || !active}
                          onClick={() =>
                            confirm(`¿Restablecer la contraseña de ${u.email}? Se cerrarán sus sesiones.`) &&
                            act(async () => {
                              const r = await resetPassword(u.id);
                              setSecret({ email: u.email, password: r.temporary_password });
                            }, "Contraseña restablecida.")
                          }
                        >
                          Restablecer contraseña
                        </Button>
                        <Button
                          variant={active ? "danger" : "secondary"}
                          className="min-h-9 px-2 py-1 text-sm"
                          disabled={busy}
                          onClick={() =>
                            active
                              ? confirm(`¿Desactivar a ${u.email}? Perderá el acceso en el acto.`) &&
                                act(() => setStaffStatus(u.id, "DISABLED"), `Desactivamos a ${u.email}.`)
                              : act(() => setStaffStatus(u.id, "ACTIVE"), `Reactivamos a ${u.email}.`)
                          }
                        >
                          {active ? "Desactivar" : "Reactivar"}
                        </Button>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>
    </div>
  );
}
