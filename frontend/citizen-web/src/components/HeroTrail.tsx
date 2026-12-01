import { useEffect, useRef } from "react";

/** Frase sobre la curva (técnica ALPINE, docs/design-research/ANIMATION_SELECTION.md). Es decorativa: el sentido
 * está en el titular. Su desplazamiento es función del progreso del scroll de la portada (reversible, sin bucle
 * propio) y solo se recalcula mientras se ve. Con movimiento reducido queda quieta. */

const PHRASE = "la quebrada · la cuadra · el parque · la esquina · tu calle · ";

/** startOffset (%) para una sección cuyo borde superior está en `top` px del viewport y mide `height` px. */
export function trailOffset(top: number, height: number) {
  const p = Math.min(1, Math.max(0, -top / Math.max(1, height)));
  return -20 + 40 * p;
}

export function HeroTrail() {
  const svg = useRef<SVGSVGElement>(null);
  const path = useRef<SVGTextPathElement>(null);

  useEffect(() => {
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const el = svg.current as SVGSVGElement;
    const section = el.closest("section") ?? el;
    let visible = false;
    let raf = 0;
    const update = () => {
      raf = 0;
      const r = section.getBoundingClientRect();
      path.current?.setAttribute("startOffset", `${trailOffset(r.top, r.height)}%`);
    };
    const onScroll = () => {
      if (visible && !raf) raf = requestAnimationFrame(update);
    };
    // Al entrar en pantalla se recalcula: el último scroll pudo llegar antes que este aviso.
    const io = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      onScroll();
    });
    io.observe(el);
    addEventListener("scroll", onScroll, { passive: true });
    return () => {
      io.disconnect();
      removeEventListener("scroll", onScroll);
      cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <svg ref={svg} className="hero-trail" viewBox="0 0 1200 160" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">
      <path id="ev-trail" d="M-40 140 C 160 150, 300 60, 520 80 S 900 150, 1240 20" />
      {/* dy: la frase va sobre el trazo punteado, no encima de él. */}
      <text dy="-9">
        <textPath ref={path} href="#ev-trail" startOffset="-20%">{PHRASE.repeat(4)}</textPath>
      </text>
    </svg>
  );
}
