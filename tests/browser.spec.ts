import AxeBuilder from "@axe-core/playwright";
import { devices, expect, test, type Page } from "@playwright/test";

const mobile = process.env.PLAYWRIGHT_MOBILE_URL ?? "http://localhost:8081/";
const web = process.env.PLAYWRIGHT_WEB_URL ?? "http://localhost:3000/";
const dashboard = new URL("negocios/", web).href;
const englishHome = new URL("en/", web).href;
const englishDashboard = new URL("en/business/", web).href;

async function findDisposable(page: Page, budget: string) {
  await page.getByRole("combobox", { name: "Ciudad o localidad", exact: true }).fill("Santa Cruz, Guanacaste");
  await page.getByRole("checkbox", { name: "Toallas desechables", exact: true }).click();
  await page.getByRole("textbox", { name: "Máximo (opcional)", exact: true }).fill(budget);
  await page.getByRole("button", { name: "Encontrar productos", exact: true }).click();
}

test("phone consumer workflow, persistence, voluntary consent and fresh-device recovery", async ({ browser }) => {
  const context = await browser.newContext(devices["iPhone 13"]);
  const page = await context.newPage();
  await page.goto(mobile);
  await expect(page.getByRole("heading", { name: "Encuentra productos menstruales" })).toBeVisible();
  await findDisposable(page, "2000");
  await expect(page.getByText("Opciones dentro del presupuesto", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Toallas de uso diario" })).toBeVisible();
  await page.getByRole("button", { name: "Guardar plan", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plan guardado", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Ahora no" }).click();
  await expect(page.getByText("Puedes contribuir más adelante desde tu plan.")).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Plan guardado", exact: true })).toBeVisible();
  const id = await page.getByRole("textbox", { name: "ID del plan", exact: true }).inputValue();
  const key = await page.getByLabel("Clave de acceso", { exact: true }).inputValue();
  expect(id).toMatch(/^[a-f0-9-]{36}$/);
  expect(key).toMatch(/^[a-f0-9]{64}$/);
  await page.getByRole("button", { name: "Contribuir una solicitud de muestra" }).click();
  await expect(page.getByRole("button", { name: "Retirar mi contribución" })).toBeVisible();

  const second = await browser.newContext(devices["iPhone 13"]);
  const fresh = await second.newPage();
  await fresh.goto(mobile);
  await fresh.getByRole("button", { name: "Mi plan", exact: true }).click();
  await fresh.getByRole("textbox", { name: "ID del plan", exact: true }).fill(id);
  await fresh.getByLabel("Clave de acceso", { exact: true }).fill(key);
  await fresh.getByRole("button", { name: "Abrir plan", exact: true }).click();
  await expect(fresh.getByRole("heading", { name: "Plan guardado", exact: true })).toBeVisible();
  await fresh.getByRole("button", { name: "Retirar mi contribución" }).click();
  await expect(fresh.getByText("Contribución retirada.", { exact: true })).toBeVisible();
  await second.close();
  await context.close();
});

test("no match and a failed save retains the draft", async ({ page }) => {
  await page.goto(mobile);
  await findDisposable(page, "300");
  await expect(page.getByText("No hay una opción confirmada con estos criterios.", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Posible apoyo comunitario" })).toBeVisible();
  await page.route("**/api/v1/plans", (route) => route.abort("failed"), { times: 1 });
  await page.getByRole("button", { name: "Guardar plan", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("No pudimos conectar");
  await expect(page.getByRole("textbox", { name: "Máximo (opcional)", exact: true })).toHaveValue("300");
  await expect(page.getByRole("heading", { name: "Plan guardado", exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Guardar plan", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plan guardado", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "English", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Plan saved", exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
});

test("business report, eligible sourcing and plan recovery after reload", async ({ page, browser }) => {
  await page.goto(web);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/Acceso menstrual/);
  const spanishLaunch = new URL(mobile);
  spanishLaunch.searchParams.set("lang", "es");
  await expect(page.getByRole("link", { name: "Abrir la app" }).first()).toHaveAttribute("href", spanishLaunch.href);
  await page.goto(dashboard);
  await expect(page.getByText("Grupo reservado").first()).toBeVisible();
  await page.getByLabel("Localidad", { exact: true }).selectOption("sample-santa-cruz");
  await page.getByLabel("Categoría", { exact: true }).selectOption("disposable_pad");
  await page.getByRole("button", { name: "Explorar lotes" }).click();
  await page.getByLabel("Presupuesto en CRC (opcional)").fill("12000");
  await page.getByRole("button", { name: "Comparar materiales" }).click();
  await expect(page.getByRole("heading", { name: "Pendientes de verificar" })).toBeVisible();
  await expect(page.getByText("Costo total incompleto", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("checkbox", { name: /Textil recuperado/ })).toHaveCount(0);
  await page.getByRole("checkbox", { name: "Seleccionar Recortes de algodón", exact: true }).check();
  await page.getByRole("button", { name: "Guardar propuesta" }).click();
  await expect(page.getByText("Propuesta guardada", { exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByText("Propuesta guardada", { exact: true })).toBeVisible();
  const id = await page.getByLabel("ID de propuesta", { exact: true }).inputValue();
  const key = await page.getByLabel("Clave de acceso", { exact: true }).inputValue();

  const fresh = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await fresh.goto(dashboard);
  await fresh.getByLabel("ID de propuesta", { exact: true }).fill(id);
  await fresh.getByLabel("Clave de acceso", { exact: true }).fill(key);
  await fresh.getByRole("button", { name: "Abrir propuesta", exact: true }).click();
  await expect(fresh.getByText("Propuesta guardada", { exact: true })).toBeVisible();
  await fresh.close();
});

test("homepage switches languages and opens the consumer app in the chosen language", async ({ page }) => {
  await page.goto(web);
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await expect(page.getByRole("link", { name: /ODS 6, meta 6.2 · Naciones Unidas/ }))
    .toHaveAttribute("href", "https://sdgs.un.org/goals/goal6");
  await page.getByRole("link", { name: "English", exact: true }).click();
  await expect(page).toHaveURL(englishHome);
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/Menstrual product access/);
  await expect(page.getByRole("heading", { name: "How it works" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Our commitment to menstrual dignity" })).toBeVisible();
  await expect(page.getByRole("link", { name: /SDG 6, Target 6.2 · United Nations/ }))
    .toHaveAttribute("href", "https://sdgs.un.org/goals/goal6");
  await expect(page.getByRole("link", { name: /SDG 12, Target 12.5 · United Nations/ }))
    .toHaveAttribute("href", "https://sdgs.un.org/goals/goal12");
  await page.getByRole("link", { name: "Español", exact: true }).click();
  await expect(page).toHaveURL(web);

  await page.getByRole("link", { name: "English", exact: true }).click();
  await page.getByRole("link", { name: "Open the app", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Find menstrual products", exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page).toHaveURL(mobile);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Find menstrual products", exact: true })).toBeVisible();

  await page.goto(web);
  await page.getByRole("link", { name: "Abrir la app", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Encuentra productos menstruales", exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
});

test("business dashboard switches languages and reopens the same saved proposal", async ({ page }) => {
  await page.goto(dashboard);
  await page.getByRole("link", { name: "English", exact: true }).click();
  await expect(page).toHaveURL(englishDashboard);
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("heading", { name: "Demand and sourcing" })).toBeVisible();
  await expect(page).toHaveTitle("Business dashboard");
  await expect(page.getByText("Group withheld", { exact: true }).first()).toBeVisible();
  await expect(page.getByText(/^Sample catalogue coverage/)).toBeVisible();
  await page.getByRole("button", { name: "Reopen proposal", exact: true }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Enter the proposal ID and access key.");
  await page.getByLabel("Locality", { exact: true }).selectOption("sample-santa-cruz");
  await page.getByLabel("Category", { exact: true }).selectOption("disposable_pad");
  await page.getByRole("button", { name: "Explore lots", exact: true }).click();
  await page.getByLabel("Budget in CRC (optional)").fill("12000");
  const request = page.waitForRequest((candidate) => candidate.url().endsWith("/api/v1/sourcing"));
  await page.getByRole("button", { name: "Compare materials", exact: true }).click();
  expect((await request).headers()["accept-language"]).toBe("en");
  await expect(page.getByRole("heading", { name: "Needs verification", exact: true })).toBeVisible();
  await expect(page.getByText("Incomplete total cost", { exact: true }).first()).toBeVisible();
  await page.getByRole("checkbox", { name: "Select Cotton offcuts", exact: true }).check();
  await page.getByRole("button", { name: "Save proposal", exact: true }).click();
  await expect(page.getByText("Proposal saved", { exact: true })).toBeVisible();
  await expect(page.getByRole("definition").filter({ hasText: "Cotton offcuts" })).toBeVisible();
  const id = await page.getByLabel("Proposal ID", { exact: true }).inputValue();
  await page.reload();
  await expect(page.getByText("Proposal saved", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Español", exact: true }).click();
  await expect(page).toHaveURL(dashboard);
  await expect(page.locator("html")).toHaveAttribute("lang", "es");
  await expect(page.getByText("Propuesta guardada", { exact: true })).toBeVisible();
  await expect(page.getByLabel("ID de propuesta", { exact: true })).toHaveValue(id);
  await expect(page.getByRole("definition").filter({ hasText: "Recortes de algodón" })).toBeVisible();
  await page.goto(englishHome);
  await page.getByRole("link", { name: "Business dashboard", exact: true }).last().click();
  await expect(page).toHaveURL(englishDashboard);
  await expect(page.getByText("Proposal saved", { exact: true })).toBeVisible();
});

test("phone catalogue compares like units and starts a category-specific access plan", async ({ browser }) => {
  const context = await browser.newContext(devices["iPhone 13"]);
  try {
    const page = await context.newPage();
    await page.goto(mobile);
    await page.getByRole("button", { name: "Catálogo", exact: true }).click();
    await page.getByRole("textbox", { name: "Buscar por producto o marca" }).fill("toallas de dia");
    await page.getByRole("combobox", { name: "Ciudad o localidad" }).fill("Tamarindo");
    await page.getByRole("option", { name: /^Tamarindo, Guanacaste/ }).click();
    await page.getByRole("checkbox", { name: "Toallas desechables", exact: true }).click();
    await page.getByRole("button", { name: "Personalizar mis recomendaciones" }).click();
    await page.getByRole("button", { name: "Sin preferencia", exact: true }).click();
    await page.getByRole("button", { name: "Precio por unidad", exact: true }).click();
    await page.getByRole("button", { name: "Buscar en el catálogo", exact: true }).click();
    await expect(page.getByRole("heading", { name: "Toallas de día Nube Demo", exact: true })).toHaveCount(3);
    await expect(page.getByText(/₡\s*78(?:[,.]00)?$/, { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Fecha del precio", { exact: true }).first()).toBeVisible();
    await expect(page.getByText("Fuente", { exact: true }).first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
    const audit = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    expect(audit.violations.map((item) => item.id)).toEqual([]);
    await page.getByRole("button", { name: "Buscar opciones de este tipo" }).first().click();
    await expect(page.getByRole("combobox", { name: "Ciudad o localidad" })).toHaveValue("Tamarindo, Guanacaste");
    await page.getByRole("textbox", { name: "Máximo (opcional)", exact: true }).fill("4000");
    await expect(page.getByRole("textbox", { name: "Cantidad de productos" })).toHaveCount(0);
    await page.getByRole("button", { name: "Encontrar productos", exact: true }).click();
    await expect(page.getByText(/₡\s*1[.\s,]?560(?:[,.]00)?$/).first()).toBeVisible();
  } finally {
    await context.close();
  }
});

test("discovery autocomplete, country currencies, multiple categories and independent display currency", async ({ page }) => {
  await page.goto(mobile);
  await page.getByRole("button", { name: "English", exact: true }).click();
  const country = page.getByRole("combobox", { name: "Country", exact: true });
  const town = page.getByRole("combobox", { name: "City or town", exact: true });
  const currency = page.getByRole("combobox", { name: "Budget currency", exact: true });
  const amount = page.getByRole("textbox", { name: "Maximum (optional)", exact: true });
  const submit = page.getByRole("button", { name: "Explore my options", exact: true });
  await expect(country).toHaveValue("CR");
  await expect(country.locator("option")).toHaveCount(7);
  await expect(town).toHaveValue("");
  await expect(page.getByRole("button", { name: "25 km", exact: true })).toHaveCount(0);
  await town.fill("Santa Cruz, Guanacaste");
  await expect(page.getByRole("option", { name: /^Santa Cruz, Guanacaste/ })).toBeVisible();
  await town.press("ArrowDown");
  await expect(town).toHaveAttribute("aria-activedescendant", /-0$/);
  await town.press("Enter");
  await expect(town).toHaveValue(/Santa Cruz, Guanacaste/);
  await amount.fill("2000");
  await currency.selectOption("USD");
  await expect(amount).toHaveValue("");
  await amount.fill("4.50");
  await page.getByRole("checkbox", { name: "Disposable pads", exact: true }).click();
  await page.getByRole("checkbox", { name: "Tampons", exact: true }).click();
  await expect(page.getByRole("checkbox", { name: "Tampons", exact: true })).toHaveAttribute("aria-checked", "true");
  await expect(page.getByRole("checkbox", { name: "I’m open to all options", exact: true })).toHaveAttribute("aria-checked", "false");
  await page.getByRole("button", { name: "Personalize my recommendations" }).click();
  await expect(page.getByRole("button", { name: "25 km", exact: true })).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "50 km", exact: true }).click();
  await page.getByRole("combobox", { name: "Price display currency" }).selectOption("USD");
  await expect(amount).toHaveValue("4.50");
  const match = page.waitForRequest((request) => request.url().endsWith("/api/v1/recommendations"));
  await submit.click();
  expect((await match).postDataJSON()).toMatchObject({
    categories: ["disposable_pad", "tampon"], budget_input: { amount: "4.50", currency: "USD" }, display_currency: "USD",
  });
  await expect(page.getByText(/Reference budget.*USD.*CRC/)).toBeVisible();
  await expect(page.getByText(/Straight-line radius 50 km/)).toBeVisible();
  await expect(page.getByRole("heading", { name: "Nube Demo daytime pads", exact: true }).first()).toBeVisible();
  await expect(page.getByText(/Original · (?:₡|CRC)/).first()).toBeVisible();

  await country.selectOption("GT");
  await expect(town).toHaveValue("");
  await expect(amount).toHaveValue("");
  await expect(currency).toHaveValue("GTQ");
  await expect(currency.locator("option")).toHaveText(["GTQ", "USD"]);
  await page.getByRole("checkbox", { name: "I’m open to all options", exact: true }).click();
  await expect(page.getByRole("checkbox", { name: "Tampons", exact: true })).toHaveAttribute("aria-checked", "false");
  await town.fill("Guatemala");
  await page.getByRole("option", { name: /Guatemala City.*Guatemala/ }).click();
  await submit.click();
  await expect(page.getByText(/There are no demo offers in this area/)).toBeVisible();
});

test("device location asks for permission and offers a manual fallback", async ({ browser }) => {
  const allowed = await browser.newContext({
    permissions: ["geolocation"], geolocation: { latitude: 10.2605, longitude: -85.5851 },
  });
  try {
    const page = await allowed.newPage();
    await page.goto(new URL("?lang=en", mobile).href);
    const town = page.getByRole("combobox", { name: "City or town" });
    await expect(town).toHaveValue("");
    const request = page.waitForRequest((candidate) => candidate.url().endsWith("/api/v1/localities/reverse"));
    await page.getByRole("button", { name: "Use my location", exact: true }).click();
    expect((await request).postDataJSON()).toEqual({ country: "CR", latitude: 10.26, longitude: -85.59 });
    await page.getByRole("option", { name: /^Santa Cruz, Guanacaste/ }).click();
    await expect(town).toHaveValue(/Santa Cruz, Guanacaste/);
  } finally {
    await allowed.close();
  }
  const denied = await browser.newPage();
  try {
    await denied.addInitScript(() => {
      navigator.geolocation.getCurrentPosition = (_success, failure) => failure?.({
        code: 1, message: "denied", PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3,
      });
    });
    await denied.goto(new URL("?lang=en", mobile).href);
    await denied.getByRole("button", { name: "Use my location", exact: true }).click();
    await expect(denied.getByText("We couldn’t use your location. You can type your city or town.")).toBeVisible();
    await denied.getByRole("combobox", { name: "City or town" }).fill("Somewhere without a gazetteer entry");
    await expect(denied.getByText(/No suggestions found/)).toBeVisible();
    await denied.getByRole("button", { name: "Explore my options", exact: true }).click();
    await expect(denied.getByText(/Distance is unavailable for this locality/)).toBeVisible();
  } finally {
    await denied.close();
  }
});

test("free options and no budget send different preferences", async ({ page }) => {
  await page.goto(new URL("?lang=en", mobile).href);
  const submit = page.getByRole("button", { name: "Explore my options" });
  const amount = page.getByRole("textbox", { name: "Maximum (optional)" });
  await page.getByRole("button", { name: "Show me free options" }).click();
  await expect(amount).toHaveValue("0");
  const url = "**/api/v1/recommendations";
  const free = page.waitForRequest(url);
  await submit.click();
  expect((await free).postDataJSON()).toMatchObject({ free_only: true, budget_input: { amount: "0", currency: "CRC" } });
  await expect(page.getByRole("heading", { name: "Your options" })).toBeVisible();
  await page.getByRole("button", { name: "I don’t have a budget in mind" }).click();
  await expect(amount).toHaveValue("");
  const open = page.waitForRequest(url);
  await submit.click();
  expect((await open).postDataJSON()).not.toHaveProperty("budget_input");
});

test("phone product guide answers typed questions and follow-ups without an AI key", async ({ browser }) => {
  const context = await browser.newContext(devices["iPhone 13"]);
  try {
    const page = await context.newPage();
    await page.goto(mobile);
    await page.getByRole("button", { name: "Guía de productos", exact: true }).click();
    const question = page.getByRole("textbox", { name: "Tu pregunta" });
    const send = page.getByRole("button", { name: "Enviar pregunta" });
    await question.fill("¿Cómo limpio una copa menstrual?");
    await send.click();
    await expect(page.getByText("Guía revisada", { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Limpiar.*copa/i })).toBeVisible();
    await expect(page.getByRole("button", { name: /^Fuente · CDC/ })).toBeVisible();
    await question.fill("¿Cómo la uso?");
    await send.click();
    await expect(page.getByRole("heading", { name: /Usar.*copa/i })).toBeVisible();
    const audit = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    expect(audit.violations.map((item) => item.id)).toEqual([]);
    await page.reload();
    await page.getByRole("button", { name: "Guía de productos", exact: true }).click();
    await expect(page.getByRole("heading", { name: /Limpiar.*copa/i })).toHaveCount(0);
  } finally {
    await context.close();
  }
});

for (const size of [{ width: 390, height: 844 }, { width: 1440, height: 1000 }]) {
  test("keyboard, contrast, labels and layout at " + size.width + "px", async ({ page }, info) => {
    await page.setViewportSize(size);
    for (const [name, url, heading] of [
      ["site", web, "Acceso menstrual"],
      ["site-english", englishHome, "Menstrual product access"],
      ["business", dashboard, "Demanda y abastecimiento"],
      ["business-english", englishDashboard, "Demand and sourcing"],
      ["consumer", mobile, "Encuentra productos menstruales"],
    ]) {
      await page.goto(url);
      await expect(page.getByRole("heading", { level: 1, name: new RegExp(heading) })).toBeVisible();
      if (name === "business") await expect(page.getByText("Grupo reservado").first()).toBeVisible();
      if (name === "business-english") await expect(page.getByText("Group withheld", { exact: true }).first()).toBeVisible();
      if (name === "consumer") await expect(page.getByRole("combobox", { name: "País", exact: true })).toHaveValue("CR");
      await page.keyboard.press("Tab");
      expect(await page.evaluate(() => document.activeElement !== document.body)).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
      const audit = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      expect(audit.violations.map((item) => ({ id: item.id, targets: item.nodes.map((node) => node.target) }))).toEqual([]);
      await page.screenshot({ path: info.outputPath(name + ".png"), fullPage: true });
    }
  });
}
