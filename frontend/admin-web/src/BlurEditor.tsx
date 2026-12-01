import { type PointerEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { moderatePhoto, type PhotoStatus } from "./api";
import { Button } from "./ui";

/** Zonas a borrar en la versión pública de una foto (rostros, placas, interiores de vivienda).
 * El servidor las borra de forma irreversible (ADR-0011); aquí solo se marcan, en fracciones de la
 * foto (0 a 1). Tres formas de marcar, para no depender de arrastrar (WCAG 2.5.7) ni del ratón
 * (WCAG 2.1.1): arrastrar, tocar dos esquinas, o «Agregar zona» y moverla con el teclado. */

export type Region = { x: number; y: number; w: number; h: number };
type P = { x: number; y: number };

export const MAX_REGIONS = 20; // igual que el servidor (MAX_BLUR_REGIONS)
const MIN = 0.02; // lado mínimo: una zona siempre se puede ver y tocar
const STEP = 0.01;
const clamp = (v: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
const round = (v: number) => Math.round(v * 10000) / 10000;

/** Rectángulo entre dos puntos, dentro de la foto y con el lado mínimo. */
export function rectFrom(a: P, b: P): Region {
  const w = Math.max(MIN, Math.abs(a.x - b.x));
  const h = Math.max(MIN, Math.abs(a.y - b.y));
  const x = clamp(Math.min(a.x, b.x), 0, 1 - w);
  const y = clamp(Math.min(a.y, b.y), 0, 1 - h);
  return { x: round(x), y: round(y), w: round(w), h: round(h) };
}

/** Mueve la zona, o cambia su tamaño, sin sacarla de la foto. */
export function nudge(r: Region, dx: number, dy: number, resize: boolean): Region {
  if (resize) return { ...r, w: round(clamp(r.w + dx, MIN, 1 - r.x)), h: round(clamp(r.h + dy, MIN, 1 - r.y)) };
  return { ...r, x: round(clamp(r.x + dx, 0, 1 - r.w)), y: round(clamp(r.y + dy, 0, 1 - r.h)) };
}

const ARROWS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
const box = (r: Region) => ({ left: `${r.x * 100}%`, top: `${r.y * 100}%`, width: `${r.w * 100}%`, height: `${r.h * 100}%` });

export function BlurEditor({ src, alt, regions, onChange }: { src: string; alt: string; regions: Region[]; onChange: (r: Region[]) => void }) {
  const frame = useRef<HTMLDivElement>(null);
  const buttons = useRef<(HTMLButtonElement | null)[]>([]);
  const [drag, setDrag] = useState<{ start: P; now: P } | null>(null);
  const [corner, setCorner] = useState<P | null>(null); // primera esquina del modo de dos toques
  const [focus, setFocus] = useState<number | null>(null);
  useEffect(() => {
    if (focus !== null) buttons.current[focus]?.focus();
  }, [focus, regions.length]);

  const full = regions.length >= MAX_REGIONS;
  const add = (r: Region) => {
    if (full) return;
    onChange([...regions, r]);
    setFocus(regions.length);
  };
  const at = (e: PointerEvent): P => {
    const b = (frame.current as HTMLDivElement).getBoundingClientRect();
    return { x: clamp((e.clientX - b.left) / b.width), y: clamp((e.clientY - b.top) / b.height) };
  };

  return (
    <div className="space-y-2">
      <p id="blur-help" className="text-sm">
        Marca cada rostro, placa o interior de vivienda: arrastra sobre la foto, toca dos esquinas opuestas, o usa «Agregar zona»
        y muévela con las flechas (Mayús + flechas cambia el tamaño; Suprimir la quita).
      </p>
      <div
        ref={frame}
        className="relative cursor-crosshair touch-none select-none"
        onPointerDown={(e) => {
          if (full || (e.target as HTMLElement).closest("button")) return;
          e.currentTarget.setPointerCapture(e.pointerId);
          const p = at(e);
          setDrag({ start: p, now: p });
        }}
        onPointerMove={(e) => drag && setDrag({ ...drag, now: at(e) })}
        onPointerUp={(e) => {
          if (!drag) return;
          const p = at(e);
          const moved = Math.abs(p.x - drag.start.x) > 0.015 || Math.abs(p.y - drag.start.y) > 0.015;
          if (moved) add(rectFrom(drag.start, p));
          else if (corner) {
            add(rectFrom(corner, p));
            setCorner(null);
          } else setCorner(p);
          setDrag(null);
        }}
      >
        <img src={src} alt={alt} draggable={false} className="block w-full rounded-lg border" />
        {regions.map((r, i) => (
          <button
            key={i}
            ref={(el) => {
              buttons.current[i] = el;
            }}
            type="button"
            aria-label={`Zona ${i + 1} de ${regions.length}`}
            aria-describedby="blur-help"
            className="absolute cursor-move border-2 border-dashed border-white bg-black/25 backdrop-blur-md"
            style={box(r)}
            onKeyDown={(e) => {
              if (e.key === "Delete" || e.key === "Backspace") {
                e.preventDefault();
                onChange(regions.filter((_, j) => j !== i));
                setFocus(regions.length > 1 ? Math.max(0, i - 1) : null);
                return;
              }
              const dir = ARROWS[e.key];
              if (!dir) return;
              e.preventDefault();
              onChange(regions.map((z, j) => (j === i ? nudge(z, dir[0] * STEP, dir[1] * STEP, e.shiftKey) : z)));
            }}
          />
        ))}
        {drag && <div className="pointer-events-none absolute border-2 border-white bg-white/30" style={box(rectFrom(drag.start, drag.now))} />}
        {corner && (
          <span
            className="pointer-events-none absolute h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white ring-2 ring-black"
            style={{ left: `${corner.x * 100}%`, top: `${corner.y * 100}%` }}
          />
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" disabled={full} onClick={() => add({ x: 0.4, y: 0.4, w: 0.2, h: 0.2 })}>
          Agregar zona
        </Button>
        {regions.length > 0 && (
          <Button variant="secondary" onClick={() => onChange([])}>
            Quitar todas las zonas
          </Button>
        )}
      </div>
      <p role="status" className="text-sm">
        {regions.length === 0 ? "Ninguna zona marcada." : regions.length === 1 ? "1 zona marcada." : `${regions.length} zonas marcadas.`}
        {corner && " Ahora toca la esquina opuesta."}
        {full && ` Máximo ${MAX_REGIONS} zonas por foto.`}
      </p>
    </div>
  );
}

type Photo = { id: string; url: string; moderation_status: PhotoStatus };
type Act = (fn: () => Promise<unknown>, done: string) => Promise<void>;
const zones = (n: number) => (n === 1 ? "1 zona desenfocada" : `${n} zonas desenfocadas`);

/** Foto en moderación: aprobarla (con o sin zonas borradas) o, si ya es pública, volver a publicarla
 * con zonas nuevas (p. ej., si una persona pide que la quiten). Los botones de rechazo van en `children`. */
export function ModeratedPhoto({ photo, alt, caption, busy, act, approveLabel, className = "", children }: {
  photo: Photo;
  alt: string;
  caption: ReactNode;
  busy: boolean;
  act: Act;
  approveLabel: string;
  className?: string;
  children?: ReactNode;
}) {
  const [editing, setEditing] = useState(false);
  const [regions, setRegions] = useState<Region[]>([]);
  const status = photo.moderation_status;
  const publish = async (done: string) => {
    await act(() => moderatePhoto(photo.id, "APPROVE", regions), done);
    setEditing(false);
    setRegions([]);
  };
  return (
    <li className={`flex flex-col items-start gap-2 ${editing ? "col-span-full" : ""} ${className}`}>
      {editing ? (
        <BlurEditor src={photo.url} alt={alt} regions={regions} onChange={setRegions} />
      ) : (
        <img src={photo.url} alt={alt} className="w-full rounded-lg border" />
      )}
      <p className="flex-1">{caption}</p>
      {status === "APPROVED" && editing && (
        // La foto de arriba es el original privado: lo ya borrado no se ve aquí, pero el servidor lo conserva.
        <p className="text-sm">
          Las zonas que ya se desenfocaron en la versión publicada se mantienen. Aquí solo marcas las nuevas.
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        {status === "PENDING" && (
          <Button disabled={busy} onClick={() => publish(regions.length ? `Foto aprobada con ${zones(regions.length)}: ya es pública.` : "Foto aprobada: ya es pública.")}>
            {regions.length ? `${approveLabel} con ${zones(regions.length)}` : approveLabel}
          </Button>
        )}
        {status === "APPROVED" && editing && (
          <Button disabled={busy || regions.length === 0} onClick={() => publish(`Publicamos otra versión con ${zones(regions.length)}.`)}>
            Volver a publicar con {zones(regions.length)}
          </Button>
        )}
        {status !== "REJECTED" && (
          <Button variant="secondary" disabled={busy} aria-expanded={editing} onClick={() => {
              setEditing(!editing);
              setRegions([]); // cerrar descarta lo marcado: nunca se aprueba con zonas que no se ven
            }}>
            {editing ? "Cerrar desenfoque" : status === "APPROVED" ? "Desenfocar y volver a publicar" : "Desenfocar zonas"}
          </Button>
        )}
        {children}
      </div>
    </li>
  );
}
