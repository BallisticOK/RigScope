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

## Windows companion app

The companion fills in a PC's specs so nobody has to type them.

1. Open Profile, then Connect this PC, and download [RigScope Companion](https://github.com/BallisticOK/RigScope/releases/latest/download/RigScope-Companion.exe).
2. Create a connection link and copy it. It works once, for 15 minutes.
3. Open the app, check the detected hardware, paste the link and send.

Pressing **Check for changes** later reports new parts. RigScope then asks whether they are an upgrade, a different PC or something to ignore. Driver, BIOS, Windows and display changes do not count as upgrades.

The app reads CPU, GPU, memory, drive, motherboard, BIOS, Windows and display details without administrator rights. It does not read serial numbers, the computer name, the account name or files. It sends nothing until a button is pressed, never runs in the background, starts nothing at sign-in and accepts no commands from the server. Its credential can only report hardware for one PC, is encrypted with the Windows account and can be removed on the Profile page.

The app is not code-signed, so Windows may warn before opening it. Each release has a SHA-256 file and a build attestation: `gh attestation verify RigScope-Companion.exe --repo BallisticOK/RigScope`. Build it yourself with `uv run agent/build.py`, and see exactly what it would send with `uv run agent/rigscope_agent.py --print`.

To release a new version, change `VERSION` in agent/rigscope_agent.py and push a matching `companion-v1.2.3` tag.

## Passwords and sessions

Open **Profile** to change your password and inspect active sessions. Revoke an individual session to sign out another browser. Browser labels are approximate. Sessions created before the update have a generic label.

While signed in, enter your current password under **Account recovery** and choose **Generate recovery code**. Store the code in a password manager. It is shown once and expires after 90 days. Generating a new code replaces the previous one. The database stores only the digest.

If you forget your password, choose **Use recovery code** on the sign-in page and enter your username, saved code and new password. Recovery requires a code generated in advance. Email recovery is unavailable. Changing or resetting a password invalidates the recovery code and all old sessions. The requesting browser receives a fresh session. Generate a new code afterwards.

## Sign in with Steam

Members can sign in with Steam or connect it under **Profile → Steam**. They enter their password on Steam's own page. RigScope confirms the answer with Steam and stores the Steam ID, owned games and playtime. Disconnecting removes them.

1. Set `PUBLIC_URL` in `.env` to the address members use, such as `https://rigscope.example`. This turns on sign-in.
2. Create a key at <https://steamcommunity.com/dev/apikey> and set `STEAM_API_KEY`. This turns on the game import.
3. Run `docker compose up -d`.

Steam only shares a library when **Game details** is public in the member's Steam privacy settings. Libraries refresh once a day when the member visits. **Admin → Steam libraries** lists owned titles that are not global yet, with the number of owners but not their names. Approving a title publishes it and fetches its artwork.

A new account made with Steam has no password. Its owner can set one within 15 minutes of signing in. Accounts with two-factor authentication still need a code after Steam.

## Optional two-factor authentication

Set a persistent server-only `MFA_KEY` in the private Compose environment before enabling enrollment. Generate it once using `uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` in a private terminal. Keep an encrypted backup separately from PostgreSQL. Restore the same key with the database. Replacing or losing it blocks enrolled accounts, including backup-code use. Without the key new setup is hidden.

In **Profile → Two-factor authentication**, enter the current password and choose **Set up authenticator**. Scan the locally generated QR code or enter its key in a TOTP app. Confirm with a fresh six-digit code within ten minutes. Save the eight single-use backup codes offline. Enabling, disabling or replacing backup codes signs out other sessions.

When prompted after entering your credentials, use a fresh app code or one unused backup code. A backup code replaces the authenticator code only. Password reset still requires the separate password recovery code and the second factor. If a phone is lost, use a backup code to sign in and another to disable the old authenticator before enrolling the replacement. Keep the server clock synchronised.

## Compose and Dockge deployment

Needs Docker with Compose on Debian or Ubuntu, and a reverse proxy with HTTPS. Services are `app`, `worker` and `db`. Only `app` publishes a port, on loopback by default.

1. Copy the repository into the stack directory, for example `/opt/stacks/rigscope`.
2. Copy `.env.example` to `.env`, run `chmod 600 .env` and set `POSTGRES_PASSWORD`. The comments in the file explain every variable.
3. Start with Dockge or `docker compose up -d --build --wait`. The app applies migrations, then the worker starts.
4. Check `http://127.0.0.1:18765/api/health`.
5. In Nginx Proxy Manager add a proxy host such as `rigscope.example.com`, forward it to the host address and port 18765, request a certificate and turn on Force SSL. Set `BIND_IP` if the proxy cannot reach loopback, and firewall that address.
6. Set `REGISTRATION=open`, recreate the app, create your account, then set it back to `closed`. See Game administration below to make that account an administrator.

The app ignores forwarded client addresses, so everyone behind the proxy shares one login throttle. Add rate limiting at the proxy before wider use.

### Backup, restore and update

```sh
BACKUP_DIR=/srv/rigscope-backups scripts/backup.sh
scripts/restore.sh /srv/rigscope-backups/rigscope-DATE.dump          # rehearsal, live data untouched
scripts/restore.sh /srv/rigscope-backups/rigscope-DATE.dump --live   # asks before replacing live data
```

Backups are not encrypted and do not contain `MFA_KEY`. Copy both off the host separately. A live restore keeps the replaced database under a new name.

To update, take a backup, copy the new source over the old one while keeping `.env`, then run `docker compose up -d --build --wait`.

## Benchmark research

**Admin → Benchmark research** reads a benchmark article and lists the results it can support. An AI provider proposes results. RigScope then drops any result unless its quote appears word for word on the page, contains the FPS value and names that exact CPU or GPU model, and the other part, game and resolution also appear on the page. Remaining results wait for review with a 0 to 100 evidence score and the reasons behind it. The score measures how completely the test is described. It is not a probability.

Turn on the schedule to recheck published sources, refresh store details and search for new articles, weekly by default. Search uses the bundled service described under Web lookup. You can also paste addresses by hand. Sources that vanish or no longer show their number are flagged as questionable and leave comparisons until an admin verifies them. The page reader identifies itself as `RigScopeBot/1.0` and follows robots.txt.

Pages are fetched only from public addresses. Every redirect is resolved and checked again, and the connection goes to the checked address. Credentials, unusual ports, large pages and other content types are refused.

**Admin → Import and edit games** fills in details from a store page. Steam uses its public details endpoint. Other sites use the metadata they publish, so some fields can be missing. RigScope lists missing fields instead of guessing. Fields you correct by hand are never overwritten by a refresh.

## Analytics and your data

**Analytics** compares up to four build versions by game, preset and resolution. Each value uses the best available evidence in this order: your own measurement, reviewed test, player reports, AI estimate. Averages between builds only use games where every build has the same kind of evidence.

**Overview → Share this PC** gives another account view access, or access to add results and request AI estimates. Every version of that PC is shared. Notes and private games stay hidden, and only the owner can change hardware or access. Estimates requested by others count against the owner's hourly limit.

**Profile → Your data** exports everything as JSON or results as CSV, and imports PCs from an export.

The same page deletes an account after you type your username and password. Published games and approved results stay without your name, and server backups keep a copy until they are replaced. **Overview → Delete this PC** removes one PC. The bell in the header lists news, and **Profile → Notifications** chooses which kinds you get.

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

## Accounts and activity

In **Admin → Manage users**, search for a login name. Promoting, demoting, suspending or restoring another account requires your password and, if enrolled, a fresh second factor. Access changes sign out the affected user. Suspension blocks login and password recovery until restoration. Self-modification through these controls is disabled. Recent admin actions show the latest 100 recorded account, game and benchmark changes. The log starts at this migration.

## Reviewed benchmark sources

Use **Admin → Benchmark sources** to enter a published, measured average for a global game. Verify the source and record its publication date, test scene, patch, CPU, GPU including VRAM, memory, resolution and preset. Only native tests with ray tracing, upscaling and frame generation off qualify. Results you enter by hand are stored without fetching the link until a scheduled recheck. Withdraw bad records and submit corrections to preserve the original review history.

Matching uses the global game ID, CPU model, GPU variant, memory description, resolution and preset. Some vendor prefixes, whitespace and common resolution aliases are normalised. Include laptop and VRAM suffixes. Unspecified details, patches, scenes, cooling, power limits and driver differences can affect comparisons. Matching tests appear automatically on Overview even without AI. A single result is shown as published and multiple matches use the median. Links and individual results remain visible. No public benchmark dataset is bundled.

## Measured results from members

On the Overview page, **Share a measured FPS result** sends a test from your own PC to the admins. It asks for the average, optional lows, length, tool, scene and game version, and confirmation that it is a genuine native result. The result is saved to your own journal at once. Nobody else sees it until an admin approves it, and the submitter's name is not shown to members.

Reviewers see a completeness score and warnings when a result is far from player reports or from an already reviewed result. Exact duplicates are refused, and each member can have one published result per game, preset and configuration.

## FPS estimates from player reports

For 16 games at 720p, 1080p and 1440p, RigScope estimates a range from about 400,000 player reports collected in June 2020. No AI provider is needed. See [data/README.md](data/README.md) for the source, licence and exclusions.

The model learns a CPU ceiling and a GPU ceiling per game and takes a smooth lower limit of the two. It was tested on CPU and GPU pairs that it never saw in training.

| Held-out check | Median error | 90th percentile error | Reports inside the 80% range |
| --- | ---: | ---: | ---: |
| 1,886 configurations with unseen CPU and GPU pairs | 10.6% | 29.6% | 81.0% |
| Baseline using only game, preset and resolution | 19.2% | 60.8% | 64.9% |
| 2,189 configurations with GPUs never seen at all | 13.5% | 31.7% | 76.2% |

Error is measured against the median of at least five player reports, which is itself imprecise. Accuracy varies by game, from 6% for Rust (15 configurations) to 34% for Minecraft. `GET /api/method` returns the full table. These figures describe 2020 game versions. They say nothing about newer hardware, later patches, 4K or upscaling. RigScope shows no player-report estimate for hardware it cannot match exactly, and never maps a report to a successor such as Counter-Strike 2.

## Optional AI performance estimates

With a saved PC and at least one game, open **Overview → AI performance estimates**. Choose a game or the whole library, select Low, Medium, High or Ultra, and request estimates. Each request uses the selected version's resolution at native rendering with ray tracing, upscaling and frame generation disabled. No user measurement is required.

Configure the following server environment variables in the private Compose environment and recreate the app service.

| Variable | Purpose |
| --- | --- |
| LLM_BASE_URL | Trusted HTTPS OpenAI-compatible base URL ending in /v1. The app appends /chat/completions. |
| LLM_API_KEY | Server-only bearer credential. Leave unset to disable generation. |
| LLM_MODEL | Routing name, default auto. Use auto:fast only with a supporting provider. |

Keep credentials out of source control and browser code. Use a dedicated key with provider-side spending limits. All signed-in users can request estimates when enabled. Consider closing public registration or adding proxy limits to control usage.

The provider receives titles, CPU, GPU, memory, resolution and preset. These fields can contain free text. Avoid personal information in them. The provider may route requests to other models. Account details, notes, PC names and previous measurements are excluded.

A single Uvicorn process runs one background consumer. Jobs persist in the database and continue after the page closes. Requests group up to six titles per provider call. Each account can queue up to 240 game estimates in an hour. The same PC version, game and preset reuse the saved answer. Request estimates again to update legacy ranges and retain their prior values. Retry failed calls after a minute. A new PC version gets its own estimates. Use a single app process until distributed job claiming is implemented.

The model estimates the CPU and RAM ceiling assuming a fast GPU, and the GPU ceiling assuming a fast CPU. For each endpoint RigScope takes the lower of those two estimates. Overlap makes the limiting component uncertain. Within an account, a matching component can reuse its prior estimate for the same game, preset, memory, resolution and model route. The method does not simulate interactions or establish a statistical confidence interval.

The range describes estimated average FPS. The endpoints of the range are not percentile lows. The likely limiting component is an AI inference. Model errors remain possible. Estimates stay separate from the manual journal.

### Web lookup

Language models often do not know recent hardware. Before each request RigScope searches the web for the GPU, the CPU and each game, drops FPS calculators and unrelated pages, and gives the model numbered results. The model can search again or read a page from those results, up to three rounds. It cannot open any other address.

The model must list the FPS values it relied on. RigScope keeps a value only when that number appears in the cited text, then labels the estimate itself:

- **Backed by tests of your GPU**: a testing site or recording states an FPS value for this GPU in this game.
- **Based on similar results**: verified numbers from other hardware, settings or less reliable sites.
- **No matching test found**: general knowledge only. Treat it as a guess.

A game whose Platforms field in Admin lists no PC is never estimated. Fan sites publish predicted numbers for unreleased games.

A verified number shows that the source says it, not that the test matches your settings. Failed and empty estimates can be requested again after a minute. A full library can take around 15 minutes.

Compose includes a [SearXNG](https://docs.searxng.org) service that only the RigScope containers can reach. It sends game titles and part names to public search engines, one at a time in turn, and results are cached for a week. Change `SEARCH_ENGINES` if an engine blocks your server. Set `SEARCH_PROVIDER=brave` with `SEARCH_KEY` to use the Brave API, or `SEARCH_PROVIDER=none` to turn lookups off.
