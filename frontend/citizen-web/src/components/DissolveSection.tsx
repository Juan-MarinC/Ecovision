import { type ReactNode, useEffect, useRef, useState } from "react";
import { type Field, makeField, paperPath } from "../dissolve";

const PATH_OK = typeof CSS !== "undefined" && CSS.supports("clip-path", 'path(evenodd, "M0 0H1V1Z")');

/** Sección de la portada: un «papel» con texto que, al hacer scroll, se abre con borde orgánico sobre una foto.
 * El progreso sale de la posición del recorrido (0 a 1) y es reversible: no hay reproducción automática,
 * así que no necesita botón de pausa (WCAG 2.2.2). Movimiento reducido: texto y foto, uno tras otro, sin efecto.
 * Navegador sin `path()` en clip-path: barrido recto desde abajo. */
export function DissolveSection({ paper, photo, caption }: { paper: ReactNode; photo: ReactNode; caption: ReactNode }) {
  const [still] = useState(() => matchMedia("(prefers-reduced-motion: reduce)").matches);
  const runway = useRef<HTMLDivElement>(null);
  const stage = useRef<HTMLDivElement>(null);
  const sheet = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (still) return;
    const run = runway.current as HTMLDivElement, st = stage.current as HTMLDivElement, el = sheet.current as HTMLDivElement;
    let field: Field | null = null;
    let frame = 0, last = -1, visible = false;
    const render = () => {
      frame = 0;
      const r = run.getBoundingClientRect();
      const p = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - st.clientHeight)));
      if (Math.abs(p - last) < 0.002) return; // nada que redibujar
      last = p;
      if (!PATH_OK) {
        el.style.clipPath = `inset(0 0 ${(p * 100).toFixed(1)}% 0)`;
        return;
      }
      field ??= makeField(st.clientWidth, st.clientHeight);
      const d = paperPath(field, p);
      // Al final se recorta del todo (no `visibility`): el texto sigue disponible para el lector de pantalla.
      el.style.clipPath = d ? `path(evenodd, "${d}")` : "inset(0 0 100% 0)";
    };
    const schedule = () => {
      if (visible && !frame) frame = requestAnimationFrame(render);
    };
    // Solo trabaja mientras la sección está en pantalla.
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      schedule();
    });
    const ro = new ResizeObserver(() => {
      field = null;
      last = -1;
      schedule();
    });
    io.observe(run);
    ro.observe(st);
    addEventListener("scroll", schedule, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      io.disconnect();
      ro.disconnect();
      removeEventListener("scroll", schedule);
    };
  }, [still]);

  if (still)
    return (
      <div className="dissolve-still">
        <div className="dissolve-paper-content">{paper}</div>
        <figure className="dissolve-figure">
          {photo}
          <figcaption>{caption}</figcaption>
        </figure>
      </div>
    );

  return (
    <div ref={runway} className="dissolve-runway">
      <div ref={stage} className="dissolve-stage">
        <figure className="dissolve-figure">
          {photo}
          <figcaption>{caption}</figcaption>
        </figure>
        <div ref={sheet} className="dissolve-paper">
          <div className="dissolve-paper-content">{paper}</div>
        </div>
      </div>
    </div>
  );
}
