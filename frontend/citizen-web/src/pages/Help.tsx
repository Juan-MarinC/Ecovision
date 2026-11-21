import { Icon } from "../components/icons";
import { useEffect, useState } from "react";
import { type ApiError, getNeedsVerification, type MapItem } from "../api";
import { askPosition, ItemCard } from "../components/items";
import { Alert, Button, Heading } from "../components/ui";

/** Pantalla 5 (UX §4): lugares que necesitan una confirmación, sin datos de quien reportó. */
export function Help() {
  const [items, setItems] = useState<MapItem[] | null>(null);
  const [near, setNear] = useState<[number, number] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setItems(null);
    getNeedsVerification(near)
      .then((r) => setItems(r.items))
      .catch((e: ApiError) => setError(e.message));
  }, [near]);

  return (
    <div className="space-y-5">
      <Heading>Ayudar a mi comunidad</Heading>
      <p className="text-lg">
        Si pasas por alguno de estos lugares, cuéntanos si el problema sigue ahí o si ya lo limpiaron. Así el equipo sabe
        dónde revisar primero.
      </p>
      <Button
        variant="secondary"
        onClick={async () => {
          const p = await askPosition();
          if (p) setNear(p);
          else setError("No pudimos usar tu ubicación. Te mostramos primero los más antiguos.");
        }}
      >
        <Icon name="pin" />Ver los más cercanos a mí
      </Button>
      {error && <Alert kind="warning">{error}</Alert>}
      {items === null ? (
        <p role="status" className="text-lg">Buscando lugares…</p>
      ) : items.length === 0 ? (
        <p className="flex items-center gap-4 border-y border-brand-200 bg-brand-50 p-4 text-lg">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center text-brand-700">
            <Icon name="check" className="h-7 w-7" />
          </span>
          Por ahora no hay lugares que necesiten confirmación. ¡Gracias por ayudar!
        </p>
      ) : (
        <ul aria-label="Lugares que necesitan confirmación" className="space-y-3">
          {items.map((i) => (
            <ItemCard key={i.code} item={i} action="Confirmar cómo está" />
          ))}
        </ul>
      )}
    </div>
  );
}
