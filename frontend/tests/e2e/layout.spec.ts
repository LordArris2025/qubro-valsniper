import { expect, test } from "@playwright/test";

// Real browser windows are shorter than the screen (toolbars): the brief, the main output, must stay readable.
for (const [w, h] of [[1366, 650], [1214, 642], [1280, 600]]) {
  test(`brief stays readable in a ${w}x${h} window`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.getByTestId("brief-headline")).toBeVisible();
    const m = await page.evaluate(() => {
      const b = document.querySelector("[aria-label='Counter-play brief']")!.getBoundingClientRect();
      return { briefH: b.height, scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth };
    });
    expect(m.briefH).toBeGreaterThanOrEqual(320);
    expect(m.scrollW).toBeLessThanOrEqual(m.innerW); // no sideways scrolling at 1180 px and wider
    // the whole page can be reached by scrolling, and the export button is reachable
    await page.getByTestId("export").scrollIntoViewIfNeeded();
    await expect(page.getByTestId("export")).toBeInViewport();
  });
}
