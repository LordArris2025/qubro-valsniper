import { defineConfig } from "@playwright/test";

// Not part of the normal test run: `npx playwright test -c playwright.media.config.ts` writes the
// Devpost images from the real offline demo (no key, no network).
export default defineConfig({
  testDir: "tests/media",
  timeout: 60_000,
  reporter: [["list"]],
  use: { baseURL: "http://127.0.0.1:8124", viewport: { width: 1500, height: 1000 }, deviceScaleFactor: 1 },
  webServer: {
    command:
      "env -u MUSE_API_KEY VALSNIPER_MODE=fixtures ./.venv/bin/python -m uvicorn --factory valsniper.api.main:build_app --port 8124",
    cwd: "..",
    url: "http://127.0.0.1:8124/api/status",
    reuseExistingServer: false,
    timeout: 30_000,
  },
});
