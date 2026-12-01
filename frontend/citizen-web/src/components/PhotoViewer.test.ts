import { describe, expect, it } from "vitest";
import { apertureInset } from "./PhotoViewer";

describe("apertura de la foto completa", () => {
  it("recorta el diálogo hasta el rectángulo del botón que lo abre", () => {
    const button = { top: 500, right: 300, bottom: 552, left: 100 };
    const screen = { top: 0, right: 390, bottom: 844, left: 0 };
    expect(apertureInset(button, screen)).toBe("inset(500px 90px 292px 100px round 4px)");
  });
});
