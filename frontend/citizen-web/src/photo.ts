/** Compresión en el dispositivo antes de subir: menos datos móviles y envíos más rápidos con
 * mala señal. El servidor vuelve a sanear la foto (ADR-0011); esto solo ahorra tráfico. */

export const MAX_SIDE = 1600;

export function scaledSize(width: number, height: number, max = MAX_SIDE): { width: number; height: number } {
  const ratio = Math.min(1, max / Math.max(width, height));
  return { width: Math.round(width * ratio), height: Math.round(height * ratio) };
}

export async function compressPhoto(file: Blob): Promise<Blob> {
  try {
    // imageOrientation aplica la rotación EXIF de la cámara antes de redibujar.
    const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    const { width, height } = scaledSize(bitmap.width, bitmap.height);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d")?.drawImage(bitmap, 0, 0, width, height);
    bitmap.close();
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
    return blob && blob.size < file.size ? blob : file;
  } catch {
    // Formatos que el navegador no decodifica (p. ej., HEIC fuera de Safari): se envía tal cual
    // y el servidor responde con un mensaje claro si no puede leerla.
    return file;
  }
}
