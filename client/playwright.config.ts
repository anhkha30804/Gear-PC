import {defineConfig} from "@playwright/test";

const port = Number(process.env.E2E_PORT ?? 3100);
const externalBase = process.env.E2E_BASE_URL;

/**
 * Layout checks of the assistant as a visitor sees it. The API is stubbed, so no backend is needed.
 * Set PLAYWRIGHT_CHROMIUM_EXECUTABLE to reuse an installed Chromium; otherwise run
 * `yarn playwright install chromium` once.
 */
export default defineConfig({
  testDir: "./e2e",
  outputDir: "./test-results",
  fullyParallel: true,
  workers: 2,
  reporter: [["list"]],
  use: {
    baseURL: externalBase ?? `http://localhost:${port}`,
    locale: "vi-VN",
    launchOptions: {executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE || undefined},
  },
  webServer: externalBase
    ? undefined
    : {command: `yarn dev -p ${port}`, url: `http://localhost:${port}/vi/assistant`, reuseExistingServer: true, timeout: 180_000, env: {NEXT_PUBLIC_AI_ENABLED: "true"}},
});
