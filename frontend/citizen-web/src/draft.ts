/** Borrador del reporte en IndexedDB (UX §9: no perder datos ante un error recuperable).
 * Guarda también la foto (Blob), que no cabe en localStorage. Todo queda en el dispositivo. */

export type Draft = {
  category: string | null;
  subtype: string | null;
  photo: Blob | null;
  lat: number | null;
  lon: number | null;
  source: "GPS" | "MANUAL" | "GPS_ADJUSTED";
  accuracy: number | null;
  description: string;
  aiConsent: boolean;
  idempotencyKey: string;
  step: number;
};

export const emptyDraft = (): Draft => ({
  category: null,
  subtype: null,
  photo: null,
  lat: null,
  lon: null,
  source: "MANUAL",
  accuracy: null,
  description: "",
  aiConsent: false,
  idempotencyKey: crypto.randomUUID(),
  step: 1,
});

const DB = "ecovision";
const STORE = "drafts";
const KEY = "report";

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function run<T>(mode: IDBTransactionMode, op: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await open();
  return new Promise((resolve, reject) => {
    const req = op(db.transaction(STORE, mode).objectStore(STORE));
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

// Si IndexedDB no está disponible (navegación privada en algunos navegadores), el flujo sigue
// funcionando; solo se pierde la recuperación del borrador.
export const loadDraft = (): Promise<Draft | undefined> =>
  run<Draft | undefined>("readonly", (s) => s.get(KEY)).catch(() => undefined);
export const saveDraft = (d: Draft): Promise<unknown> => run("readwrite", (s) => s.put(d, KEY)).catch(() => undefined);
export const clearDraft = (): Promise<unknown> => run("readwrite", (s) => s.delete(KEY)).catch(() => undefined);
