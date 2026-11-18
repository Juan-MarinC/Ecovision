import { useState } from "react";
import type { ApiError } from "./api";

export type Notice = { kind: "info" | "error" | "warning"; text: string };

/** Ejecuta una acción del panel, recarga y solo entonces avisa: el mensaje nunca convive con
 * un estado desactualizado. Un conflicto de versión se explica en lenguaje claro. */
export function useActions(reload: () => Promise<unknown>, conflict: string) {
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<Notice | null>(null);

  const act = async (fn: () => Promise<unknown>, done: string) => {
    setBusy(true);
    let next: Notice;
    try {
      await fn();
      next = { kind: "info", text: done };
    } catch (e) {
      const err = e as ApiError;
      next = err.code === "VERSION_CONFLICT" ? { kind: "warning", text: conflict } : { kind: "error", text: err.message };
    }
    await reload();
    setNotice(next);
    setBusy(false);
  };

  return { busy, notice, setNotice, act };
}
