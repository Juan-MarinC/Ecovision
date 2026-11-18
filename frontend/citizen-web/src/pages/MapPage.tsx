import { lazy, Suspense, useEffect, useState } from "react";
import { type ApiError, type Category, type Filters, getCategories, getMapItems, type MapItem } from "../api";
import { StatusBadge } from "../components/community";
import { askPosition, ItemCard } from "../components/items";
import { Alert, Button, Heading } from "../components/ui";

const PublicMap = lazy(() => import("../components/PublicMap"));

const STATUSES = [
  { code: "PENDING_VERIFICATION", label: "Pendiente de verificación", color: "yellow" },
  { code: "CONFIRMED", label: "Problema confirmado", color: "red" },
  { code: "IN_CLEANUP", label: "En limpieza", color: "blue" },
  { code: "CLEANUP_TO_VERIFY", label: "Limpieza por verificar", color: "blue" },
  { code: "RESOLVED", label: "Limpieza verificada", color: "green" },
];

const SELECT = "min-h-12 w-full rounded-lg border-2 border-gray-500 bg-white px-3 text-lg";

/** Pantalla 3 (UX §4): mapa con filtros sencillos y una vista en lista con lo mismo. */
export function MapPage() {
  const [view, setView] = useState<"map" | "list">("map");
  const [filters, setFilters] = useState<Filters>({ status: "", category: "" });
  const [categories, setCategories] = useState<Category[]>([]);
  useEffect(() => {
    getCategories().then(setCategories).catch(() => setCategories([]));
  }, []);

  return (
    <div className="space-y-5">
      <Heading>Mapa ambiental</Heading>
      <div role="group" aria-label="Forma de ver los lugares" className="grid grid-cols-2 gap-2">
        {(["map", "list"] as const).map((v) => (
          <Button key={v} variant={view === v ? "primary" : "secondary"} aria-pressed={view === v} onClick={() => setView(v)}>
            {v === "map" ? "Mapa" : "Lista"}
          </Button>
        ))}
      </div>

      <fieldset className="grid gap-3 sm:grid-cols-2">
        <legend className="sr-only">Filtros</legend>
        <label className="block text-lg font-semibold">
          Estado
          <select className={SELECT} value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}>
            <option value="">Todos</option>
            {STATUSES.map((s) => (
              <option key={s.code} value={s.code}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-lg font-semibold">
          Tipo de problema
          <select className={SELECT} value={filters.category} onChange={(e) => setFilters({ ...filters, category: e.target.value })}>
            <option value="">Todos</option>
            {categories.map((c) => (
              <option key={c.code} value={c.code}>
                {c.name}
              </option>
            ))}
          </select>
        </label>
      </fieldset>

      {view === "map" ? (
        <>
          <Suspense fallback={<p role="status">Cargando el mapa…</p>}>
            <PublicMap filters={filters} />
          </Suspense>
          <details className="rounded-xl bg-brand-50 p-4 text-lg">
            <summary className="min-h-12 cursor-pointer font-semibold">¿Qué significa cada color?</summary>
            <ul className="mt-2 space-y-2">
              {STATUSES.map((s) => (
                <li key={s.code}>
                  <StatusBadge status={s} />
                </li>
              ))}
            </ul>
          </details>
        </>
      ) : (
        <ItemList filters={filters} />
      )}
      <p className="text-base text-muted">
        La ubicación que ves es aproximada para proteger la privacidad de vecinos y viviendas. Un reporte pendiente
        todavía no ha sido revisado.
      </p>
    </div>
  );
}

function ItemList({ filters }: { filters: Filters }) {
  const [items, setItems] = useState<MapItem[] | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [near, setNear] = useState<[number, number] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItems(null);
    getMapItems(filters, near, null)
      .then((r) => {
        setItems(r.items);
        setCursor(r.next_cursor);
      })
      .catch((e: ApiError) => setError(e.message));
  }, [filters, near]);

  const more = () =>
    getMapItems(filters, near, cursor).then((r) => {
      setItems((prev) => [...(prev ?? []), ...r.items]);
      setCursor(r.next_cursor);
    });

  return (
    <div className="space-y-3">
      <Button
        variant="secondary"
        onClick={async () => {
          const p = await askPosition();
          if (p) setNear(p);
          else setError("No pudimos usar tu ubicación. La lista sigue ordenada por fecha.");
        }}
      >
        <span aria-hidden="true" className="mr-2">📍</span>Ordenar por cercanía
      </Button>
      {error && <Alert kind="warning">{error}</Alert>}
      {items === null ? (
        <p role="status" className="text-lg">Cargando lugares…</p>
      ) : items.length === 0 ? (
        <p className="text-lg">No hay lugares con estos filtros.</p>
      ) : (
        <ul aria-label="Lugares" className="space-y-3">
          {items.map((i) => (
            <ItemCard key={i.code} item={i} />
          ))}
        </ul>
      )}
      {cursor && (
        <Button variant="secondary" onClick={more}>
          Ver más
        </Button>
      )}
    </div>
  );
}
