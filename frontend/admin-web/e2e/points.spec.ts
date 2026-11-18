import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Puntos críticos, limpiezas y verificación con la API simulada. */

const ID = "01a1eccc-65a1-76a7-b0b7-bb1bf02b80c4";
const POINT = {
  id: ID, public_code: "PC-GFN4ADWZ", status: "CLEANUP_PENDING_VERIFICATION", version: 3, recurrence_count: 1,
  neighborhood: "Tejelo", lat: 6.305, lon: -75.569, opened_at: "2026-11-18T12:00:00Z", resolved_at: null,
  reports: [{ id: "01a1eccc-683a-759f-a6c8-f8b39098e75f", public_code: "EV-7K3M9Q2A", submitted_at: "2026-11-18T12:00:00Z" }],
  interventions: [{ id: "i1", status: "COMPLETED", organization_id: null, responsible_name: "JAC Tejelo", planned_date: null,
    started_at: "2026-11-18T13:00:00Z", completed_at: "2026-11-18T14:00:00Z", observations: "Se retiraron 3 m³", version: 3,
    photos: [{ id: "after-1", phase: "AFTER", url: "/admin/icon.svg", moderation_status: "PENDING" }] }],
  verifications: [],
  history: [{ from_status: null, to_status: "CONFIRMED", actor_type: "STAFF", reason_code: "OPENED", at: "2026-11-18T12:00:00Z" }],
};

async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
}

test("lista de puntos, ficha con limpiezas y verificación de limpieza", async ({ page }) => {
  let point = { ...POINT };
  const verifications: { body: unknown; ifMatch: string | undefined }[] = [];
  await page.addInitScript(() => sessionStorage.setItem("ev-admin-csrf", "csrf-e2e"));
  await page.route("**/api/v1/admin/auth/me", (r) => r.fulfill({ json: { id: "u", email: "moderador@example.org", roles: [] } }));
  await page.route("**/api/v1/admin/critical-points?**", (r) =>
    r.fulfill({ json: { next_cursor: null, items: [{ id: ID, public_code: POINT.public_code, status: point.status, recurrence_count: 1,
      neighborhood: "Tejelo", opened_at: POINT.opened_at, last_status_change_at: POINT.opened_at, cleanup_signals: 2 }] } }),
  );
  await page.route(`**/api/v1/admin/critical-points/${ID}`, (r) => r.fulfill({ json: point }));
  await page.route(`**/api/v1/admin/critical-points/${ID}/cleanup-verification`, (r) => {
    verifications.push({ body: r.request().postDataJSON(), ifMatch: r.request().headers()["if-match"] });
    point = { ...point, status: "RESOLVED", version: 4 };
    return r.fulfill({ json: { status: "RESOLVED", version: 4 } });
  });

  await page.goto("/admin/puntos");
  await expect(page.getByRole("heading", { name: "Puntos críticos" })).toBeFocused();
  await expect(page.getByText("2 vecinos dicen que parece limpio")).toBeVisible(); // RN-13
  await expectAccessible(page);

  await page.getByRole("link", { name: "PC-GFN4ADWZ" }).click();
  await expect(page.getByRole("heading", { name: /Punto crítico PC-GFN4ADWZ/ })).toBeFocused();
  await expect(page.getByText("Se retiraron 3 m³")).toBeVisible();
  await expect(page.getByText("Después, sin moderar (privada)")).toBeVisible();
  await expectAccessible(page);

  await page.getByRole("button", { name: "Aprobar limpieza" }).click();
  await expect(page.getByText("Limpieza verificada: el lugar queda en verde.")).toBeVisible();
  expect(verifications).toEqual([{ body: { decision: "APPROVED", evidence_media_ids: ["after-1"] }, ifMatch: '"3"' }]);
  await expect(page.getByRole("button", { name: "Aprobar limpieza" })).toHaveCount(0);
});
