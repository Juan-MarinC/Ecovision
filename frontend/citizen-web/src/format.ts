/** Fechas en español de Colombia para las fichas públicas. */

const DATE = new Intl.DateTimeFormat("es-CO", { dateStyle: "long" });
const DATE_TIME = new Intl.DateTimeFormat("es-CO", { dateStyle: "long", timeStyle: "short" });

/** «10 de noviembre de 2026». */
export const longDate = (iso: string) => DATE.format(new Date(iso));

/** «10 de noviembre de 2026, 10:00 p. m.», con la hora sin partir entre líneas. */
export const longDateTime = (iso: string) => DATE_TIME.format(new Date(iso)).replace(/\s([ap])\.\s?m\./, "\u00a0$1.\u00a0m.");
