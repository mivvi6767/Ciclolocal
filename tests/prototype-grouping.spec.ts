import { expect, test } from "@playwright/test";

const mobile = process.env.PLAYWRIGHT_PROTOTYPE_MOBILE_URL;
test.skip(!mobile, "Point this test at the local prototype build connected to the Foemi catalogue.");

test("Foemi variants, offers and prices are accessible under one card on mobile and desktop", async ({ page }) => {
  const kit = /Kit de toallas de tela mixtas/;
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(new URL("?lang=en", mobile).href);
  await page.getByRole("button", { name: /^(Browse|Explore|Catalogue)$/ }).click();
  await expect(page.getByRole("heading", { name: kit })).toHaveCount(1);
  const card = page.getByRole("heading", { name: kit }).locator("..");
  await card.getByRole("button", { name: "Details and offers" }).click();
  const variants = page.getByRole("combobox", { name: "Variant" });
  await expect(variants.locator("option")).toHaveCount(13);
  await variants.selectOption({ index: 1 });
  await expect(page.getByRole("button", { name: "Open source listing" })).toBeVisible();
  const priceResponse = page.waitForResponse((response) => response.url().endsWith("/price-history") && response.ok());
  await page.getByRole("button", { name: "Price history" }).click();
  expect((await (await priceResponse).json()).length).toBeGreaterThanOrEqual(2);
  await expect(card.getByText(/CRC/).last()).toBeVisible();
  await expect(page.getByText("Price history is unavailable.")).toHaveCount(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);

  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(new URL("?lang=es", mobile).href);
  await page.getByRole("button", { name: /^(Explorar|Catálogo)$/ }).click();
  await expect(page.getByRole("heading", { name: kit })).toHaveCount(1);
});
