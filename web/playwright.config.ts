import { defineConfig } from "@playwright/test";
import path from "node:path";

const python = path.join(
  import.meta.dirname,
  process.platform === "win32" ? "../.venv/Scripts/python.exe" : "../.venv/bin/python",
);

// The backend here is the real API on the real CSV, with made-up accounts. It keeps reports in
// memory, or in the Supabase test project when E2E_DATABASE=1. The main project is never used.
// Run `npm run build` first.
export default defineConfig({
  testDir: "e2e",
  timeout: 30_000,
  // The first page is slow while both servers are still warming up.
  expect: { timeout: 10_000 },
  workers: 3,
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: "http://localhost:3100",
    // Microsoft Edge comes with Windows, so no separate browser has to be downloaded.
    channel: process.env.PLAYWRIGHT_CHANNEL ?? "msedge",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "mobile", use: { viewport: { width: 360, height: 740 }, hasTouch: true } },
    { name: "desktop", use: { viewport: { width: 1280, height: 800 } } },
  ],
  webServer: [
    {
      command: `"${python}" -m uvicorn tests.stand_in_api:app --port 8100 --log-level warning`,
      cwd: "..",
      url: "http://127.0.0.1:8100/api/dataset/info",
    },
    {
      command: "npm run start -- --port 3100",
      env: { API_URL: "http://127.0.0.1:8100" },
      url: "http://localhost:3100",
    },
  ],
});
