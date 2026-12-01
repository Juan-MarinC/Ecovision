import { type KeyboardEvent, useEffect, useRef, useState } from "react";
import { STATUS_COLORS } from "../status";

const STILL_MS = 6000;

export type Chapter = { label: string; color: string; text: string };

/** Secuencia de capítulos (MOTION_RESEARCH §4.4, idea de CHAPTER en versión propia): una barra por estado, la actual
 * se llena con el tiempo activo y al terminar pasa a la siguiente. Avanza solo mientras se ve, se detiene con el
 * cursor o el foco dentro y con el botón Pausar (WCAG 2.2.2). Con movimiento reducido no avanza sola.
 * Las flechas y los botones Anterior y Siguiente navegan; tocar una barra salta a ese estado. */
export function Chapters({ items, label }: { items: Chapter[]; label: string }) {
  const [still] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(still);
  const [hold, setHold] = useState(false); // cursor o foco dentro
  const box = useRef<HTMLDivElement>(null);
  const fills = useRef<(HTMLElement | null)[]>([]);
  const elapsed = useRef(0);

  const go = (i: number) => {
    elapsed.current = 0;
    setIndex((i + items.length) % items.length);
  };

  useEffect(() => {
    fills.current.forEach((f, k) => f && (f.style.width = k < index ? "100%" : k > index ? "0%" : `${(elapsed.current / STILL_MS) * 100}%`));
    if (paused || hold) return;
    let visible = false, frame = 0, last = 0;
    const tick = (t: number) => {
      if (visible && !document.hidden) {
        elapsed.current += last ? t - last : 0;
        const f = fills.current[index];
        if (f) f.style.width = `${Math.min(100, (elapsed.current / STILL_MS) * 100)}%`;
        if (elapsed.current >= STILL_MS) return go(index + 1);
      }
      last = t;
      frame = requestAnimationFrame(tick);
    };
    const io = new IntersectionObserver(([e]) => (visible = e.isIntersecting));
    io.observe(box.current as HTMLDivElement);
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      io.disconnect();
    };
  }, [index, paused, hold]);

  const onKey = (e: KeyboardEvent) => {
    if (e.key === "ArrowRight") go(index + 1);
    else if (e.key === "ArrowLeft") go(index - 1);
    else return;
    e.preventDefault();
  };

  const item = items[index];
  return (
    <div
      ref={box}
      role="group"
      aria-roledescription="secuencia"
      aria-label={label}
      className="chapters"
      onKeyDown={onKey}
      onPointerEnter={() => setHold(true)}
      onPointerLeave={() => setHold(false)}
      onFocus={() => setHold(true)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setHold(false)}
    >
      <div className="chapter-bars">
        {items.map((it, k) => (
          <button key={it.label} type="button" onClick={() => go(k)} aria-current={k === index ? "step" : undefined}
            aria-label={`${k + 1} de ${items.length}: ${it.label}`}>
            <span><i ref={(el) => void (fills.current[k] = el)} /></span>
          </button>
        ))}
      </div>
      <div className="chapter-body">
        <p className="text-base font-semibold text-muted">Estado {index + 1} de {items.length}</p>
        <h3 className="chapter-state">
          <span aria-hidden="true" style={{ backgroundColor: STATUS_COLORS[item.color] }} />
          {item.label}
        </h3>
        <p>{item.text}</p>
        <div className="chapter-controls">
          <button type="button" className="ev-control ev-secondary" onClick={() => go(index - 1)}>Anterior</button>
          <button type="button" className="ev-control ev-secondary" onClick={() => go(index + 1)}>Siguiente</button>
          {!still && (
            <button type="button" className="ev-control ev-ghost" onClick={() => setPaused(!paused)}>
              {paused ? "Reanudar" : "Pausar"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
