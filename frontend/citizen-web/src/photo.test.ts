import { afterEach, expect, test, vi } from "vitest";
import { compressPhoto, UNREADABLE_PHOTO } from "./photo";

afterEach(() => vi.unstubAllGlobals());

test("un archivo que no es imagen se rechaza en el dispositivo, antes de seguir con el reporte", async () => {
  vi.stubGlobal("createImageBitmap", () => Promise.reject(new DOMException("no decodifica", "InvalidStateError")));
  await expect(compressPhoto(new Blob(["texto"], { type: "image/jpeg" }))).rejects.toThrow(UNREADABLE_PHOTO);
});
