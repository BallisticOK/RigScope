import { execFileSync } from "node:child_process";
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
                prediction: {
                  low: 30,
                  high: 50,
                  limit: "GPU",
                  cpu: [65, 80],
                  gpu: [30, 50],
                  revision: 2,
                },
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
  await expect(page.getByText("30–50 FPS", { exact: true })).toBeVisible();
  await expect(page.getByText("42 FPS")).toBeVisible();
  await page.getByText(/CPU and GPU breakdown/).click();
  await expect(page.getByText(/CPU and RAM ceiling/)).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.getByText("30–50 FPS", { exact: true })).toBeVisible();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);

  await expect(page.getByText(/Estimate · High/)).toBeVisible();
});

test("change password and recover with a saved code", async ({ page }) => {
  const name = randomUUID().slice(0, 16);
  const first = randomUUID();
  const second = randomUUID();
  const third = randomUUID();
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const fill = (name: string, value: string) =>
    page.getByLabel(name, { exact: true }).fill(value);
  await page.goto("http://127.0.0.1:8764");
  await click("Create account");
  await fill("Username", name);
  await fill("Password", first);
  await click("Create account");
  await click("Profile");
  await expect(page.getByText(/This session/)).toBeVisible();
  await page
    .locator('form[data-path="account/password"] input[name=current]')
    .fill(first);
  await fill("New password", second);
  await fill("Confirm new password", second);
  await click("Change password");
  await expect(page.getByRole("status")).toContainText("Password changed");
  await page.locator("input[name=current]").last().fill(second);
  await click("Generate recovery code");
  const code = await page.locator(".recovery code").innerText();
  await click("I saved my code");
  await click("Sign out");
  await click("Use recovery code");
  await fill("Username", name);
  await fill("Recovery code", code);
  await fill("New password", third);
  await fill("Confirm new password", third);
  await click("Reset password");
  await click("Profile");
  await expect(
    page.getByRole("button", { name: "Generate recovery code" }),
  ).toBeVisible();
});

test("enroll an authenticator and sign in with a backup", async ({ page }) => {
  const name = randomUUID().slice(0, 16);
  const password = randomUUID();
  const click = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  async function credentials() {
    await page.getByLabel("Username", { exact: true }).fill(name);
    await page.getByLabel("Password", { exact: true }).fill(password);
  }
  await page.goto("http://127.0.0.1:8764");
  await click("Create account");
  await credentials();
  await click("Create account");
  await click("Profile");
  await page.getByLabel("Password for two-factor settings").fill(password);
  await click("Set up authenticator");
  const key = await page.locator(".authenticator code").innerText();
  await expect
    .poll(() =>
      page
        .locator(".authenticator img")
        .evaluate((img: HTMLImageElement) => img.naturalWidth),
    )
    .toBeGreaterThan(0);
  const otp = execFileSync(
    "uv",
    [
      "run",
      "--project",
      "..",
      "python",
      "-c",
      "import pyotp,sys; print(pyotp.TOTP(sys.stdin.read().strip()).now())",
    ],
    { input: key, encoding: "utf8" },
  ).trim();
  await page.getByLabel("Six-digit code").fill(otp);
  await click("Enable two-factor authentication");
  const codes = page.locator(".backupCodes code");
  await expect(codes).toHaveCount(8);
  const backup = await codes.first().innerText();
  await click("I saved my backup codes");
  await click("Sign out");
  await credentials();
  await click("Sign in");
  await page.getByLabel("Authenticator or backup code").fill(backup);
  await click("Sign in");
  await click("Profile");
  await expect(page.getByText("Enabled", { exact: true })).toBeVisible();
});

test("compare an upgrade in analytics", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().includes("401"))
      errors.push(m.text());
  });
  const api = (path: string, data: object) =>
    page.request.post("http://127.0.0.1:8764/api/" + path, {
      data,
      headers: { "X-RigScope": "1" },
    });
  await page.goto("http://127.0.0.1:8764");
  await api("auth/register", {
    username: randomUUID().slice(0, 16),
    password: randomUUID(),
  });
  const build = {
    name: "Desk",
    status: "Current",
    cpu: "Intel Core i7-6700",
    gpu: "GTX 970",
    memory: "16GB",
    storage: "SSD",
    motherboard: "Board",
    resolution: "1920×1080",
  };
  const { pc } = await (await api("pcs", build)).json();
  await api("pcs?pc=" + pc, { ...build, gpu: "RTX 2060 6GB" });
  for (const title of ["Fortnite", "Apex Legends", "Unlisted game"])
    await api("games", { title });
  await page.reload();
  await expect(page.getByText(/around \d+ FPS/).first()).toBeVisible();
  await page.getByRole("button", { name: "Analytics" }).click();
  await expect(page.getByText("Baseline", { exact: true })).toBeVisible();
  await expect(page.getByText(/^\+\d+%$/)).toBeVisible();
  await expect(page.getByText("Strongest here")).toBeVisible();
  await expect(page.locator(".recharts-surface").first()).toBeVisible();
  await page.getByText("View as table").click();
  await expect(page.getByRole("cell", { name: /Player reports/ })).toHaveCount(
    4,
  );
  await page.getByRole("combobox", { name: /^Preset/ }).selectOption("Ultra");
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  expect(errors).toEqual([]);
});

test("share a PC and revoke access", async ({ page, browser }) => {
  const root = "http://127.0.0.1:8764";
  const headers = { "X-RigScope": "1" };
  const guest = await (await browser.newContext()).newPage();
  const names = [0, 1].map(() => randomUUID().slice(0, 16));
  for (const [i, tab] of [page, guest].entries())
    await tab.request.post(root + "/api/auth/register", {
      data: { username: names[i], password: randomUUID() },
      headers,
    });
  await page.goto(root);
  await page.getByText("Add PC").first().click();
  await page.getByText("Use Main Gaming PC preset").click();
  await page.getByText("Save", { exact: true }).click();
  await page.getByText(/Share this PC/).click();
  await page.getByLabel("Share with username").fill(names[1]);
  await page.getByRole("button", { name: "Share PC" }).click();
  await expect(page.getByRole("status").first()).toContainText("Access saved");
  await guest.goto(root);
  await expect(guest.getByText("Shared by " + names[0])).toBeVisible();
  await expect(guest.getByRole("button", { name: "Upgrade PC" })).toHaveCount(
    0,
  );
  await page.getByRole("button", { name: "Remove access" }).click();
  await expect(page.getByText("Share this PC (0)")).toBeVisible();
  await guest.reload();
  await expect(guest.getByText("Start with your PC")).toBeVisible();
});
