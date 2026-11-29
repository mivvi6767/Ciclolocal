import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";

const preview = process.env.PLAYWRIGHT_MARKET_DEMO_URL;
test.skip(!preview, "Point this check at the fictional market demo.");

test("reviewed market answer appears while optional AI is still pending", async ({ page }) => {
  let release = () => {};
  const pending = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/analytics/assistant", async (route) => {
    const input = route.request().postDataJSON();
    const answer = {
      text: "Reviewed pricing evidence.", basis: "Fictional demonstration, CR",
      next_action: "Check observation dates.", source_ids: [], sources: [], mode: "reviewed",
    };
    if (input.assist === false) {
      await route.fulfill({ json: { ...answer, ai_status: "ready" } });
    } else {
      await pending;
      await route.fulfill({ json: { ...answer, ai_status: "unavailable" } });
    }
  });
  try {
    await page.goto(new URL("en/business/", preview).href);
    await expect(page.getByText("Fictional baseline", { exact: true }).first()).toBeVisible();
    await page.getByRole("button", { name: "AI analyst", exact: true }).click();
    await page.getByLabel("Question about this market").fill("Which retailer had the lowest price?");
    await page.getByRole("button", { name: "Ask", exact: true }).click();
    await expect(page.getByText("Reviewed pricing evidence.")).toBeVisible();
    await expect(page.getByText("Writing an answer from the evidence…")).toBeVisible();
    release();
    await expect(page.getByText("AI answer unavailable.", { exact: false })).toBeVisible();
    await page.getByLabel("Question about this market").fill("Another question");
    await expect(page.getByText("Reviewed pricing evidence.")).toHaveCount(0);
  } finally {
    release();
  }
});

test("unrecognized input gets clarification and skips the provider", async ({ page }) => {
  await page.goto(new URL("en/business/", preview).href);
  await expect(page.getByText("Fictional baseline", { exact: true }).first()).toBeVisible();
  await page.getByRole("button", { name: "AI analyst", exact: true }).click();
  await page.getByLabel("Question about this market").fill("klsakslak");
  const result = page.waitForResponse((response) => response.url().endsWith("/analytics/assistant"));
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const response = await result;
  expect(response.request().postDataJSON().assist).toBe(false);
  expect(await response.json()).toMatchObject({ ai_status: "needs_clarification", ai_usage: null });
  await expect(page.getByRole("status").filter({ hasText: /Rephrase your question/ })).toBeVisible();
  await expect(page.getByRole("table", { name: "Requests by product type" })).toHaveCount(0);
  await expect(page.getByText("AI-written answer", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Which products are most requested?", exact: true }).click();
  await expect(page.getByLabel("Question about this market")).toHaveValue("Which products are most requested?");
  await expect(page.getByText(/Rephrase your question/)).toHaveCount(0);
});

test("business users compare prices, change map measures and export a saved report", async ({ page }) => {
  await page.goto(new URL("en/business/", preview).href);
  await expect(page.getByText("Fictional baseline", { exact: true }).first()).toBeVisible();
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

test("a locality question scopes the retailer map and groups fictional branch offers", async ({ page }) => {
  const errors: Error[] = [];
  page.on("pageerror", (error) => errors.push(error));
  await page.route("https://tile.openstreetmap.org/**", (route) => route.abort());
  await page.route("**/analytics/assistant", (route) => route.request().postDataJSON().assist ? route.abort() : route.continue());
  await page.goto(new URL("en/business/", preview).href);
  await page.getByRole("button", { name: "AI analyst", exact: true }).click();
  await page.getByLabel("Question about this market").fill("Where can I find pads in San Jose?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByRole("combobox", { name: "Locality", exact: true })).toHaveValue("3621849");
  await page.getByRole("button", { name: "Show retailer area map", exact: true }).click();
  const map = page.getByRole("region", { name: "Retailer area map" });
  await expect(map.getByText("Illustrative positions for fictional retailers.").first()).toBeVisible();
  await expect(map.locator(".retailer-map-pin").first()).toBeVisible();
  await expect(map.locator(".retailer-map-popup")).toContainText(/CRC/);
  await page.getByRole("button", { name: "Geographic intelligence", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Geographic intelligence", exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});
