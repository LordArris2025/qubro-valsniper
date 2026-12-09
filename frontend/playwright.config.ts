import { defineConfig } from "@playwright/test";

// The smoke test starts the real API in fixture mode: no database, no network, no key.
export default defineConfig({
  testDir: "tests/e2e",
  timeout: 30_000,
  retries: 0,
  reporter: [["list"]],
  use: { baseURL: "http://127.0.0.1:8123", viewport: { width: 1366, height: 768 } },
  webServer: {
    command:
      "env -u MUSE_API_KEY VALSNIPER_MODE=fixtures ./.venv/bin/python -m uvicorn --factory valsniper.api.main:build_app --port 8123",
    cwd: "..",
    url: "http://127.0.0.1:8123/api/status",
    reuseExistingServer: false,
    timeout: 30_000,
  },
});
