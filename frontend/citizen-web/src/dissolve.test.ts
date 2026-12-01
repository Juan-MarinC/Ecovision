import { describe, expect, it } from "vitest";
import { contours, makeField, paperPath } from "./dissolve";

describe("disolución orgánica", () => {
  const f = makeField(390, 844);

  it("fuerza los extremos: papel entero en 0 y ausente en 1", () => {
    expect(paperPath(f, 0)).toBe("M0 0H390V844H0Z");
    expect(paperPath(f, 1)).toBeNull();
  });

  it("al empezar no hay huecos y a mitad de recorrido sí, todos cerrados", () => {
    expect(contours(f, 1.3 - 1.6 * 0.02)).toHaveLength(0);
    const mid = contours(f, 1.3 - 1.6 * 0.5);
    expect(mid.length).toBeGreaterThan(0);
    for (const loop of mid) expect(loop.length).toBeGreaterThanOrEqual(3);
  });

  it("el hueco crece con el progreso (se abre de abajo hacia arriba)", () => {
    // Área encerrada por los contornos (fórmula del lazo); crece de forma monótona con el progreso.
    const area = (p: number) =>
      contours(f, 1.3 - 1.6 * p).reduce((sum, loop) => {
        let a = 0;
        for (let k = 0; k < loop.length; k++) {
          const [x1, y1] = loop[k], [x2, y2] = loop[(k + 1) % loop.length];
          a += x1 * y2 - x2 * y1;
        }
        return sum + Math.abs(a) / 2;
      }, 0);
    expect(area(0.3)).toBeLessThan(area(0.6));
    expect(area(0.6)).toBeLessThan(area(0.9));
  });
});
