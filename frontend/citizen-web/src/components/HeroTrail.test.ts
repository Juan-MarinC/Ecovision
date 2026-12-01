import { describe, expect, it } from "vitest";
import { trailOffset } from "./HeroTrail";

describe("frase sobre la curva", () => {
  it("es función del progreso y fuerza los extremos", () => {
    expect(trailOffset(100, 800)).toBe(-20); // la portada aún no ha empezado a salir
    expect(trailOffset(-400, 800)).toBe(0);
    expect(trailOffset(-2000, 800)).toBe(20); // ya pasó: no sigue avanzando
  });
});
