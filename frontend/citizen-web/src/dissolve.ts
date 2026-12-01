/** Disolución orgánica (docs/MOTION_RESEARCH.md §4.2 y §7): el «papel» de la portada se abre con un borde
 * irregular y deja ver la foto del barrio. Implementación propia y sin dependencias:
 * ruido de valor con semilla → campo escalar → contornos por marching squares → `clip-path: path(evenodd)`.
 * Puro y sin DOM: se prueba en src/dissolve.test.ts. */

const fract = (x: number) => x - Math.floor(x);
const hash = (x: number, y: number, seed: number) => fract(Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453);
const ease = (t: number) => t * t * (3 - 2 * t);

/** Ruido de valor coherente en [0, 1]: interpola los valores aleatorios fijos de las cuatro esquinas. */
function noise(x: number, y: number, seed: number): number {
  const xi = Math.floor(x), yi = Math.floor(y);
  const u = ease(x - xi), v = ease(y - yi);
  const a = hash(xi, yi, seed), b = hash(xi + 1, yi, seed);
  const c = hash(xi, yi + 1, seed), d = hash(xi + 1, yi + 1, seed);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}

/** Dos octavas, la segunda girada para que no se note la cuadrícula; resultado centrado en ≈0, rango ≈[-1, 1]. */
function organic(x: number, y: number, seed: number): number {
  const n = 0.65 * noise(x, y, seed) + 0.35 * noise(2.1 * (0.8 * x + 0.6 * y), 2.1 * (-0.6 * x + 0.8 * y), seed + 17);
  return Math.tanh((n - 0.5) / 0.22);
}

export type Field = { cols: number; rows: number; cell: number; width: number; height: number; base: Float32Array };

/** Campo base para un tamaño dado. Se calcula una vez por tamaño; cada fotograma solo cambia el umbral.
 * La rejilla sobresale una celda por cada lado para que los contornos se cierren fuera de la vista. */
export function makeField(width: number, height: number, seed = 1): Field {
  const cell = Math.max(12, Math.round(width / 90));
  const cols = Math.ceil(width / cell) + 3;
  const rows = Math.ceil(height / cell) + 3;
  const scale = 260 * Math.max(0.35, width / 1440);
  const base = new Float32Array(cols * rows);
  for (let j = 0; j < rows; j++)
    for (let i = 0; i < cols; i++) {
      const x = (i - 1) * cell, y = (j - 1) * cell;
      // Se abre de abajo hacia arriba (la ladera aparece desde el pie) con el borde irregular del ruido.
      base[j * cols + i] = y / height + 0.2 * organic(x / scale, y / scale, seed);
    }
  return { cols, rows, cell, width, height, base };
}

type Pt = [number, number];

/** Contornos cerrados donde el campo supera el umbral (las zonas que dejan ver la foto). */
export function contours(f: Field, threshold: number): Pt[][] {
  const { cols, rows, cell, base } = f;
  // El anillo exterior nunca es «hueco»: así todo contorno se cierra (fuera del área visible).
  const val = (i: number, j: number) => (i === 0 || j === 0 || i === cols - 1 || j === rows - 1 ? -1 : base[j * cols + i] - threshold);
  const pos = (i: number, j: number): Pt => [(i - 1) * cell, (j - 1) * cell];
  // Cada cruce vive en una arista de la rejilla: clave única → punto y vecinos (máximo dos).
  const points = new Map<number, Pt>();
  const links = new Map<number, number[]>();
  const hKey = (i: number, j: number) => (j * cols + i) * 2; // arista horizontal (i,j)→(i+1,j)
  const vKey = (i: number, j: number) => (j * cols + i) * 2 + 1; // arista vertical (i,j)→(i,j+1)
  const cross = (key: number, a: Pt, b: Pt, va: number, vb: number) => {
    if (!points.has(key)) {
      const t = va === vb ? 0.5 : Math.min(1, Math.max(0, va / (va - vb)));
      points.set(key, [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
    }
    return key;
  };
  const link = (a: number, b: number) => {
    links.set(a, [...(links.get(a) ?? []), b]);
    links.set(b, [...(links.get(b) ?? []), a]);
  };
  for (let j = 0; j < rows - 1; j++)
    for (let i = 0; i < cols - 1; i++) {
      const tl = val(i, j), tr = val(i + 1, j), br = val(i + 1, j + 1), bl = val(i, j + 1);
      const code = (tl > 0 ? 8 : 0) | (tr > 0 ? 4 : 0) | (br > 0 ? 2 : 0) | (bl > 0 ? 1 : 0);
      if (code === 0 || code === 15) continue;
      const T = () => cross(hKey(i, j), pos(i, j), pos(i + 1, j), tl, tr);
      const B = () => cross(hKey(i, j + 1), pos(i, j + 1), pos(i + 1, j + 1), bl, br);
      const L = () => cross(vKey(i, j), pos(i, j), pos(i, j + 1), tl, bl);
      const R = () => cross(vKey(i + 1, j), pos(i + 1, j), pos(i + 1, j + 1), tr, br);
      switch (code) {
        case 1: case 14: link(L(), B()); break;
        case 2: case 13: link(B(), R()); break;
        case 3: case 12: link(L(), R()); break;
        case 4: case 11: link(T(), R()); break;
        case 6: case 9: link(T(), B()); break;
        case 7: case 8: link(T(), L()); break;
        case 5: case 10: {
          // Punto de silla: decide la media del centro de la celda.
          const center = (tl + tr + br + bl) / 4 > 0;
          if ((code === 5) === center) { link(T(), L()); link(B(), R()); } else { link(T(), R()); link(L(), B()); }
        }
      }
    }
  const loops: Pt[][] = [];
  const seen = new Set<number>();
  for (const start of links.keys()) {
    if (seen.has(start)) continue;
    const loop: Pt[] = [];
    let prev = -1, cur = start;
    while (!seen.has(cur)) {
      seen.add(cur);
      loop.push(points.get(cur) as Pt);
      const next = (links.get(cur) ?? []).find((n) => n !== prev && !seen.has(n));
      if (next === undefined) break;
      prev = cur;
      cur = next;
    }
    if (loop.length >= 3) loops.push(loop);
  }
  return loops;
}

const r1 = (n: number) => Math.round(n * 10) / 10;

/** Trazado SVG del papel: rectángulo exterior menos los huecos, suavizados con cuadráticas entre puntos medios. */
export function paperPath(f: Field, progress: number): string | null {
  if (progress <= 0) return `M0 0H${f.width}V${f.height}H0Z`; // extremo forzado: papel entero
  if (progress >= 1) return null; // extremo forzado: papel fuera
  const threshold = 1.3 - 1.6 * progress;
  let d = `M0 0H${f.width}V${f.height}H0Z`;
  for (const loop of contours(f, threshold)) {
    const n = loop.length;
    const mid = (a: Pt, b: Pt): Pt => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    const m0 = mid(loop[n - 1], loop[0]);
    d += `M${r1(m0[0])} ${r1(m0[1])}`;
    for (let k = 0; k < n; k++) {
      const p = loop[k], m = mid(p, loop[(k + 1) % n]);
      d += `Q${r1(p[0])} ${r1(p[1])} ${r1(m[0])} ${r1(m[1])}`;
    }
    d += "Z";
  }
  return d;
}
