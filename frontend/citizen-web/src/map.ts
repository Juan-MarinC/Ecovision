import { layers, namedFlavor } from "@protomaps/basemaps";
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

/** Mapa base autoalojado (ADR-0014): PMTiles servido desde el mismo origen. Sin capas de texto
 * hasta autoalojar las fuentes; la atribución de OpenStreetMap siempre visible. */
export function baseStyle(): StyleSpecification {
  return {
    version: 8,
    sources: {
      protomaps: {
        type: "vector",
        url: `pmtiles://${location.origin}/tiles/basemap/basemap.pmtiles`,
        // El recorte llega a zoom 15: por encima, MapLibre debe estirar esas teselas (overzoom).
        maxzoom: 15,
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      },
    },
    layers: layers("protomaps", namedFlavor("light"), { lang: "es" }).filter((l) => l.type !== "symbol"),
  };
}
