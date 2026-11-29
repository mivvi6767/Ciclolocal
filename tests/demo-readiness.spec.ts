import { expect, test } from "@playwright/test";

const mobile = process.env.PLAYWRIGHT_READINESS_MOBILE;
const web = process.env.PLAYWRIGHT_READINESS_WEB;
const strictAI = process.env.PLAYWRIGHT_READINESS_REQUIRE_AI === "true";
test.skip(!mobile || !web, "Use the current Supabase-backed demonstration URLs.");

test("live consumer search, grounded guide and saved plan", async ({ page }, info) => {
  test.setTimeout(90_000);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(new URL("?lang=en", mobile).href);
  const town = page.getByRole("combobox", { name: "City or town", exact: true });
  await expect(page.getByRole("combobox", { name: "Country", exact: true })).toHaveValue("CR");
  await expect(page.getByRole("combobox", { name: "Budget currency" })).toHaveValue("CRC");
  await town.fill("Liberia");
  await page.getByRole("option", { name: /^Liberia, Guanacaste/ }).click();
  await page.getByRole("textbox", { name: "Maximum (optional)" }).fill("10000");
  await page.getByRole("checkbox", { name: "Reusable pads", exact: true }).click();
  await page.getByRole("button", { name: "Explore my options" }).click();
  const kit = page.getByRole("heading", { name: /Kit de toallas de tela mixtas/ });
  await expect(kit).toHaveCount(1);
  await kit.locator("..").getByRole("button", { name: "Details and offers" }).click();
  await expect(page.getByRole("button", { name: "Open source listing" })).toBeVisible();
  await page.getByRole("button", { name: "Save plan", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plan saved" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Plan saved" })).toBeVisible();

  await page.getByRole("button", { name: "Product guide", exact: true }).click();
  await page.getByRole("textbox", { name: "Your question" }).fill(
    "Where can I find reusable pads near Liberia with 10000 colones?",
  );
  const response = page.waitForResponse("**/api/v1/guide");
  const started = Date.now();
  await page.getByRole("button", { name: "Send question" }).click();
  const result = await response;
  expect(result.ok()).toBe(true);
  const reply = await result.json();
  expect(reply.search_status).toBe("grounded");
  expect(reply.recommendations.products.length).toBeGreaterThan(0);
  console.log("Consumer guide", result.headers()["x-request-id"], reply.ai_status, Date.now() - started, "ms");
  if (reply.ai_status === "assisted") {
    expect(reply.offer_note.source.url).toMatch(/^https:\/\//);
    await expect(page.getByText("Live AI selection", { exact: true })).toBeVisible();
    await expect(page.getByText(/Current local stock is unverified/)).toBeVisible();
    await page.screenshot({ path: info.outputPath("recorded-consumer-ai.png") });
  } else {
    await expect(page.getByText(/AI is currently unavailable/)).toBeVisible();
  }
  if (strictAI) expect(reply.ai_status).toBe("assisted");

  await page.goto(new URL("?lang=es", mobile).href);
  await page.getByRole("button", { name: "Catálogo", exact: true }).click();
  await page.getByRole("combobox", { name: "País", exact: true }).selectOption("BZ");
  const belize = page.waitForResponse((r) => r.url().includes("/products?") && r.url().includes("country=BZ"));
  await page.getByRole("button", { name: "Buscar en el catálogo" }).click();
  expect((await (await belize).json()).products).toEqual([]);
});

test("77 country views, live research analyst and report recovery", async ({ page }, info) => {
  test.setTimeout(120_000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.name));
  await page.goto(new URL("en/business/", web).href);
  await expect(page.getByText("Research preview", { exact: true })).toBeVisible();
  const nav = page.getByRole("navigation", { name: "Business workspace" });
  const country = page.getByLabel("Country", { exact: true });
  const sections = await nav.getByRole("button").allTextContents();
  expect(sections).toHaveLength(11);
  for (const code of ["HN", "BZ", "GT", "SV", "NI", "PA", "CR"]) {
    await nav.getByRole("button", { name: "Overview", exact: true }).click();
    const response = page.waitForResponse((r) => r.url().includes("/analytics/overview?") && r.url().includes("country=" + code));
    await country.selectOption(code);
    const result = await response;
    expect(result.ok()).toBe(true);
    const data = await result.json();
    expect(data.filters.end).toBe(data.current_month);
    expect(data.filters.start).toBe(data.current_month.slice(0, 4) + "-01");
    expect(data.research.every((row: {country: string}) => row.country === code)).toBe(true);
    expect(data.research.length).toBeGreaterThan(0);
    expect(data.supply.filter((row: {kind: string}) => row.kind === "listing")).toHaveLength(data.metrics.listings ?? 0);
    await expect(page.getByRole("heading", { name: "Published market research" })).toBeVisible();
    for (const section of sections) {
      await nav.getByRole("button", { name: section, exact: true }).click();
      await expect(page.getByRole("heading", { name: section, exact: true, level: 2 })).toBeVisible();
      await expect(page.getByText("Couldn’t connect. Try again.", { exact: true })).toHaveCount(0);
      if (section === "Economic indicators") await expect(page.getByRole("link", { name: /World Bank/ }).first()).toBeVisible();
    }
  }
  await nav.getByRole("button", { name: "AI analyst", exact: true }).click();
  await page.getByLabel("Question about this market").fill("What published population and poverty evidence does Belize have?");
  const enhanced = page.waitForResponse((r) => r.url().endsWith("/analytics/assistant") && r.request().postDataJSON().assist === true);
  const started = Date.now();
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  const result = await enhanced;
  const reply = await result.json();
  expect(reply.research_sources.length).toBeGreaterThan(0);
  expect(reply.research_sources.every((row: {country: string}) => row.country === "BZ")).toBe(true);
  console.log("Market analyst", result.headers()["x-request-id"], reply.ai_status, Date.now() - started, "ms");
  if (reply.ai_status === "assisted") {
    await expect(page.getByText("AI-assisted evidence selection", { exact: true })).toBeVisible();
    await page.screenshot({ path: info.outputPath("recorded-business-ai.png") });
  } else {
    await expect(page.getByText(/AI context is unavailable/)).toBeVisible();
  }
  if (strictAI) expect(reply.ai_status).toBe("assisted");
  await nav.getByRole("button", { name: "Overview", exact: true }).click();
  await page.getByRole("button", { name: "Save overview" }).click();
  await expect(page.getByText(/Report saved/).first()).toBeVisible();
  await page.reload();
  await expect(page.getByText("Research preview", { exact: true })).toBeVisible();
  await nav.getByRole("button", { name: "Reports and saved plans", exact: true }).click();
  const saved = page.waitForResponse((r) => /\/api\/v1\/reports\/[0-9a-f-]{36}$/.test(r.url()));
  await page.getByRole("button", { name: "Open report", exact: true }).first().click();
  const report = await (await saved).json();
  expect(report.snapshot.filters).toMatchObject({ mode: "live", country: "CR" });
  expect(report.snapshot.research.length).toBeGreaterThan(0);
  expect(report.snapshot.research.some((r: {noncommercial_only: boolean}) => r.noncommercial_only)).toBe(false);
  expect(errors).toEqual([]);
});
