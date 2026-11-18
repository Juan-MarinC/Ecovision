import { layers, namedFlavor } from "@protomaps/basemaps";
import {
  type AddProtocolAction,
  addProtocol,
  Map as MapLibre,
  Marker,
  NavigationControl,
  setWorkerUrl,
  type StyleSpecification,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// MapLibre 6 (ESM) carga su worker desde un archivo aparte: Vite le da una URL servible.
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?url";
import { Protocol } from "pmtiles";
import { useEffect, useRef, useState } from "react";
import { ApiError, locate, type Place } from "../api";
import { Alert, Button } from "./ui";

// Punto inicial: Tejelo, el barrio piloto (punto interior de su polígono oficial).
const START: [number, number] = [-75.569119, 6.305042];
const STEP_M = 10; // cuánto mueve el punto cada botón de flecha
const METERS_PER_DEGREE = 111_320;

let protocolReady = false;

/** Mapa base autoalojado (ADR-0014): PMTiles servido desde el mismo origen. Sin capas de texto
 * hasta autoalojar las fuentes (F4); la atribución de OpenStreetMap siempre visible. */
function baseStyle(): StyleSpecification {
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

type Source = "GPS" | "MANUAL" | "GPS_ADJUSTED";

export default function LocationPicker(props: {
  lat: number | null;
  lon: number | null;
  onChange: (lat: number, lon: number, source: Source, accuracy: number | null) => void;
  onBack: () => void;
  onNext: () => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<MapLibre | null>(null);
  const marker = useRef<Marker | null>(null);
  const sourceRef = useRef<Source>("MANUAL");
  const [place, setPlace] = useState<Place | null>(null);
  const [message, setMessage] = useState<{ kind: "error" | "info" | "warning"; text: string } | null>(null);
  const [locating, setLocating] = useState(false);
  const { onChange } = props;
  const hasPoint = props.lat !== null && props.lon !== null;

  const setPoint = (lat: number, lon: number, source: Source, accuracy: number | null = null) => {
    sourceRef.current = source;
    marker.current?.setLngLat([lon, lat]);
    onChange(lat, lon, source, accuracy);
  };

  useEffect(() => {
    if (!protocolReady) {
      setWorkerUrl(workerUrl);
      // Los tipos de pmtiles 4.5 declaran `data: unknown`; en ejecución devuelve lo que MapLibre espera.
      addProtocol("pmtiles", new Protocol().tilev4 as AddProtocolAction);
      protocolReady = true;
    }
    const initial: [number, number] = props.lat !== null && props.lon !== null ? [props.lon, props.lat] : START;
    const m = new MapLibre({ container: container.current as HTMLDivElement, style: baseStyle(), center: initial, zoom: 16 });
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    const mk = new Marker({ draggable: true, color: "#b91c1c" }).setLngLat(initial).addTo(m);
    mk.on("dragend", () => {
      const p = mk.getLngLat();
      setPoint(p.lat, p.lng, sourceRef.current === "MANUAL" ? "MANUAL" : "GPS_ADJUSTED");
    });
    m.on("click", (e) => setPoint(e.lngLat.lat, e.lngLat.lng, sourceRef.current === "MANUAL" ? "MANUAL" : "GPS_ADJUSTED"));
    map.current = m;
    marker.current = mk;
    return () => m.remove();
  }, []); // el mapa se crea una sola vez

  // Confirma barrio y cobertura cuando el punto deja de moverse.
  useEffect(() => {
    if (props.lat === null || props.lon === null) return;
    const t = setTimeout(() => {
      locate(props.lat as number, props.lon as number)
        .then((p) => {
          setPlace(p);
          setMessage(
            p.reporting_enabled
              ? { kind: "info", text: `Estás en ${p.neighborhood.name}, ${p.commune.name}.` }
              : { kind: "warning", text: `Por ahora no recibimos reportes en ${p.neighborhood.name}. Pronto ampliaremos la zona.` },
          );
        })
        .catch((e: ApiError) => {
          setPlace(null);
          setMessage({ kind: "warning", text: e.message });
        });
    }, 500);
    return () => clearTimeout(t);
  }, [props.lat, props.lon]);

  const useGps = () => {
    if (!("geolocation" in navigator)) {
      setMessage({ kind: "warning", text: "Tu teléfono no permite usar la ubicación. Marca el lugar en el mapa." });
      return;
    }
    setLocating(true);
    // El permiso se pide en este momento, al pulsar el botón, nunca al abrir la app (UX §9).
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        setPoint(pos.coords.latitude, pos.coords.longitude, "GPS", pos.coords.accuracy);
        map.current?.flyTo({ center: [pos.coords.longitude, pos.coords.latitude], zoom: 17 });
      },
      () => {
        setLocating(false);
        setMessage({ kind: "warning", text: "No pudimos usar tu ubicación. No pasa nada: marca el lugar tocando el mapa." });
      },
      { enableHighAccuracy: true, timeout: 15_000, maximumAge: 60_000 },
    );
  };

  const nudge = (dNorth: number, dEast: number) => {
    const base = marker.current?.getLngLat() ?? { lat: START[1], lng: START[0] };
    const lat = base.lat + (dNorth * STEP_M) / METERS_PER_DEGREE;
    const lon = base.lng + (dEast * STEP_M) / (METERS_PER_DEGREE * Math.cos((base.lat * Math.PI) / 180));
    setPoint(lat, lon, sourceRef.current === "MANUAL" ? "MANUAL" : "GPS_ADJUSTED");
    map.current?.panTo([lon, lat]);
  };

  return (
    <div className="space-y-4">
      <Button onClick={useGps} disabled={locating}>
        <span aria-hidden="true" className="mr-2">📍</span>
        {locating ? "Buscando tu ubicación…" : "Usar mi ubicación"}
      </Button>
      <p className="text-lg">O toca el mapa para marcar el lugar. Puedes arrastrar el punto rojo para corregirlo.</p>
      <div
        ref={container}
        role="application"
        aria-label="Mapa para marcar dónde está la basura"
        className="h-80 w-full overflow-hidden rounded-xl border-2 border-gray-300"
      />
      {/* Alternativa sin arrastrar (teclado, lector de pantalla, motricidad fina). */}
      <fieldset className="rounded-xl border-2 border-gray-300 p-3">
        <legend className="px-1 text-lg font-semibold">Mover el punto {STEP_M} metros</legend>
        <div className="grid grid-cols-3 gap-2">
          <span />
          <Button variant="secondary" onClick={() => nudge(1, 0)}>Norte ↑</Button>
          <span />
          <Button variant="secondary" onClick={() => nudge(0, -1)}>← Oeste</Button>
          <Button variant="secondary" onClick={() => nudge(0, 0)} aria-label="Marcar el centro actual">Aquí</Button>
          <Button variant="secondary" onClick={() => nudge(0, 1)}>Este →</Button>
          <span />
          <Button variant="secondary" onClick={() => nudge(-1, 0)}>Sur ↓</Button>
          <span />
        </div>
      </fieldset>
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <Button onClick={props.onNext} disabled={!hasPoint || !place?.reporting_enabled}>Continuar</Button>
      <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
    </div>
  );
}
