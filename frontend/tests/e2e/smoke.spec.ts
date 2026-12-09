import { expect, test } from "@playwright/test";
import { mkdirSync } from "node:fs";

// Offline demo smoke test: the judge path from first load to the briefing card, in under a minute.
test("judge path: pick a player and reach the brief, offline", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  const started = Date.now();

  await page.goto("/");
  await expect(page.getByTestId("mode-badge")).toHaveText(/OFFLINE DEMO/);

  // a player, map and side can be chosen, and every metric card shows n and a confidence
  const players = page.locator('[data-testid^="player-"]');
  await expect(players.first()).toBeVisible();
  expect(await players.count()).toBeGreaterThanOrEqual(3);
  await players.nth(1).click();
  await page.getByTestId("side-defender").click();
  for (const m of ["OPR", "OPI", "AC", "UDV", "RPA"]) {
    const card = page.getByTestId(`metric-${m}`);
    await expect(card).toBeVisible();
    await expect(card).toContainText(/n = \d+/);
    await expect(card).toContainText(/High|Medium|Low/);
  }

  // the brief names its source and shows evidence
  await expect(page.getByTestId("brief-headline")).not.toBeEmpty();
  await expect(page.getByTestId("brief-source")).toContainText(/Cached brief|Template|AI-written/);
  const elapsed = (Date.now() - started) / 1000;
  expect(elapsed).toBeLessThan(60);

  // the minimap exists and a round can be selected, which fills the detail row
  await expect(page.getByTestId("minimap")).toBeVisible();
  await page.getByTestId("round-marker").nth(2).click();
  await expect(page.getByTestId("round-detail")).toContainText(/Series \/ game \/ round/);

  // the export link opens the printable briefing
  const href = await page.getByTestId("export").getAttribute("href");
  expect(href).toContain("/api/briefing?");
  const html = await page.request.get(href!);
  expect(html.ok()).toBeTruthy();
  expect(await html.text()).toContain("Print or save as PDF");

  mkdirSync("../docs/evidence/screenshots", { recursive: true });
  await page.screenshot({ path: "../docs/evidence/screenshots/ui-offline-demo-1366x768.png" });
  expect(errors).toEqual([]);
});

test("no horizontal overflow at 1366x768", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("metric-OPR")).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(0);
});
