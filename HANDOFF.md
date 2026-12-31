# RigScope handoff for Claude and Codex

Development snapshot from 2026-12-31.
Snapshot of past work only. Current user instructions and newer commits take precedence.

## Resume here

- Releases are deployed from main. The operator gave standing permission for SSH and sudo for routine updates of this site on 2026-12-31. Destructive or unrelated work still needs approval. Compare the served asset and schema version with main to see what is live.
- Real provider check on 2026-12-31: a control table gave 3 of 3 correct results and ignored an injected instruction and a calculator figure. Most review sites refuse automated reading or publish charts as images, so scraping alone will not build the benchmark database. Member-submitted measurements are the practical source for newer hardware. Next, recalibrate the model once enough are approved.
- [plan.md](plan.md) is the 39-section specification. [TODO.md](TODO.md) is the public checklist with a phase overview, per-section counts and source line comments. Keep the counts and checkboxes in sync. Entries overlap and include optional requirements. Counts do not measure product completion.
- Phase 1 is incomplete despite some later features being live. The user wants continued implementation, frequent progress updates, working deployments and an accurate public TODO. Their highest recent priority is trustworthy FPS estimates for each CPU and GPU combination without requiring users to run tests.
- FPS accuracy now has a measured baseline. See README and data/README.md. Next steps for accuracy: collect reviewed results for hardware newer than mid-2020, then recalibrate against them. The AI ranges themselves have never been validated.
- Other major gaps: admin editing of hardware, 4K and upscaling estimates, saved views, PDF reports, agent telemetry and code signing, encrypted off-host backups and the release security review.
- Tick items with `uv run tools/todo.py LINE...`, which also refreshes the counts.

## What works

- FastAPI and SQLAlchemy in main.py and db.py, Alembic migrations, PostgreSQL in Docker, SQLite for local development. React and TypeScript in web/src.tsx and web/Forecast.tsx. The backend serves the built frontend.
- Account isolation, profile, versioned PCs, manual journal, password changes, offline password reset, sessions and opt-in authenticator MFA in factors.py. Users must enroll themselves. Password recovery and second-factor backup codes have different roles.
- The 57 global titles from catalog.json were imported and verified. Member submissions stay private pending review. Only game metadata is published on approval. Private results must stay owner-scoped. Admin supports user access changes, moderation, benchmark sources and audit events.
- predictions.py runs a database-backed queue in one Uvicorn process. Keep a single consumer until jobs have atomic claiming. User requests one game or all games for a PC snapshot and preset. Up to six titles per batch. Send only titles, CPU, GPU, memory, resolution and preset to the configured provider. Never send notes or account details.
- Optional OpenAI-compatible chat completions use LLM_BASE_URL, LLM_API_KEY and LLM_MODEL. Keep credentials in server configuration and out of source control, logs and browser bundles.
- Native rendering with RT, upscaling and frame generation off. Revision 3 takes the lower endpoint of each CPU/RAM and GPU ceiling range. Overlap means uncertainty. Same-account component estimates are reused for matching inputs across upgrades. Legacy ranges refresh on request. An unchanged CPU previously got contradictory predictions across GPU changes. Reuse improves consistency but can also preserve inaccurate inputs.
- Admin-reviewed matching benchmark records take priority. Several matches use the median. Links are manually supplied and not automatically verified. No external benchmark dataset was imported. Previous source search failed. There is no validated percentage accuracy, live research crawler or automated evidence calibration. Do not present AI predictions as measurements.

- community.py estimates FPS from bundled parameters that tools/train_model.py fits to OpenML 42737. Rows labelled fpsbenchmark in that dataset are calculator output and must stay excluded. Hardware matching returns nothing when a name is ambiguous. Keep it that way.
- fetch.py is the only client for untrusted URLs. It checks every hop and pins the connection. importer.py reads store pages. research.py runs the queue inline, or alone in the worker service when the app has RESEARCH=worker. Claims are atomic. The AI estimate queue in predictions.py is still single consumer.
- research.check() rejects any proposed result whose quote is not on the page. evidence.py owns publication, matching and change history. analytics.py ranks evidence per cell. portability.py exports and imports account data.

- devices.py pairs the Windows companion in agent/. Detected changes wait in devices.pending for the owner. agent/build.py must use Python 3.12 because PyInstaller 6.16 cannot bundle Tcl 9, and it starts the finished file to prove it works. Tag companion-vX.Y.Z to release.
- submissions.py takes measured FPS from members. Results join the findings queue with submitter set and no run, and only an admin approval publishes them. Published member results carry member: true and no source URL, so rechecks skip them. One active result per member and configuration.
- lookup.py gives AI estimates live web evidence through the bundled SearXNG `search` service. predictions.converse() runs the tool loop, grounded() keeps only FPS values found in the cited text and sets the basis label. Never trust the model for either. Bing returned unrelated decoy pages and several engines block servers, so engines are asked by name in rotation. Games whose details.platforms has no PC entry are skipped (GTA VI is set to consoles). A failed batch is retried once per game before it is marked failed. Prediction revision is 3 and older or empty estimates refresh on request.
- Database work in background loops runs through asyncio.to_thread. SQLite allows one writer, so waiting on the event loop would block the request that holds the lock.
- web/Library.tsx is the cover grid and web/Cover.tsx draws a cover when a game has no store artwork. catalog.json holds checked Steam app links. The admin import replaces old search links on games without hand edits and queues a metadata job that fetches artwork.
- steam.py handles Steam OpenID sign-in, linking and owned games. Attempts live in steam_logins, are single use and bound to one browser by a Lax cookie, and return addresses come only from PUBLIC_URL. An empty users.password means Steam-only. The key goes in a header and must never appear in a URL or log. apps holds each title's review state and owned holds private playtime. Admins see owner counts, never names.
- The interface uses web/style.css with square corners, hairlines, Barlow fonts and one yellow accent. The operator asked for no glass, bubble or generic AI look. web/Shell.tsx has page addresses, the section index and the Ctrl+K menu. Games are shown as cover grids.
- search.py builds one list of items from everything the account may see and filters it in Python. A filter hides items without that attribute. New kinds must apply reachable() or visible_games(). Keys of sibling React components need a prefix, because PC and version ids can be equal.
- notices.py holds in-app notifications and users.prefs (muted kinds, favourites). Call notices.tell() with a stable key. The same mark is never repeated, and a new mark replaces the text and makes it unread. Only notices.change() writes prefs. New release dates and app versions are not covered yet.
- accounts.py deletes PCs and accounts. Published games, approved results and audit entries stay and point at an emptied `deleted#ID` user row. A new table with a user or PC reference must be added there, because SQLite does not enforce foreign keys and PostgreSQL will refuse the deletion.
- sharing.py manages shared PCs. Use core.owned(..., edit=True) for writes and core.usable_games() when attaching a game to a build, so private titles never cross accounts.

## Verification

Last local run passed 98 pytest tests, Ruff, build and SQLite migrations. CI repeats them, adds the 7 Playwright tests and PostgreSQL, builds the Compose stack and rehearses a backup and restore. Extraction ran against the real provider in a read-only check. No real article has been published through it yet.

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
