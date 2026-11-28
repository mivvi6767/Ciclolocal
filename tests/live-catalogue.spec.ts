import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

const web = process.env.PLAYWRIGHT_LIVE_WEB_URL;
const mobile = process.env.PLAYWRIGHT_LIVE_MOBILE_URL;
test.skip(!web || !mobile, "Set isolated live web and app preview URLs for this suite.");

test("bilingual partner inquiry submits to a separate live API without revealing contact entries", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(new URL("partners/", web).href);
  await expect(page.getByRole("heading", { name: "Mejoremos el acceso menstrual" })).toBeVisible();
  await page.getByRole("link", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Improve access with us" })).toBeVisible();
  expect((await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze()).violations).toEqual([]);

  await page.getByLabel("Your name").fill("Local Smoke File");
  await page.getByLabel("Organization").fill("Fictional Local Partner");
  await page.getByLabel("Work email").fill("smoke@example.org");
  await page.getByLabel("Country", { exact: true }).selectOption("CR");
  await page.getByLabel("Partner type").selectOption("ngo");
  await page.getByLabel("How would you like to help?").fill("Synthetic inquiry for a local isolated browser test.");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Send inquiry" }).click();
  await expect(page.getByRole("status")).toContainText("Inquiry received");
  await expect(page.getByText("smoke@example.org")).toHaveCount(0);
});

test("live mobile app distinguishes missing coverage, usable budgets and private plans", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(new URL("?lang=en", mobile).href);
  await expect(page.getByText("Compare published offers and check their sources.")).toBeVisible();
  await expect(page.getByText("Fictional data", { exact: false })).toHaveCount(0);
  const budget = page.getByRole("slider", { name: "Adjust maximum budget" });
  await budget.focus();
  await budget.press("ArrowRight");
  await expect(page.getByLabel("Maximum (optional)", { exact: true })).toHaveValue("250");
  await page.getByRole("checkbox", { name: "Menstrual kits" }).click();
  await page.getByRole("button", { name: "Explore my options" }).click();
  await expect(page.getByText("We have limited verified catalogue coverage for this search.")).toBeVisible();
  await page.getByRole("button", { name: "Community programs" }).click();
  await expect(page.getByText("No currently verified programs in this area.")).toBeVisible();
  await page.getByRole("button", { name: "Save plan" }).click();
  await expect(page.getByRole("heading", { name: "Plan saved" })).toBeVisible();
  await expect(page.getByText(/access key/i).first()).toBeVisible();
  await expect(page.getByRole("button", { name: /contribute/i })).toHaveCount(0);
  await page.reload();
  await expect(page.getByText(/access key/i).first()).toBeVisible();
});
