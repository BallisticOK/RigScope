import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test("save and reopen build", async ({ page }) => {
  await page.goto("http://127.0.0.1:8764");
  await page.getByText("Create account").click();
  await page.getByLabel("Username").fill(randomUUID().slice(0, 16));
  await page.getByLabel("Password").fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByText("Add PC").first().click();
  await page.getByText("Use Main Gaming PC preset").click();
  await page.getByText("Save", { exact: true }).click();
  await expect(page.getByText("Intel Core i7-6700")).toBeVisible();
  await page.getByText("Add game").click();
  await page.getByLabel("Game title").fill("Rust");
  await page.getByText("Save", { exact: true }).click();
  await page.getByText("Log result").click();
  await page.getByLabel("Average FPS").fill("42");
  await page.getByLabel("Graphics preset").fill("High");
  await page.getByLabel("Source or test method").fill("test only");
  await page.getByText("Save", { exact: true }).click();
  await expect(page.getByText("42 FPS")).toBeVisible();
  let requested = false;
  await page.route("**/api/estimates/*", (route) =>
    route.fulfill({
      json: {
        enabled: true,
        items: requested
          ? [
              {
                game: 1,
                preset: "High",
                state: "ready",
                updated: 1700000000,
                prediction: { low: 30, high: 50, limit: "GPU" },
              },
            ]
          : [],
      },
    }),
  );
  await page.route("**/api/estimates", async (route) => {
    expect(route.request().postDataJSON()).toEqual({
      version: 1,
      game: null,
      preset: "High",
    });
    requested = true;
    await route.fulfill({ json: { queued: 1 } });
  });
  await page.reload();
  await page.getByRole("button", { name: "Estimate library" }).click();
  await expect(page.getByText("30–50 FPS")).toBeVisible();
  await expect(page.getByText("42 FPS")).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.getByText("30–50 FPS")).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);

  await expect(page.getByText(/Estimate · High/)).toBeVisible();
});
