/** Compresión en el dispositivo antes de subir: menos datos móviles y envíos más rápidos con
 * mala señal. El servidor vuelve a sanear la foto (ADR-0011); esto solo ahorra tráfico. */

export const MAX_SIDE = 1600;

export function scaledSize(width: number, height: number, max = MAX_SIDE): { width: number; height: number } {
  const ratio = Math.min(1, max / Math.max(width, height));
  return { width: Math.round(width * ratio), height: Math.round(height * ratio) };
}

/** El navegador no puede abrir el archivo como imagen (no es una foto, o un formato que el servidor tampoco acepta). */
export const UNREADABLE_PHOTO = "No pudimos abrir ese archivo como foto. Elige una foto JPG, PNG o WebP.";

export async function compressPhoto(file: Blob): Promise<Blob> {
  let bitmap: ImageBitmap;
  try {
    // imageOrientation aplica la rotación EXIF de la cámara antes de redibujar.
    bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    // Mejor avisar aquí que después de marcar el lugar: el servidor solo acepta JPEG, PNG o WebP,
    // que todo navegador decodifica (Safari además convierte HEIC al redibujar).
    throw new Error(UNREADABLE_PHOTO);
  }
  try {
    const { width, height } = scaledSize(bitmap.width, bitmap.height);
    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    canvas.getContext("2d")?.drawImage(bitmap, 0, 0, width, height);
    bitmap.close();
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.85));
    // El original solo se conserva si pesa menos y el servidor lo acepta (un HEIC de Safari siempre se convierte).
    return blob && (blob.size < file.size || !/^image\/(jpeg|png|webp)$/.test(file.type)) ? blob : file;
  } catch {
    bitmap.close();
    return file; // sin canvas utilizable: se envía tal cual y el servidor la sanea
  }
}
