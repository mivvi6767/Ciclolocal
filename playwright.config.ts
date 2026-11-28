import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  workers: 2,
  timeout: 45_000,
  use: { browserName: "chromium", trace: "retain-on-failure", screenshot: "only-on-failure" },
});
