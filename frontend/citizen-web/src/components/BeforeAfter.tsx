import { type CSSProperties, useState } from "react";

/** Antes y después de una limpieza (MOTION_RESEARCH §7, idea de TIDAL LENS en versión propia y sin WebGL):
 * la foto de «después» se recorta sobre la de «antes» y un control deslizante nativo mueve el corte.
 * El `input range` cubre toda la imagen: se arrastra con el dedo o el ratón y se mueve con las flechas del teclado. */
export function BeforeAfter({ before, after }: { before: string; after: string }) {
  const [split, setSplit] = useState(50);
  return (
    <figure className="before-after">
      <div className="before-after-frame" style={{ "--split": `${split}%` } as CSSProperties}>
        <img src={before} alt="Antes de la limpieza" loading="lazy" />
        <img src={after} alt="Después de la limpieza" loading="lazy" className="before-after-after" />
        <span aria-hidden="true" className="before-after-handle" />
        <span aria-hidden="true" className="before-after-tag left-2">Antes</span>
        <span aria-hidden="true" className="before-after-tag right-2">Después</span>
        <input
          type="range"
          min={0}
          max={100}
          value={split}
          onChange={(e) => setSplit(Number(e.target.value))}
          aria-label="Comparar antes y después: mueve para ver más de cada foto"
          aria-valuetext={`${100 - split} % de la foto de después`}
          className="before-after-range"
        />
      </div>
      <figcaption className="mt-2 text-base text-muted">Desliza para comparar el lugar antes y después de la limpieza.</figcaption>
    </figure>
  );
}
