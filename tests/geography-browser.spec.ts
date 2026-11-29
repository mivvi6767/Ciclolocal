import { expect, test } from "@playwright/test";

const web = process.env.PLAYWRIGHT_LIVE_WEB_URL;
const mobile = process.env.PLAYWRIGHT_LIVE_MOBILE_URL;
const retailer = process.env.PLAYWRIGHT_GEO_RETAILER_NAME ?? "Store browser";
test.skip(!web || !mobile || process.env.PLAYWRIGHT_GEO_FIXTURE !== "1", "Requires the isolated geography fixture.");

test("phone shows first-party branch distance and dashboard groups observed coverage", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(new URL("?lang=en", mobile).href);
  await page.getByRole("combobox", { name: "City or town" }).fill("Liberia");
  await page.getByRole("option", { name: /^Liberia, Guanacaste/ }).click();
  await page.getByRole("button", { name: "Explore my options" }).click();
  await expect(page.getByText(retailer, { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/km straight-line distance/).first()).toBeVisible();
  await page.getByRole("button", { name: "Look up nearby stores" }).click();
  await expect(page.getByRole("heading", { name: "Documented stores" })).toBeVisible();
  await expect(page.getByText("Store browser", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(new URL("en/business/", web).href);
  await page.getByLabel("Group coverage by", { exact: true }).selectOption("administrative_area_1");
  const coverage = page.getByRole("table", { name: "Demand and observed coverage by area" });
  await expect(coverage.getByRole("rowheader", { name: "Guanacaste" })).toBeVisible();
});
