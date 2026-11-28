import AxeBuilder from "@axe-core/playwright";
import { devices, expect, test, type Page } from "@playwright/test";

const mobile = process.env.PLAYWRIGHT_MOBILE_URL ?? "http://localhost:8081/";
const web = process.env.PLAYWRIGHT_WEB_URL ?? "http://localhost:3000/";
const dashboard = new URL("negocios/", web).href;
const englishHome = new URL("en/", web).href;

async function findDisposable(page: Page, budget: string) {
  await page.getByRole("button", { name: "Desechable", exact: true }).click();
  await page.getByRole("textbox", { name: "Presupuesto en colones (CRC)" }).fill(budget);
  await page.getByRole("button", { name: "Ver opciones", exact: true }).click();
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

test("no match, failed save retains draft, and no-key assistant falls back", async ({ page }) => {
  await page.goto(mobile);
  await page.getByRole("button", { name: "Probar el asistente con un ejemplo" }).click();
  await page.getByRole("button", { name: /^Demo: Busco 8/ }).click();
  await expect(page.getByText("Puedes continuar con el formulario.", { exact: true })).toBeVisible();
  await findDisposable(page, "300");
  await expect(page.getByText("No hay una opción confirmada con estos criterios.", { exact: true })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Posible apoyo comunitario" })).toBeVisible();
  await page.route("**/api/v1/plans", (route) => route.abort("failed"), { times: 1 });
  await page.getByRole("button", { name: "Guardar plan", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("No pudimos conectar");
  await expect(page.getByRole("textbox", { name: "Presupuesto en colones (CRC)" })).toHaveValue("300");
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
  await page.getByRole("link", { name: "English", exact: true }).click();
  await expect(page).toHaveURL(englishHome);
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(/Menstrual product access/);
  await expect(page.getByRole("heading", { name: "How it works" })).toBeVisible();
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

test("phone catalogue compares like units and starts a category-specific access plan", async ({ browser }) => {
  const context = await browser.newContext(devices["iPhone 13"]);
  try {
    const page = await context.newPage();
    await page.goto(mobile);
    await page.getByRole("button", { name: "Catálogo", exact: true }).click();
    await page.getByRole("textbox", { name: "Buscar por producto o marca" }).fill("toallas de dia");
    await page.getByRole("button", { name: "Tamarindo", exact: true }).click();
    await page.getByRole("button", { name: "Toallas desechables", exact: true }).click();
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
    await expect(page.getByRole("button", { name: "Tamarindo", exact: true })).toBeVisible();
    await page.getByRole("textbox", { name: "Presupuesto en colones (CRC)" }).fill("4000");
    await page.getByRole("textbox", { name: "Cantidad de productos" }).fill("25");
    await page.getByRole("button", { name: "Ver opciones", exact: true }).click();
    await expect(page.getByText(/₡\s*3[.\s,]?120(?:[,.]00)?$/).first()).toBeVisible();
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
      ["consumer", mobile, "Encuentra productos menstruales"],
    ]) {
      await page.goto(url);
      await expect(page.getByRole("heading", { level: 1, name: new RegExp(heading) })).toBeVisible();
      if (name === "business") await expect(page.getByText("Grupo reservado").first()).toBeVisible();
      if (name === "consumer") await expect(page.getByRole("button", { name: "Santa Cruz", exact: true })).toBeVisible();
      await page.keyboard.press("Tab");
      expect(await page.evaluate(() => document.activeElement !== document.body)).toBe(true);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
      const audit = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
      expect(audit.violations.map((item) => ({ id: item.id, targets: item.nodes.map((node) => node.target) }))).toEqual([]);
      await page.screenshot({ path: info.outputPath(name + ".png"), fullPage: true });
    }
  });
}
