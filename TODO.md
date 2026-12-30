# RigScope implementation checklist

RigScope is in Phase 1. Section numbers refer to the original design plan.
A checked box describes a working feature. Open boxes include unfinished portions of partially implemented features.

## Phase 1 · Core platform (§§1–7, 10, 12, 15, 17–19, 21, 23)

- [x] Serve a responsive React dashboard and FastAPI endpoints with PostgreSQL, Alembic, Docker Compose and Dockge.
- [x] Register, sign in, edit display names and revoke sessions. Restrict PC histories and FPS records to their owners.
- [x] Save several PCs, track configuration revisions, select current, previous, planned or archived status and load the example gaming PC.
- [x] Record manual estimates or reported FPS with preset and source. Filter records by type.
- [x] Add personal games, search by title or category and filter by visibility.
- [x] Let admins publish games directly, approve submissions or keep them private. Never publish the submitter's results.
- [x] Import 57 titles with HTTPS links in six categories. Skip repeat imports.
- [ ] Add password changes, recovery, MFA, session inventory, role management, sharing permissions and audit history.
- [ ] Complete onboarding, profile preferences and account deletion with explicit confirmation.
- [ ] Structure CPU, GPU, VRAM, RAM modules, drives, motherboard, OS, display, cooling, power and clock settings. Preserve historical snapshots.
- [ ] Replace the three-model starter set with searchable hardware specifications, aliases and deduplication. Add hardware administration.
- [ ] Add game metadata editing, artwork, platforms, store IDs, aliases and duplicate merging that preserves results.
- [ ] Add user management, source moderation, job controls and system settings to Admin.
- [ ] Document versioned API contracts, validation errors, permissions, limits and pagination. Add integration tests for external clients.
- [ ] Complete deployment examples, environment template, proxy configuration, registration controls and operator documentation.

## Phase 2 · Windows companion (§§26, 37–39)

- [ ] Design the versioned device and scan API, consent screens and device ownership model before shipping the client.
- [ ] Build the Windows desktop app with hardware detection, scan preview, manual corrections and one-click PC registration.
- [ ] Pair via single-use expiring codes. Store scoped credentials securely, support revocation and prevent cross-account uploads.
- [ ] Review hardware changes before creating new versions. Show devices, last sync, offline state and sync failures on the web.
- [ ] Add opt-in startup and background sync. Require confirmation to unlink or remove devices and retain benchmark history.
- [ ] Keep the agent free of remote shell or arbitrary command execution. Test disconnects, upgrades and credential rotation.

## Phase 3 · Benchmark intelligence (§§7–13, 25)

- [ ] Resolve supported game URLs to canonical IDs and metadata. Validate every redirect, block private destinations and bound download sizes and timeouts.
- [ ] Add Redis, background workers and configurable weekly schedules with retry, cancellation, run history and failure reports.
- [ ] Research comparable CPU, GPU, resolution, preset and game-version combinations. Store citations, dates, methods and source snapshots.
- [ ] Separate measured, reported, inferred and AI-assisted data. Score reliability, flag conflicts and let admins verify or reject sources.
- [ ] Estimate FPS ranges with confidence and explicit assumptions for graphics settings, ray tracing, upscaling and frame generation. Show insufficient evidence when appropriate.
- [ ] Compare builds side by side, including historical performance, percentage changes and likely bottlenecks. Validate against held-out measurements.
- [ ] Build PC and game detail pages with interactive charts, accessible tables and drill-down to supporting evidence.

## Phase 4 · Advanced features (§§14–16, 27–29, 32–35, 37)

- [ ] Add optional AI providers with server-side credentials, cost limits and traceable citations. Keep AI output separate from measured results.
- [ ] Offer opt-in hardware telemetry and benchmark capture with start/stop controls, frame times, lows and review before upload.
- [ ] Simulate upgrades by workload, compatibility, budget and expected gain. Show uncertainty.
- [ ] Add configurable notifications for completed research, hardware changes and performance alerts.
- [ ] Implement global search, advanced filters, saved views, favourites and personalised dashboards.
- [ ] Import PC configurations and export CSV, JSON, complete user data and PDF benchmark reports.
- [ ] Define plugin permissions and supported integration interfaces. Document future extension points.
- [ ] Finish responsive layouts, keyboard navigation, contrast, chart labels, loading, empty, error and recovery states.

## Phase 5 · Release readiness (§§18–20, 22–24, 30–31, 36–39)

Apply security and privacy checks throughout development.

- [x] Exercise API isolation, moderation, duplicate imports, login limits and browser save/reload flows. Check the deployed app and database health.
- [ ] Add PostgreSQL CI, role and browser coverage, migration and rollback rehearsals, desktop tests and end-to-end research fixtures.
- [ ] Audit authentication, CSRF, proxy-aware throttling, SSRF, secret handling, dependencies, logs, retention and least-privilege deployment.
- [ ] Benchmark large libraries and histories. Add indexes, caching, request limits, pagination and worker resource budgets.
- [ ] Automate encrypted off-host backups with retention, integrity checks and restore drills. Document server migration and required secrets.
- [ ] Monitor database, queue, worker, scheduler, storage, backup age and failed jobs. Expose admin health and alerts.
- [ ] Package and sign the desktop installer and updates. Verify signatures and test clean installation, upgrade and uninstall.
- [ ] Run fresh-install and upgrade tests, publish operator and user guides, record known limitations and complete the release security review.
