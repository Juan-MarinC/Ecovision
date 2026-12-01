import { GeolocateControl, type GeoJSONSource, Map as MapLibre, NavigationControl } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { Icon } from "./icons";
import { type ApiError, type Filters, getMapFeatures } from "../api";
import { baseStyle, ensureMapSetup, START } from "../map";
import { MAP_NO_STATUS_COLOR, MAP_STATUS_COLORS } from "../status";
import { navigate } from "../router";
import { detailPath } from "./items";
import { Alert } from "./ui";

const LEGEND = [
  ["yellow", "Pendiente de verificación"],
  ["red", "Problema confirmado"],
  ["blue", "En limpieza"],
  ["green", "Limpieza verificada"],
] as const;

/** Mapa público (UX §4 Pantalla 3). Se carga aparte: quien solo usa la lista no lo descarga.
 * Cada marcador abre su ficha; la lista es la alternativa accesible con teclado. */
export default function PublicMap({ filters }: { filters: Filters }) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibre | null>(null);
  const filtersRef = useRef(filters);
  const frame = useRef<HTMLDivElement>(null);
  const toggle = useRef<HTMLButtonElement>(null);
  const [expanded, setExpanded] = useState(false);
  const shown = useRef(false); // último estado mostrado: compara en vez de contar ejecuciones (StrictMode)
  const [notice, setNotice] = useState<{ kind: "info" | "error"; text: string } | null>(null);

  const refresh = () => {
    const m = map.current;
    if (!m) return;
    const b = m.getBounds();
    getMapFeatures([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()], filtersRef.current)
      .then((fc) => {
        (m.getSource("items") as GeoJSONSource | undefined)?.setData({
          type: "FeatureCollection",
          features: fc.features.map((f) => ({
            type: "Feature",
            geometry: { type: "Point", coordinates: f.geometry.coordinates },
            properties: { path: detailPath(f.properties), color: MAP_STATUS_COLORS[f.properties.status.color] ?? MAP_NO_STATUS_COLOR },
          })),
        });
        setNotice(fc.truncated ? { kind: "info", text: "Hay muchos lugares en esta zona. Acerca el mapa para verlos todos." } : null);
      })
      .catch((e: ApiError) => setNotice({ kind: "error", text: e.message }));
  };

  useEffect(() => {
    ensureMapSetup();
    const m = new MapLibre({ container: container.current as HTMLDivElement, style: baseStyle(), center: START, zoom: 15 });
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    // Solo pide la ubicación si la persona pulsa el botón del mapa (UX §9).
    m.addControl(new GeolocateControl({ positionOptions: { enableHighAccuracy: true } }), "top-right");
    m.on("load", () => {
      m.addSource("items", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      // Halo oscuro difuso debajo y borde blanco: el marcador se separa de calles y manzanas.
      m.addLayer({
        id: "items-halo",
        type: "circle",
        source: "items",
        paint: { "circle-radius": 15, "circle-color": "#1e2a2b", "circle-opacity": 0.22, "circle-blur": 0.6 },
      });
      m.addLayer({
        id: "items",
        type: "circle",
        source: "items",
        paint: { "circle-radius": 11, "circle-color": ["get", "color"], "circle-stroke-width": 3, "circle-stroke-color": "#ffffff" },
      });
      m.on("click", "items", (e) => {
        const path = e.features?.[0]?.properties?.path;
        if (typeof path === "string") navigate(path);
      });
      m.on("mouseenter", "items", () => (m.getCanvas().style.cursor = "pointer"));
      m.on("mouseleave", "items", () => (m.getCanvas().style.cursor = ""));
      refresh();
    });
    let timer: ReturnType<typeof setTimeout>;
    m.on("moveend", () => {
      clearTimeout(timer);
      timer = setTimeout(refresh, 300);
    });
    map.current = m;
    return () => {
      clearTimeout(timer);
      m.remove();
    };
  }, []); // el mapa se crea una sola vez

  // Apertura (MOTION_RESEARCH §7, idea de TABLE): el marco del mapa crece hasta ocupar la pantalla con una
  // transición de vista nativa; sin soporte o con movimiento reducido, cambia directo. Escape cierra.
  const setOpen = (open: boolean) => {
    const apply = () => flushSync(() => setExpanded(open));
    if (document.startViewTransition && !matchMedia("(prefers-reduced-motion: reduce)").matches) document.startViewTransition(apply);
    else apply();
  };
  useEffect(() => {
    // El mapa sigue el tamaño de su marco (MapLibre solo vigila la ventana).
    const ro = new ResizeObserver(() => map.current?.resize());
    ro.observe(container.current as HTMLDivElement);
    return () => ro.disconnect();
  }, []);
  useEffect(() => {
    // El foco sigue al botón al abrir y al cerrar (no al cargar: allí lo tiene el título de la página).
    if (shown.current !== expanded) toggle.current?.focus({ preventScroll: true });
    shown.current = expanded;
    if (!expanded) return;
    document.documentElement.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    addEventListener("keydown", onKey);
    return () => {
      document.documentElement.style.overflow = "";
      removeEventListener("keydown", onKey);
    };
  }, [expanded]);

  useEffect(() => {
    filtersRef.current = filters;
    if (map.current?.isStyleLoaded()) refresh();
  }, [filters]);

  return (
    <div className="space-y-3">
      <div ref={frame} className={expanded ? "map-frame map-frame-open" : "map-frame overflow-hidden rounded border border-line bg-map-paper"}>
        <button ref={toggle} type="button" className="map-expand ev-control ev-secondary" aria-expanded={expanded} onClick={() => setOpen(!expanded)}>
          <Icon name={expanded ? "close" : "expand"} className="h-5 w-5" />
          {expanded ? "Cerrar mapa ampliado" : "Ampliar mapa"}
        </button>
        <div
          ref={container}
          role="region"
          aria-label="Mapa de lugares reportados. Para recorrerlos con el teclado, usa la vista en lista."
          // Clase fija: MapLibre añade las suyas al contenedor y React las borraría al cambiarla. El tamaño ampliado va en CSS.
          className="map-canvas h-[62svh] min-h-80 w-full overflow-hidden"
        />
        {/* La leyenda queda fuera del mapa para dejar visibles las calles y la atribución. */}
        <ul aria-label="Qué significa cada color" className="flex flex-wrap gap-x-5 gap-y-2 border-t border-map-line px-4 py-3 text-sm text-map-ink">
          {LEGEND.map(([color, label]) => (
            <li key={color} className="flex items-center gap-2">
              <span aria-hidden="true" className="h-3.5 w-3.5 rounded-full ring-2 ring-white" style={{ backgroundColor: MAP_STATUS_COLORS[color] }} />
              {label}
            </li>
          ))}
        </ul>
      </div>
      {notice && <Alert kind={notice.kind}>{notice.text}</Alert>}
    </div>
  );
}
