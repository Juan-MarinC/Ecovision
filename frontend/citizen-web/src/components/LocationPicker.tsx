import { Icon } from "./icons";
import { Map as MapLibre, Marker, NavigationControl } from "maplibre-gl";
import { useEffect, useRef, useState } from "react";
import { ApiError, locate, type Place } from "../api";
import { baseStyle, ensureMapSetup, START } from "../map";
import { Alert, Button } from "./ui";

const STEP_M = 10; // cuánto mueve el punto cada botón de flecha
const METERS_PER_DEGREE = 111_320;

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
    ensureMapSetup();
    const initial: [number, number] = props.lat !== null && props.lon !== null ? [props.lon, props.lat] : START;
    const m = new MapLibre({ container: container.current as HTMLDivElement, style: baseStyle(), center: initial, zoom: 16 });
    m.addControl(new NavigationControl({ showCompass: false }), "top-right");
    const mk = new Marker({ draggable: true, color: "#183d32" }).setLngLat(initial).addTo(m);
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
        <Icon name="pin" />
        {locating ? "Buscando tu ubicación…" : "Usar mi ubicación"}
      </Button>
      <p className="text-muted">O toca el mapa donde está la basura. Si el punto quedó corrido, arrástralo.</p>
      <div
        ref={container}
        role="application"
        aria-label="Mapa para marcar dónde está la basura"
        className="h-[22rem] w-full overflow-hidden rounded border-2 border-control"
      />
      {/* Alternativa sin arrastrar (teclado, lector de pantalla, motricidad fina). */}
      <details className="ev-disclosure always rounded bg-surface px-4">
        <summary>¿Te cuesta arrastrar? Mueve el punto con botones</summary>
      <fieldset className="pb-4">
        <legend className="sr-only">Mover el punto {STEP_M} metros</legend>
        <p className="mb-3 text-muted">Cada toque lo mueve {STEP_M} metros.</p>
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
      </details>
      {message && <Alert kind={message.kind}>{message.text}</Alert>}
      <div className="actions">
        <Button onClick={props.onNext} disabled={!hasPoint || !place?.reporting_enabled}>Continuar</Button>
        <Button variant="secondary" onClick={props.onBack}>Atrás</Button>
      </div>
    </div>
  );
}
