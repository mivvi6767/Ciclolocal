import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const live = process.env.PLAYWRIGHT_MARKET_LIVE_URL;
test.skip(!live, "Point this check at a live market workspace with the reviewed snapshot.");

test("seven countries show independent published evidence with source links", async ({ page }) => {
  await page.goto(new URL("en/business/", live).href);
  await expect(page.getByRole("heading", { name: "Published market research" })).toBeVisible();
  const country = page.getByRole("combobox", { name: "Country", exact: true });
  const nav = page.getByRole("navigation", { name: "Business workspace" });
  await nav.getByRole("button", { name: "Economic indicators", exact: true }).click();
  for (const [code, finding] of [
    ["BZ", "School sanitation and menstrual hygiene"],
    ["CR", "Menstruation and Justice law"],
    ["GT", "School water and sanitation gaps"],
    ["HN", "Menstrual product access in Potrerillos"],
    ["SV", "Water access and menstrual hygiene in Teocinto"],
    ["NI", "Affordability and rural menstrual hygiene"],
    ["PA", "Menstrual products in emergency response"],
  ]) {
    await country.selectOption(code);
    await expect(page.getByText(finding, { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: /World Bank/ }).first()).toBeVisible();
    if (code === "BZ") {
      await expect(page.getByRole("heading", { name: /Population by area/ })).toBeVisible();
      await expect(page.getByText(/No eligible bilateral trade/)).toBeVisible();
    }
  }
  await expect(page.getByRole("link", { name: /Eurostat/ }).first()).toBeVisible();
  await nav.getByRole("button", { name: "Overview", exact: true }).click();
  await expect(page.getByText(/No released live demand/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Published market research" })).toBeVisible();
  await nav.getByRole("button", { name: "Wholesale and procurement", exact: true }).click();
  await expect(page.getByText("Yoni PTY", { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/No verified wholesale unit prices/)).toBeVisible();
  await country.selectOption("CR");
  await expect(page.getByText("2,600 CRC", { exact: true })).toBeVisible();
  await expect(page.getByText("1,060 CRC", { exact: true })).toBeVisible();
  await country.selectOption("HN");
  await expect(page.getByText("UNICEF hygiene and dignity kit tender", { exact: true })).toBeVisible();
  await nav.getByRole("button", { name: "Material sourcing", exact: true }).click();
  await expect(page.getByText("Caracol Knits", { exact: true }).first()).toBeVisible();
  await nav.getByRole("button", { name: "Market opportunities", exact: true }).click();
  await expect(page.getByText(/Pink Box Purpose reusable products/)).toBeVisible();
  await nav.getByRole("button", { name: "Competitive pricing", exact: true }).click();
  await expect(page.getByText(/No eligible comparable prices/)).toBeVisible();
  await nav.getByRole("button", { name: "Supply and retailers", exact: true }).click();
  await expect(page.getByText(/No approved product listings/)).toBeVisible();
  await nav.getByRole("button", { name: "Demand intelligence", exact: true }).click();
  await expect(page.getByText(/No released live demand/)).toBeVisible();
  await nav.getByRole("button", { name: "AI analyst", exact: true }).click();
  await page.getByLabel("Question about this market").fill("What imports did Eurostat report for Panama?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByText(/Published research · PA/)).toBeVisible();
  await nav.getByRole("button", { name: "Economic indicators", exact: true }).click();
  await expect(page.getByText("Menstrual product access in Potrerillos", { exact: true })).toBeVisible();
  for (const width of [1360, 390]) {
    await page.setViewportSize({ width, height: 900 });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    expect(overflow).toBe(false);
    const result = await new AxeBuilder({ page }).include(".market-research-panel").analyze();
    expect(result.violations).toEqual([]);
  }
});

test("Spanish business research shows localized evidence", async ({ page }) => {
  await page.goto(new URL("negocios/", live).href);
  await expect(page.getByRole("heading", { name: "Investigación de mercado publicada" })).toBeVisible();
  await page.getByRole("button", { name: "Indicadores económicos", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Investigación de mercado publicada" })).toBeVisible();
  await expect(page.getByText("Ley de Menstruación y Justicia", { exact: true })).toBeVisible();
});
