import { defineConfig } from "@playwright/test";
import { randomUUID, randomBytes } from "node:crypto";
export default defineConfig({
  timeout: 25000,
  expect: { timeout: 10000 },
  fullyParallel: true,
  workers: 3,
  webServer: {
    cwd: "..",
    command:
      "uv run alembic upgrade head && uv run uvicorn main:app --port 8764",
    url: "http://127.0.0.1:8764/api/health",
    env: {
      DATABASE_URL: "sqlite:///web/" + randomUUID() + ".db",
      MFA_KEY: randomBytes(32).toString("base64url") + "=",
      REGISTRATION: "open",
      COOKIE_SECURE: "false",
    },
  },
});
