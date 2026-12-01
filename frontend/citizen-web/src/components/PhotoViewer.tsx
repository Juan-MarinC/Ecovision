import { useRef, useState } from "react";
import { Icon } from "./icons";

/** Evidencia con «Ver foto completa» (técnica TABLE, docs/design-research): la miniatura recorta solo para
 * presentar; el diálogo muestra la imagen íntegra, sin filtros, y se abre desde el botón que la pide. */

type Box = Pick<DOMRect, "top" | "right" | "bottom" | "left">;

/** clip-path que recorta `to` hasta el rectángulo de `from` (ambos en coordenadas del viewport). */
export function apertureInset(from: Box, to: Box) {
  return `inset(${from.top - to.top}px ${to.right - from.right}px ${to.bottom - from.bottom}px ${from.left - to.left}px round 4px)`;
}

function aperture(el: HTMLElement, origin: HTMLElement, opening: boolean) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !el.animate) return Promise.resolve();
  const frames = [{ clipPath: apertureInset(origin.getBoundingClientRect(), el.getBoundingClientRect()) }, { clipPath: "inset(0px round 0px)" }];
  return el.animate(opening ? frames : frames.reverse(), { duration: 420, easing: "cubic-bezier(.7, 0, .2, 1)" }).finished.then(() => undefined);
}

export function PhotoViewer({ src, alt }: { src: string; alt: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const button = useRef<HTMLButtonElement>(null);
  const [shown, setShown] = useState(false); // la imagen grande solo existe con el diálogo abierto (no se duplica)
  const open = () => {
    const d = dialog.current as HTMLDialogElement;
    setShown(true);
    d.showModal();
    void aperture(d, button.current as HTMLButtonElement, true);
  };
  const close = async () => {
    const d = dialog.current as HTMLDialogElement;
    await aperture(d, button.current as HTMLButtonElement, false);
    d.close();
  };
  return (
    <figure className="photo-thumb">
      <img src={src} alt={alt} loading="lazy" />
      <button ref={button} type="button" className="ev-control ev-secondary justify-self-start" aria-haspopup="dialog" onClick={open}>
        Ver foto completa
      </button>
      <dialog
        ref={dialog}
        className="photo-full"
        aria-label={`${alt}, completa`}
        onCancel={(e) => {
          e.preventDefault(); // Escape: cerrar con la misma apertura, al revés
          void close();
        }}
        onClose={() => {
          setShown(false);
          button.current?.focus();
        }}
      >
        <div className="photo-full-inner">
          <div className="photo-full-top">
            <p>{alt}</p>
            <button type="button" className="ev-control ev-secondary" onClick={() => void close()}>
              <Icon name="close" className="h-5 w-5" />Cerrar
            </button>
          </div>
          {shown && <img src={src} alt={`${alt}, completa y sin recortes`} />}
        </div>
      </dialog>
    </figure>
  );
}
