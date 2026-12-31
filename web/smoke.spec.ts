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
  await page.getByRole("button", { name: "Games", exact: true }).click();
  // A game without artwork still gets a cover, its FPS preset and details.
  await page.getByRole("button", { name: /^42 FPS.*Rust/ }).click();
  const details = page.getByRole("dialog", { name: "Rust" });
  await expect(details.getByText("Your result")).toBeVisible();
  await details.getByRole("button", { name: "Favourite" }).click();
  await details.getByRole("button", { name: "Close" }).click();
  await expect(details).toHaveCount(0);
  await page.getByRole("button", { name: "Favourites", exact: true }).click();
  await expect(page.getByText(/^1 game,/)).toBeVisible();
  await page.getByRole("button", { name: "All", exact: true }).click();
  await page.getByLabel("Search games").fill("nothing");
  await expect(page.getByText("No games match this view.")).toBeVisible();
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByText(/Share this PC/)).toHaveCount(0);
  await page.getByLabel("Search everything").fill("rust");
  await expect(page.getByText("2 matches")).toBeVisible();
  await page.getByText("Filters", { exact: true }).click();
  await page.getByLabel("Show").selectOption("FPS");
  await expect(page.getByText("1 match", { exact: true })).toBeVisible();
  await expect(page.getByText("42 FPS")).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(375);
  await page.screenshot({ path: "test-results/search.png", fullPage: true });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.getByRole("button", { name: "Open Rust" }).click();
  await expect(
    page.getByRole("heading", { name: "Overview", exact: true }),
  ).toBeVisible();
  const saved = await (
    await page.request.get("http://127.0.0.1:8764/api/dashboard")
  ).json();
  let requested = false;
  await page.route("**/api/estimates/*", (route) =>
    route.fulfill({
      json: {
        enabled: true,
        items: requested
          ? [
              {
                game: saved.games[0].id,
                preset: "High",
                state: "ready",
                updated: 1700000000,
                prediction: {
                  low: 30,
                  high: 50,
                  limit: "GPU",
                  cpu: [65, 80],
                  gpu: [30, 50],
                  revision: 3,
                  basis: "direct",
                  sources: [
                    { url: "https://a.example/", title: "Review", fps: 41 },
                  ],
                },
              },
            ]
          : [],
      },
    }),
  );
  await page.route("**/api/estimates", async (route) => {
    expect(route.request().postDataJSON()).toEqual({
      version: saved.versions[0].id,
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
  await expect(page.getByText(/backed by tests of your GPU/)).toBeVisible();
  await page.getByText("Web results it used (1)").click();
  await expect(page.getByRole("link", { name: /Review/ })).toBeVisible();
  await page.getByText(/CPU and GPU breakdown/).click();
  await expect(page.getByText(/CPU and RAM ceiling/)).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.getByText("30–50 FPS", { exact: true })).toBeVisible();
  // Charts resize a moment after the window does.
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(375);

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
  await page
    .locator('form[data-path="account/recovery"] input[name=current]')
    .fill(second);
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

test("a late reply to an old session does not sign out", async ({ page }) => {
  const [first, second] = [randomUUID(), randomUUID()];
  let release = () => {};
  const changed = new Promise<void>((done) => (release = done));
  let calls = 0;
  await page.route("**/api/devices", async (route) => {
    if (calls++) return route.continue();
    await changed;
    await route.fulfill({ status: 401, json: { detail: "Sign in required" } });
  });
  await page.goto("http://127.0.0.1:8764");
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Username").fill(randomUUID().slice(0, 16));
  await page.getByLabel("Password").fill(first);
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByRole("button", { name: "Profile", exact: true }).click();
  await page
    .locator('form[data-path="account/password"] input[name=current]')
    .fill(first);
  await page.getByLabel("New password", { exact: true }).fill(second);
  await page.getByLabel("Confirm new password").fill(second);
  await page.getByRole("button", { name: "Change password" }).click();
  await expect(page.getByText(/^Password changed/)).toBeVisible();
  release();
  await expect.poll(() => calls).toBeGreaterThan(1);
  await expect(page.getByText(/^Password changed/)).toBeVisible();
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
  // Charts resize a moment after the window does.
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(375);
  expect(errors).toEqual([]);
});

test("share a PC and revoke access", async ({ page, browser }) => {
  const root = "http://127.0.0.1:8764";
  const headers = { "X-RigScope": "1" };
  const guest = await (await browser.newContext()).newPage();
  const names = [0, 1].map(() => randomUUID().slice(0, 16));
  const password = randomUUID();
  for (const [i, tab] of [page, guest].entries())
    await tab.request.post(root + "/api/auth/register", {
      data: { username: names[i], password },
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
  await guest.getByRole("button", { name: "Notifications, 1 new" }).click();
  await expect(
    guest.getByText(`${names[0]} lets you view Main Gaming PC`),
  ).toBeVisible();
  await guest.screenshot({ path: "test-results/notices.png" });
  await guest.getByRole("button", { name: "Close" }).click();
  await expect(
    guest.getByRole("button", { name: "Notifications", exact: true }),
  ).toBeVisible();
  await expect(guest.getByRole("button", { name: "Upgrade PC" })).toHaveCount(
    0,
  );
  await page.getByRole("button", { name: "Remove access" }).click();
  await expect(page.getByText("Share this PC (0)")).toBeVisible();
  await guest.reload();
  await expect(guest.getByText("Start with your PC")).toBeVisible();
  await page.getByText("Delete this PC").click();
  await page.getByLabel(/to confirm/).fill("Main Gaming PC");
  await page.getByRole("button", { name: "Delete PC", exact: true }).click();
  await expect(page.getByText("Start with your PC")).toBeVisible();
  await page.getByRole("button", { name: "Profile", exact: true }).click();
  await page.getByText("Permanently delete my account").click();
  await page.getByLabel(/to confirm/).fill(names[0]);
  await page.getByLabel("Password for account deletion").fill(password);
  await page.getByRole("button", { name: "Delete my account" }).click();
  await expect(page.getByText("Welcome back")).toBeVisible();
});

test("connect a PC with the companion app", async ({ page }) => {
  const root = "http://127.0.0.1:8764";
  const headers = { "X-RigScope": "1" };
  await page.goto(root);
  await page.request.post(root + "/api/auth/register", {
    data: { username: randomUUID().slice(0, 16), password: randomUUID() },
    headers,
  });
  await page.reload();
  await page.getByRole("button", { name: "Detect my specs" }).click();
  await page.getByRole("button", { name: "Create connection link" }).click();
  const link = await page.locator(".recovery code").innerText();
  const hardware = {
    cpu: "Intel Core Ultra 5 225F",
    gpu: "NVIDIA GeForce RTX 5050 8GB",
    memory: "32GB DDR5-5600",
    storage: "2TB NVMe SSD",
    motherboard: "Gigabyte Z890",
    resolution: "1920x1080",
    parts: { cpu_cores: 10, ram_modules: 2 },
  };
  const agent = "1.0.0";
  const reply = await page.request.post(root + "/api/agent/enroll", {
    data: { code: link.split("#pair=")[1], agent, hardware },
    headers,
  });
  const { token } = await reply.json();
  await expect(page.getByText(/Main PC is connected/)).toBeVisible();
  await page.request.post(root + "/api/agent/sync", {
    data: { agent, hardware: { ...hardware, gpu: "RTX 5070 12GB" } },
    headers: { ...headers, Authorization: "Bearer " + token },
  });
  await page.reload();
  await page.getByRole("button", { name: "Profile", exact: true }).click();
  await page.getByRole("button", { name: /save as an upgrade/ }).click();
  await expect(page.getByText("Upgrade saved.")).toBeVisible();
  await page.getByRole("button", { name: "Overview" }).click();
  await expect(page.getByText("RTX 5070 12GB").first()).toBeVisible();
  await page.getByText("Full specifications").click();
  await expect(page.getByRole("cell", { name: "10" })).toBeVisible();
  await page.getByRole("button", { name: "Upgrade PC" }).click();
  await page.getByText("More details (optional)").click();
  await page.getByLabel("Power supply").fill("650W");
  await page.getByText("Save", { exact: true }).click();
  // The section stays open across the save.
  await expect(page.getByRole("cell", { name: "650W" })).toBeVisible();
  await page.setViewportSize({ width: 375, height: 812 });
  // Charts resize a moment after the window does.
  await expect
    .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
    .toBeLessThanOrEqual(375);
});
