import { type Flavor, layers, namedFlavor } from "@protomaps/basemaps";
import { type AddProtocolAction, addProtocol, setWorkerUrl, type StyleSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// MapLibre 6 (ESM) carga su worker desde un archivo aparte: Vite le da una URL servible.
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { Protocol } from "pmtiles";

/** Piezas comunes de los mapas (marcar el lugar al reportar y mapa público). */

// Punto inicial: Tejelo, el barrio piloto (punto interior de su polígono oficial).
export const START: [number, number] = [-75.569119, 6.305042];

let protocolReady = false;

export function ensureMapSetup(): void {
  if (protocolReady) return;
  setWorkerUrl(workerUrl);
  // Los tipos de pmtiles 4.5 declaran `data: unknown`; en ejecución devuelve lo que MapLibre espera.
  addProtocol("pmtiles", new Protocol().tilev4 as AddProtocolAction);
  protocolReady = true;
}

/** Estilo «light» con más contraste y un tono frío acorde a la paleta (cal y salvia): en el
 * original las calles blancas casi no se separan de las manzanas. Manzanas algo más oscuras,
 * bordes de calle marcados y nombres de calles y barrios oscuros (sobre su halo blanco superan 4,5:1). */
const FLAVOR: Flavor = {
  ...namedFlavor("light"),
  earth: "#dadfd6",
  buildings: "#c5cbc2",
  park_a: "#c4dabf",
  park_b: "#c4dabf",
  minor_a: "#ffffff",
  minor_b: "#ffffff",
  other: "#f3f5f1",
  minor_service: "#f3f5f1",
  minor_casing: "#a2aaa0",
  minor_service_casing: "#b4bbb1",
  link_casing: "#959e93",
  major_casing_early: "#8e978c",
  major_casing_late: "#8e978c",
  highway_casing_early: "#848d82",
  highway_casing_late: "#848d82",
  roads_label_minor: "#3f4744",
  roads_label_major: "#343c39",
  subplace_label: "#454d49",
  city_label: "#2a3230",
};

/** Mapa base autoalojado (ADR-0014): teselas PMTiles, fuentes y sprites servidos desde el mismo
 * origen (sin Google ni terceros). La atribución de OpenStreetMap siempre visible. */
export function baseStyle(): StyleSpecification {
  return {
    version: 8,
    // Noto Sans (SIL OFL) e iconos de tangrams/icons (MIT): ver public/map-assets.
    glyphs: `${location.origin}/map-assets/fonts/{fontstack}/{range}.pbf`,
    sprite: `${location.origin}/map-assets/sprites/light`,
    sources: {
      protomaps: {
        type: "vector",
        url: `pmtiles://${location.origin}/tiles/basemap/basemap.pmtiles`,
        // El recorte llega a zoom 15: por encima, MapLibre debe estirar esas teselas (overzoom).
        maxzoom: 15,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      },
    },
    // Con lang "es" se muestran los nombres en español cuando OpenStreetMap los tiene.
    layers: layers("protomaps", FLAVOR, { lang: "es" }),
  };
}
