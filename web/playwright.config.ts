import { defineConfig } from "@playwright/test";
import { randomUUID } from "node:crypto";
export default defineConfig({
  timeout: 12000,
  webServer: {
    cwd: "..",
    command:
      "uv run alembic upgrade head && uv run uvicorn main:app --port 8764",
    url: "http://127.0.0.1:8764/api/health",
    env: {
      DATABASE_URL: "sqlite:///web/" + randomUUID() + ".db",
      REGISTRATION: "open",
      COOKIE_SECURE: "false",
    },
  },
});
