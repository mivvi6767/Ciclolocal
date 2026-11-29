import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

const preview = process.env.PLAYWRIGHT_MARKET_DEMO_URL;
test.skip(!preview, "Point this check at the fictional market demo.");

test("business users compare prices, change map measures and export a saved report", async ({ page }) => {
  await page.goto(new URL("en/business/", preview).href);
  const navigation = page.getByRole("navigation", { name: "Business workspace" });
  await navigation.getByRole("button", { name: "Competitive pricing" }).click();
  const offers = page.getByRole("table", { name: "Current offers" });
  await expect(offers.getByText("Puesto Brisa Demo")).toBeVisible();
  await expect(offers.getByText("Puesto Mareta Demo")).toBeVisible();
  await page.locator("summary").filter({ hasText: "Price history" }).click();
  await expect(page.getByRole("table", { name: "Price history" })).toBeVisible();
  await page.getByRole("button", { name: "Save report", exact: true }).click();
  await expect(page.getByText(/Report saved/).first()).toBeVisible();
  await navigation.getByRole("button", { name: "Reports and saved plans" }).click();
  await page.getByRole("button", { name: "Open report", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: /Saved snapshot.*Retailer price comparison/ })).toBeVisible();
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  const path = await (await downloaded).path();
  expect(await readFile(path!, "utf8")).toMatch(/,price,[^,]+,median,[^,]+,CRC/);

  await navigation.getByRole("button", { name: "Geographic intelligence" }).click();
  await expect(page.getByRole("table", { name: "Demand and observed coverage by area" })).toBeVisible();
  await page.getByRole("combobox", { name: "Map measure" }).selectOption("requests");
  await expect(page.getByRole("button", { name: /Santa Cruz · Recorded requests/ })).toBeVisible();
  await page.getByRole("combobox", { name: "Country", exact: true }).selectOption("GT");
  await expect(page.getByRole("table", { name: "Demand and observed coverage by area" })).toContainText("Guatemala");
  await expect(page.getByRole("table", { name: "Demand and observed coverage by area" })).not.toContainText("Santa Cruz");
});
