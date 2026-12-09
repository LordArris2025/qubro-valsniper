// Render an HTML file to a PDF with Chromium (Playwright from frontend/node_modules).
// Usage: node scripts/html_to_pdf.mjs in.html out.pdf [headerTemplate] [footerTemplate]
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const [, , input, output, header = "", footer = ""] = process.argv;
if (!input || !output) {
  console.error("usage: node scripts/html_to_pdf.mjs in.html out.pdf [header] [footer]");
  process.exit(2);
}
const { chromium } = await import(pathToFileURL(resolve("frontend/node_modules/playwright-core/index.mjs")).href);
const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto(pathToFileURL(resolve(input)).href, { waitUntil: "load" });
await page.pdf({
  path: resolve(output),
  format: "A4",
  printBackground: true,
  displayHeaderFooter: Boolean(header || footer),
  headerTemplate: header || "<span></span>",
  footerTemplate: footer || "<span></span>",
  margin: { top: "20mm", bottom: "20mm", left: "17mm", right: "17mm" },
});
await browser.close();
