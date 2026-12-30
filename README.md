# RigScope

Phase 1 development build. Use privately on localhost. Python 3.13 with uv, Node 24 and npm.

## Windows quick start

Run from the project root in PowerShell.

```powershell
npm.cmd --prefix web ci
npm.cmd --prefix web run build
.\local.cmd
```

Open http://127.0.0.1:18765 and create an account. Choose Add PC, then Use Main Gaming PC preset. Save it, add a game and log a result with its source. Upgrade PC appends a snapshot. Build history opens the records associated with each snapshot. No benchmarks are preloaded.

The launcher enables registration, uses HTTP cookies on loopback and migrates rigscope.db. Stop with Ctrl+C. Back up the SQLite file with the server stopped. Rebuild after frontend changes.

## Verification

```powershell
uv run pytest
uv run ruff check
uv run alembic check
Set-Location web
npx.cmd playwright install chromium
npm.cmd run build
npm.cmd test
```

Playwright starts an isolated server on port 8764 with a unique ignored SQLite file. The API and compiled React assets share a single origin. Sessions expire after 24 hours. Passwords use Argon2id. Session tokens are hashed in the database. Authentication throttling is per process and client address. New accounts have member privileges.

## Compose and Dockge staging

Copy sources including both lockfiles into the stack directory. Use compose.yaml and set POSTGRES_PASSWORD in Dockge's .env to a fresh 32-byte random hex string. The app uses DATABASE_URL assembled by Compose. The data volume persists PostgreSQL. Build and start with Dockge or docker compose up -d --build. Check /api/health on loopback port 18765.

REGISTRATION defaults to closed. Set it to open temporarily for signup, then recreate the app with registration closed. COOKIE_SECURE defaults to true and requires HTTPS. For local HTTP testing only set it to false. Keep the port private. Before wider testing configure TLS, request size limits and rate limiting at a trusted reverse proxy. The app ignores forwarded addresses so clients behind a proxy share a throttle. Do not expose this build publicly.

See TODO.md for outstanding requirements.

## Game administration

After verifying the intended username, a database operator can grant catalogue access from the Compose directory. Replace the example with the lowercase login name. Check that exactly one row was updated and reload the site.

```sh
docker compose exec db psql -U rigscope -d rigscope
```

```sql
UPDATE users SET admin = true WHERE username = 'example' RETURNING username;
```

Use **Admin → Publish game** for immediate global availability. **Game library → Add game** creates a private game and submits its title, category and optional HTTPS link for review. **Keep private** dismisses the submission without deleting it. Approval shares only game metadata. Existing private games from before this migration remain private.

To load the optional starter library, send the JSON array from [catalog.json](catalog.json) to `POST /api/admin/import` with an authenticated admin session, `Content-Type: application/json` and `X-RigScope: 1`. Each request accepts up to 200 entries. Published titles are skipped on repeat imports. Links are supplied references, including search pages. No performance measurements are imported.

Back up the database before upgrading. The catalogue migration is forward-only. Restore the previous database and matching application version together if rollback is needed.
