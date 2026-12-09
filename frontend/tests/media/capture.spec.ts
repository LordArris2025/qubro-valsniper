import { test } from "@playwright/test";

const OUT = "../docs/submission/media";

test("capture the Devpost images from the offline demo", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("metric-OPR").waitFor();
  await page.waitForTimeout(400);

  // 1. overview: first player, busiest map, both sides
  await page.screenshot({ path: `${OUT}/01-overview.png` });

  // 2. defence side with one opening-duel round selected: the minimap highlights its positions
  await page.getByTestId("side-defender").click();
  await page.getByTestId("metric-OPR").waitFor();
  await page.waitForTimeout(300);
  const kills = page.locator('[data-testid="round-marker"].kill');
  if (await kills.count()) await kills.first().click();
  else await page.getByTestId("round-marker").nth(3).click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: `${OUT}/02-round-evidence.png` });

  // 3. the five metric cards and the brief (right column)
  await page.getByTestId("brief-headline").waitFor();
  const col = page.locator(".layout > .col").nth(2);
  await col.screenshot({ path: `${OUT}/03-metrics-and-brief.png` });

  // 4. the minimap on its own
  await page.getByTestId("minimap").locator("xpath=ancestor::section").screenshot({ path: `${OUT}/04-minimap.png` });

  // 5. the printable briefing page
  const href = await page.getByTestId("export").getAttribute("href");
  await page.setViewportSize({ width: 900, height: 1100 });
  await page.goto(href!);
  await page.waitForTimeout(200);
  await page.screenshot({ path: `${OUT}/05-printable-briefing.png`, fullPage: true });
});
