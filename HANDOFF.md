# RigScope handoff for Claude and Codex

Development snapshot from 2026-12-30.
Snapshot of past work only. Current user instructions and newer commits take precedence.

## Resume here

- Last verified application release [e25d35e](https://github.com/BallisticOK/RigScope/commit/e25d35e4c4a5fac48ce055e62c4681b2fac44caa). Check the current branch and recent commits before resuming.
- [plan.md](plan.md) is the 39-section specification. [TODO.md](TODO.md) is the public checklist with a phase overview, per-section counts and source line comments. Keep the counts and checkboxes in sync. Entries overlap and include optional requirements. Counts do not measure product completion.
- Phase 1 is incomplete despite some later features being live. The user wants continued implementation, frequent progress updates, working deployments and an accurate public TODO. Their highest recent priority is trustworthy FPS estimates for each CPU and GPU combination without requiring users to run tests.
- Recommended next work is measured benchmark research and validation, especially sections 7-9, 13 and 25. Start with a small, legally reusable, independently verifiable dataset. Preserve citations, dates, test conditions and revisions. Measure error on held-out tests by game and hardware, report sample size, median absolute percentage error and range coverage. Do not claim near-perfect accuracy from passing software tests.
- Other major gaps include shared PCs and permissions, structured hardware and aliases, URL import, background research schedules, analytics, desktop agent and pairing, recovery drills and release security checks. Consult the detailed checklist.

## What works

- FastAPI and SQLAlchemy in main.py and db.py, Alembic migrations, PostgreSQL in Docker, SQLite for local development. React and TypeScript in web/src.tsx and web/Forecast.tsx. The backend serves the built frontend.
- Account isolation, profile, versioned PCs, manual journal, password changes, offline password reset, sessions and opt-in authenticator MFA in factors.py. Users must enroll themselves. Password recovery and second-factor backup codes have different roles.
- The 57 global titles from catalog.json were imported and verified. Member submissions stay private pending review. Only game metadata is published on approval. Private results must stay owner-scoped. Admin supports user access changes, moderation, benchmark sources and audit events.
- predictions.py runs a database-backed queue in one Uvicorn process. Keep a single consumer until jobs have atomic claiming. User requests one game or all games for a PC snapshot and preset. Up to six titles per batch. Send only titles, CPU, GPU, memory, resolution and preset to the configured provider. Never send notes or account details.
- Optional OpenAI-compatible chat completions use LLM_BASE_URL, LLM_API_KEY and LLM_MODEL. Keep credentials in server configuration and out of source control, logs and browser bundles.
- Native rendering with RT, upscaling and frame generation off. Revision 2 takes the lower endpoint of each CPU/RAM and GPU ceiling range. Overlap means uncertainty. Same-account component estimates are reused for matching inputs across upgrades. Legacy ranges refresh on request. An unchanged CPU previously got contradictory predictions across GPU changes. Reuse improves consistency but can also preserve inaccurate inputs.
- Admin-reviewed matching benchmark records take priority. Several matches use the median. Links are manually supplied and not automatically verified. No external benchmark dataset was imported. Previous source search failed. There is no validated percentage accuracy, live research crawler or automated evidence calibration. Do not present AI predictions as measurements.

## Verification

Last run passed 9 pytest tests, 3 Playwright tests, Ruff, frontend build, clean SQLite migration and deployed PostgreSQL schema check. The deployed proxy ran in an isolated database with two builds and three games. All three CPU ceilings remained stable after a GPU change. These were consistency checks only. Some dependency deprecation warnings remain.

Run in PowerShell from the repository root. Use a fresh terminal without production variables. The migration check below uses a fresh ignored database.

    uv run ruff check
    uv run pytest -q
    npm.cmd --prefix web run build
    npm.cmd --prefix web test
    $env:DATABASE_URL = "sqlite:///web/$([guid]::NewGuid()).db"
    uv run alembic upgrade head
    uv run alembic check
    Remove-Item Env:DATABASE_URL

See README.md for installation and local.cmd. The local launcher enables registration on loopback. Use disposable tests and avoid changing real accounts, credentials or journal entries.

## Deployment and safety

- The app and PostgreSQL run in Docker Compose. See README.md for deployment and test instructions. The health endpoint is /api/health. The production security review remains open.
- Preserve the private environment, database volume and MFA_KEY. Restore the same key with PostgreSQL. Back up the database before migrations and test restores in isolation.
- Deploy only reviewed files. Verify health, migration state and the served frontend after an update. Never include private infrastructure details or credentials in this handoff.
