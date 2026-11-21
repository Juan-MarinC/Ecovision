import { Icon } from "../components/icons";
import { lazy, Suspense, useEffect, useState } from "react";
import { type ApiError, type Category, type Filters, getCategories, getMapItems, type MapItem } from "../api";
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

const SELECT =
  "ev-select mt-1 min-h-12 w-full min-w-0 rounded-md border-2 border-brand-600 bg-white px-4 pr-12 text-lg font-semibold text-ink shadow-[0_1px_3px_rgb(24_61_50/0.08)] hover:border-brand-800 focus:border-brand-800";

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
      <div className="map-layout">
        <div className="map-controls">
          <div role="group" aria-label="Forma de ver los lugares" className="grid max-w-sm grid-cols-2 gap-1 rounded-lg border border-brand-200 bg-brand-50 p-1">
            {(["map", "list"] as const).map((v) => (
              <button
                key={v}
                type="button"
                aria-pressed={view === v}
                onClick={() => setView(v)}
                className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-md text-lg font-semibold motion-safe:transition-colors ${view === v ? "bg-brand-800 text-white" : "text-brand-800 hover:bg-brand-50"}`}
              >
                <Icon name={v === "map" ? "map" : "list"} className="h-5 w-5" />
                {v === "map" ? "Mapa" : "Lista"}
              </button>
            ))}
          </div>

          <fieldset className="grid gap-3 border-y border-brand-200 py-4 min-[560px]:grid-cols-2 min-[896px]:grid-cols-1">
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
        </div>
        <div className="min-w-0">
          {view === "map" ? (
            <Suspense fallback={<p role="status">Cargando el mapa…</p>}>
              <PublicMap filters={filters} />
            </Suspense>
          ) : (
            <ItemList filters={filters} />
          )}
          <p className="mt-3 text-sm text-muted">
            La ubicación que ves es aproximada para proteger la privacidad de vecinos y viviendas. Un reporte pendiente
            todavía no ha sido revisado.
          </p>
        </div>
      </div>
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
        <Icon name="pin" />Ordenar por cercanía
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
