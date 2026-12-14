import { expect, test } from "@playwright/test";

const viewports = [
  { name: "large-desktop", width: 1920, height: 1080 },
  { name: "standard-laptop", width: 1366, height: 768 },
  { name: "small-laptop", width: 1024, height: 768 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "mobile", width: 390, height: 844 },
  { name: "small-mobile", width: 360, height: 800 },
] as const;

const routes = [
  "/",
  "/issuer-reports",
  "/equity-valuation",
  "/fixed-income",
  "/portfolio-risk",
  "/academic-research",
];

for (const viewport of viewports) {
  test.describe(viewport.name, () => {
    test.use({ viewport: { width: viewport.width, height: viewport.height } });

    for (const route of routes) {
      test(`${route} has no viewport-width overflow`, async ({ page }) => {
        await page.goto(route);
        await expect(page.locator("body")).toBeVisible();
        const overflow = await page.evaluate(() =>
          document.documentElement.scrollWidth - window.innerWidth,
        );
        expect(overflow, `${route} horizontal overflow`).toBeLessThanOrEqual(1);
      });
    }
  });
}
