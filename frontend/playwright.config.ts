import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  timeout: 90000,
  workers: 1,
  use: {
    baseURL: "http://localhost:5173",
    channel: process.env.PLAYWRIGHT_CHANNEL || undefined,
    headless: true,
    actionTimeout: 10000,
    viewport: { width: 1350, height: 840 },
    trace: "off",
  },
  expect: { timeout: 15000 },
  reporter: "list",
});
