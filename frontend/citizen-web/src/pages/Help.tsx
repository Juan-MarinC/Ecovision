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
      <Heading lead="Si pasas por alguno de estos lugares, cuéntanos si el problema sigue ahí o si ya lo limpiaron. Así el equipo sabe dónde revisar primero.">
        Confirma lugares de tu barrio
      </Heading>
      <Button
        variant="secondary"
        onClick={async () => {
          const p = await askPosition();
          if (p) setNear(p);
          else setError("No pudimos usar tu ubicación. Te mostramos primero los más antiguos.");
        }}
      >
        <Icon name="pin" />Ver primero los más cercanos
      </Button>
      {error && <Alert kind="warning">{error}</Alert>}
      {items === null ? (
        <p role="status">Buscando lugares…</p>
      ) : items.length === 0 ? (
        <p className="panel flex items-center gap-4">
          <Icon name="check" className="h-7 w-7 shrink-0 text-accent" />
          Por ahora ningún lugar necesita confirmación. Vuelve en unos días.
        </p>
      ) : (
        <ul aria-label="Lugares que necesitan confirmación" className="grid gap-3">
          {items.map((i) => (
            <ItemCard key={i.code} item={i} action="Confirmar cómo está" />
          ))}
        </ul>
      )}
    </div>
  );
}
