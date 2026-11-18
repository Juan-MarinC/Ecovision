import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Alta obligatoria del segundo factor para un ADMIN que aún no lo tiene (API simulada). */

async function expectAccessible(page: Page) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  expect(results.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
}

test("un ADMIN sin TOTP debe configurarlo antes de usar el panel", async ({ page }) => {
  let enabled = false;
  let confirmed: unknown = null;
  await page.addInitScript(() => sessionStorage.setItem("ev-admin-csrf", "csrf-e2e"));
  await page.route("**/api/v1/admin/auth/me", (r) =>
    r.fulfill({ json: { id: "u", email: "admin@example.org", roles: [{ role: "ADMIN", territory_id: null, organization_id: null }], mfa_enabled: enabled, mfa_required: true } }),
  );
  await page.route("**/api/v1/admin/auth/mfa/setup", (r) =>
    r.fulfill({ json: { manual_key: "GEZD GNBV GY3T QOJQ", otpauth_uri: "otpauth://totp/EcoVision?secret=GEZDGNBVGY3TQOJQ" } }),
  );
  await page.route("**/api/v1/admin/auth/mfa/confirm", (r) => {
    confirmed = r.request().postDataJSON();
    enabled = true;
    return r.fulfill({ status: 204 });
  });
  await page.route("**/api/v1/admin/analytics/dashboard", (r) => r.fulfill({ json: { as_of: "2026-11-18T12:00:00Z", indicators: [], recent_reports: [] } }));

  await page.goto("/admin/");
  await expect(page.getByRole("heading", { name: "Protege tu cuenta con un segundo factor" })).toBeFocused();
  await expect(page.getByRole("navigation", { name: "Secciones" })).toHaveCount(0); // el panel no está disponible
  await expectAccessible(page);

  await page.getByRole("button", { name: "Empezar" }).click();
  await expect(page.getByLabel("Clave de configuración")).toHaveText("GEZD GNBV GY3T QOJQ");
  await expectAccessible(page);
  await page.getByLabel("Código de la app").fill("123456");
  await page.getByRole("button", { name: "Activar segundo factor" }).click();

  await expect(page.getByRole("heading", { name: "Resumen" })).toBeVisible();
  expect(confirmed).toEqual({ code: "123456" });
});
