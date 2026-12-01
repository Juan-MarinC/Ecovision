import { lazy, Suspense, useEffect, useState } from "react";
import { type ApiError, type Category, type Filters, getCategories, getMapItems, type MapItem } from "../api";
import { Icon } from "../components/icons";
import { askPosition, ItemCard } from "../components/items";
import { Alert, Button, Heading } from "../components/ui";
import { STATUS_COLORS } from "../status";

const PublicMap = lazy(() => import("../components/PublicMap"));

const STATUSES = [
  { code: "", label: "Todos", color: "" },
  { code: "PENDING_VERIFICATION", label: "Pendiente de verificación", color: "yellow" },
  { code: "CONFIRMED", label: "Problema confirmado", color: "red" },
  { code: "IN_CLEANUP", label: "En limpieza", color: "blue" },
  { code: "CLEANUP_TO_VERIFY", label: "Limpieza por verificar", color: "blue" },
  { code: "RESOLVED", label: "Limpieza verificada", color: "green" },
];

function useMediaQuery(query: string): boolean {
  const [match, setMatch] = useState(() => matchMedia(query).matches);
  useEffect(() => {
    const m = matchMedia(query);
    const on = () => setMatch(m.matches);
    m.addEventListener("change", on);
    return () => m.removeEventListener("change", on);
  }, [query]);
  return match;
}

/** Pantalla 3 (UX §4): el mapa del barrio con filtros sencillos y una lista con lo mismo (alternativa accesible). */
export function MapPage() {
  const [view, setView] = useState<"map" | "list">("map");
  const [filters, setFilters] = useState<Filters>({ status: "", category: "" });
  const [categories, setCategories] = useState<Category[]>([]);
  const wide = useMediaQuery("(min-width: 56rem)");
  useEffect(() => {
    getCategories().then(setCategories).catch(() => setCategories([]));
  }, []);
  const active = filters.status || filters.category;

  return (
    <div>
      <Heading lead="Los lugares que reportaron los vecinos y en qué va cada uno. La ubicación es aproximada para cuidar la privacidad de las viviendas.">
        Mapa del barrio
      </Heading>
      <div className="map-layout">
        <div className="grid gap-5">
          <div role="group" aria-label="Cómo ver los lugares" className="segmented">
            {(["map", "list"] as const).map((v) => (
              <button key={v} type="button" aria-pressed={view === v} onClick={() => setView(v)}>
                <Icon name={v === "map" ? "map" : "list"} className="h-5 w-5" />
                {v === "map" ? "Mapa" : "Lista"}
              </button>
            ))}
          </div>

          {/* En móvil los filtros se pliegan para dar sitio al mapa; en escritorio siempre abiertos (el resumen se oculta). */}
          <details className="ev-disclosure border-y border-line" open={wide || undefined}>
            <summary onClick={(e) => wide && e.preventDefault()}>Filtrar{active && " (hay filtros activos)"}</summary>
            <div className="grid gap-5 pb-5 md:pt-4">
              <fieldset>
                <legend className="mb-2 font-semibold">Estado</legend>
                <div className="chips">
                  {STATUSES.map((s) => (
                    <label key={s.code} className="chip">
                      <input type="radio" name="estado" checked={filters.status === s.code}
                        onChange={() => setFilters({ ...filters, status: s.code })} />
                      {s.color && <span aria-hidden="true" className="chip-dot" style={{ backgroundColor: STATUS_COLORS[s.color] }} />}
                      {s.label}
                    </label>
                  ))}
                </div>
              </fieldset>
              <label className="block font-semibold">
                Qué hay
                <select className="field ev-select mt-2 font-normal" value={filters.category}
                  onChange={(e) => setFilters({ ...filters, category: e.target.value })}>
                  <option value="">Todo tipo de residuo</option>
                  {categories.map((c) => (
                    <option key={c.code} value={c.code}>{c.name}</option>
                  ))}
                </select>
              </label>
              {active && (
                <button type="button" className="ev-control ev-ghost justify-self-start" onClick={() => setFilters({ status: "", category: "" })}>
                  Quitar filtros
                </button>
              )}
            </div>
          </details>
        </div>
        <div className="min-w-0">
          {view === "map" ? (
            <Suspense fallback={<p role="status">Cargando el mapa…</p>}>
              <PublicMap filters={filters} />
            </Suspense>
          ) : (
            <ItemList filters={filters} />
          )}
          <p className="note mt-3">Un reporte pendiente todavía no ha sido revisado por el equipo.</p>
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
    <div className="space-y-4">
      <Button
        variant="secondary"
        onClick={async () => {
          const p = await askPosition();
          if (p) setNear(p);
          else setError("No pudimos usar tu ubicación. La lista sigue ordenada por fecha.");
        }}
      >
        <Icon name="pin" />Ver primero los más cercanos
      </Button>
      {error && <Alert kind="warning">{error}</Alert>}
      {items === null ? (
        <p role="status">Cargando lugares…</p>
      ) : items.length === 0 ? (
        <p className="panel">No hay lugares con estos filtros. Prueba quitando alguno.</p>
      ) : (
        <ul aria-label="Lugares" className="grid gap-3">
          {items.map((i) => (
            <ItemCard key={i.code} item={i} />
          ))}
        </ul>
      )}
      {cursor && (
        <Button variant="secondary" onClick={more}>
          Ver más lugares
        </Button>
      )}
    </div>
  );
}
