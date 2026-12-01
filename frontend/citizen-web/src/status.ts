/** Sin dependencias: lo usan la lista y las fichas, que no deben cargar MapLibre. */

/** Colores de estado sobre la interfaz oscura (paleta Guayacán, ≥ 7:1 sobre el fondo). Nunca van solos: siempre con texto.
 * Deben coincidir con --color-st-* de index.css. */
export const STATUS_COLORS: Record<string, string> = {
  yellow: "#e8b931",
  red: "#ff8a80",
  blue: "#82b1ff",
  green: "#7bd88f",
};

/** El mapa sigue claro: sus marcadores y su leyenda usan la variante para fondo claro (≥ 3,5:1 sobre el suelo del mapa). */
export const MAP_STATUS_COLORS: Record<string, string> = {
  yellow: "#a16207",
  red: "#b91c1c",
  blue: "#1d4ed8",
  green: "#15803d",
};

/** Estado sin color conocido: gris con contraste suficiente en cada superficie. */
export const NO_STATUS_COLOR = "#b3b9ae";
export const MAP_NO_STATUS_COLOR = "#4b5563";
