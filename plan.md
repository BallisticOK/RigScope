# Project: RigScope — Self-Hosted PC Benchmark Intelligence Platform

Act as a senior full-stack software engineer, Python developer, UI/UX designer, DevOps engineer, database architect, and hardware performance research specialist.

I want you to design and build a complete, production-ready, self-hosted web application called **RigScope**.

This is NOT a simple benchmark spreadsheet or static dashboard. It must be a fully functional, multi-user PC hardware and gaming performance intelligence platform with automated research, benchmark estimation, historical tracking, hardware profiles, game discovery, and a beautiful advanced dashboard.

You are responsible for implementing the entire application, testing it, documenting it, and preparing it for deployment through Docker and Dockge.

Do not stop after creating a plan, wireframes, or mock-ups. Build the working application.

---

# 1. Main concept

RigScope allows multiple users to:

- Create accounts and personal profiles.
- Add unlimited PC builds.
- Maintain historical, current, and planned future PC configurations.
- Add games from virtually any gaming platform using URLs.
- Automatically research game requirements and real-world benchmarks.
- Estimate FPS for each game against each saved PC configuration.
- Compare multiple PCs against each other.
- Track performance changes over time.
- Monitor new game releases and benchmark information.
- Maintain sources and confidence ratings for every performance estimate.
- View everything through an advanced, modern analytics dashboard.

The platform should support individual accounts with isolated personal data, alongside optional shared PCs and builds.

Example:

User 1: Account A
- Main Gaming PC
- Old Gaming PC
- Future Upgrade Build
- Server PC

User 2: Account B
- Gaming PC
- Laptop
- Future PC Build

Each user manages their own hardware and can optionally share a PC with another user.

---

# 2. Technology stack

Use the following preferred stack:

Backend:
- Python 3.12+
- FastAPI
- SQLAlchemy 2
- Alembic migrations
- Pydantic
- PostgreSQL

Frontend:
- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- Recharts or Apache ECharts
- Framer Motion

Additional infrastructure:
- Redis for caching and background tasks.
- Celery or Dramatiq for background jobs.
- WebSockets or server-sent events for live task updates.
- Playwright for automated frontend tests.
- Pytest for backend testing.

Use Docker Compose for deployment.

All services must run independently and be configurable through environment variables.

---

# 3. Design and appearance

I want a seriously polished, futuristic, premium-looking interface.

Design direction:
- Dark cyber/technology aesthetic.
- Teal and cyan accents.
- Subtle gradients.
- Glass-like panels.
- Modern typography.
- Smooth animations.
- Responsive layouts.
- Professional data visualisations.
- Excellent desktop experience, while remaining mobile-friendly.

The interface should feel like a combination of:
- A professional hardware monitoring platform.
- A premium analytics dashboard.
- A modern gaming statistics application.

Avoid generic Bootstrap dashboards.

Use consistent spacing, icons, component styles, loading states, skeleton screens, notifications, and empty states.

The application should have a proper sidebar, top navigation, user avatar/profile menu, global PC selector, and notification centre.

---

# 4. User accounts and permissions

Implement a complete authentication system.

Features:
- Registration.
- Login/logout.
- Secure password hashing.
- Password reset.
- Session management.
- User profiles.
- Avatar uploads.
- Account settings.
- Optional email verification.
- Admin role.
- Normal user role.
- Shared PC permissions.

Users must only see their own private PCs and data unless a PC has explicitly been shared.

An administrator should have a separate admin dashboard.

Implement proper authorization checks in the backend, not just hidden frontend controls.

---

# 5. Hardware and PC management

This is one of the most important sections.

Users must be able to create unlimited PC profiles.

Each PC should support:

CPU:
- Manufacturer.
- Model.
- Architecture.
- Cores.
- Threads.
- Base clock.
- Boost clock.
- Cache.
- TDP.

GPU:
- Manufacturer.
- Model.
- VRAM.
- Memory type.
- Architecture.
- Core specifications.
- Power limit.

Memory:
- Total RAM.
- DDR generation.
- Number of modules.
- Channel configuration.
- Frequency.
- Timings where known.

Storage:
- Drive type.
- SSD/HDD.
- Interface.
- Capacity.

Other:
- Motherboard.
- Operating system.
- Resolution.
- Monitor refresh rate.
- Cooling configuration.
- Power supply.
- Case.
- Notes.

Allow hardware components to be selected from a searchable hardware database.

Allow manual entries for unknown or custom hardware.

PC status:
- Current.
- Previous.
- Planned.
- Archived.

Support upgrade history.

For example:
- Original configuration.
- GPU upgrade.
- RAM upgrade.
- CPU upgrade.
- Future planned configuration.

Never overwrite historical configurations. Preserve the ability to see how a PC performed before and after upgrades.

Each PC should have its own dashboard and performance history.

---

# 6. Hardware database

Build a reusable hardware database.

Support:
- Intel CPUs.
- AMD CPUs.
- NVIDIA GPUs.
- AMD GPUs.
- Intel GPUs.
- Desktop hardware.
- Laptop hardware.

Store hardware specifications and aliases.

Prevent duplicate hardware entries through manufacturer/model normalization.

Allow administrators to add, edit, merge, and correct hardware records.

Include a hardware comparison engine.

Allow users to compare two or more PC configurations and see:
- CPU performance differences.
- GPU performance differences.
- VRAM differences.
- Memory differences.
- Estimated gaming performance differences.
- Bottleneck analysis.
- Upgrade recommendations.

Never treat synthetic benchmark scores as direct gaming FPS measurements.

---

# 7. Game database and universal game URL importer

I want an admin interface where I can paste a game URL from virtually any gaming platform.

Examples:
- Steam.
- Epic Games Store.
- GOG.
- Ubisoft Connect.
- EA App.
- Microsoft Store.
- Xbox.
- PlayStation.
- Battle.net.
- itch.io.
- Official game websites.
- Other gaming storefronts.

The importer should attempt to identify:
- Game title.
- Developer.
- Publisher.
- Release date.
- Store/platform.
- Game description.
- Cover image.
- Genre.
- System requirements.
- Supported operating systems.
- Store identifiers.

Create a flexible importer architecture using individual platform adapters.

If a platform is not recognized, attempt generic page metadata extraction.

Provide a manual correction interface when automatic extraction fails.

Do not assume every URL can be accessed or scraped. Respect website terms, robots policies, authentication restrictions, and rate limits.

Never silently invent game information.

---

# 8. Automated benchmark research engine

This is the core feature.

For every game and saved PC configuration, research available real-world gaming benchmark information.

Research:
- YouTube benchmark videos.
- Published benchmark articles.
- Hardware review websites.
- Gaming performance databases.
- Public benchmark datasets.
- Community benchmark submissions.
- Official system requirements.
- Independent hardware testing.

Use multiple sources where possible.

Search for combinations such as:

Game + CPU + GPU + RAM + resolution + graphics preset + FPS.

For example:

Cyberpunk 2077
Intel Core i7-6700
RTX 2060 6GB
16GB DDR4 dual-channel
1080p High
Average FPS
1% low
0.1% low

The research engine must distinguish between:

1. Direct benchmark:
   An actual benchmark using the same or sufficiently similar hardware.

2. Comparable benchmark:
   A benchmark using similar hardware, with documented differences.

3. Estimated benchmark:
   An estimate calculated from available comparable data.

4. Unknown:
   Insufficient evidence to provide a responsible estimate.

Every result must include:
- Game.
- PC configuration.
- Resolution.
- Graphics preset.
- Average FPS.
- 1% low FPS.
- 0.1% low FPS when available.
- Source URL.
- Source publication date.
- Research date.
- Benchmark methodology.
- Confidence rating.
- Whether the result is measured or estimated.
- Any important hardware differences.

Never fabricate benchmark measurements.

Never present an estimated FPS value as an actual measured result.

If no reliable data exists, display "Insufficient benchmark data".

---

# 9. FPS estimation engine

Build a modular performance estimation engine.

It should consider:
- CPU performance.
- GPU performance.
- VRAM capacity.
- System RAM.
- RAM configuration.
- Game engine.
- Graphics settings.
- Resolution.
- Upscaling technologies.
- Ray tracing.
- CPU bottlenecks.
- GPU bottlenecks.
- Storage where relevant.

Support:
- 720p.
- 1080p.
- 1440p.
- 4K.
- Custom resolutions.

Graphics presets:
- Lowest.
- Low.
- Medium.
- High.
- Ultra.
- Custom.

Technologies:
- DLSS.
- FSR.
- XeSS.
- Frame generation.
- Ray tracing.
- Path tracing.

The engine should use real benchmark data as its foundation.

Where actual data is unavailable, estimates must be explicitly labelled and have a confidence score.

Do not simply multiply GPU benchmark scores to calculate FPS.

Do not claim that a CPU/GPU combination has been physically tested when it has not.

Keep estimation methodology modular so better algorithms and datasets can be integrated later.

---

# 10. Advanced dashboard

Create a premium dashboard with interactive charts.

Main dashboard:
- Total registered PCs.
- Total tracked games.
- Available benchmark records.
- Research jobs running.
- Recent discoveries.
- Recently updated benchmarks.
- Hardware performance overview.
- Best performing PC.
- Upcoming hardware upgrades.

PC dashboard:
- CPU/GPU details.
- RAM configuration.
- Estimated performance summary.
- Gaming performance charts.
- Performance distribution.
- Hardware bottleneck indicators.
- Upgrade comparison.
- Historical changes.

Game dashboard:
- Game information.
- Cover artwork.
- System requirements.
- Available benchmark sources.
- Performance across all saved PCs.
- Graphics preset comparisons.
- Resolution comparisons.
- Historical benchmark records.

Build comparison dashboard:
- Select multiple PCs.
- Compare hardware.
- Compare FPS.
- Compare 1% lows.
- Compare performance per resolution.
- Highlight the strongest configuration.

---

# 11. Advanced graphs and visualisations

I want proper interactive data visualisations.

Implement:
- FPS comparison bar charts.
- Average FPS versus 1% low charts.
- Performance over time line charts.
- CPU/GPU comparison charts.
- Hardware upgrade impact charts.
- Resolution scaling charts.
- Graphics preset comparisons.
- Performance distribution graphs.
- Radar charts for hardware comparisons.
- Historical benchmark timelines.

Charts should support:
- Tooltips.
- Legends.
- Filtering.
- Zooming where useful.
- Multiple PC selections.
- Multiple games.
- Different resolutions.
- Different presets.

Make all charts responsive and readable.

Never use fake sample data in the production dashboard.

Use clearly labelled demo data only in development mode.

---

# 12. Admin dashboard

Build a comprehensive administrator interface.

Admin sections:

Games:
- Add games manually.
- Import games using URLs.
- Edit game information.
- Merge duplicates.
- Manage artwork.
- Manage platform identifiers.

Hardware:
- Add CPUs.
- Add GPUs.
- Edit hardware specifications.
- Merge duplicates.
- Manage aliases.

Benchmark sources:
- View sources.
- Verify sources.
- Flag unreliable sources.
- Correct benchmark records.
- Delete incorrect records.
- Review confidence ratings.

Research jobs:
- View queued jobs.
- View running jobs.
- Retry failed jobs.
- Cancel jobs.
- Inspect errors.
- See source discovery progress.

Users:
- View users.
- Manage accounts.
- Suspend accounts.
- Manage permissions.
- View shared PC access.

System:
- Database status.
- Redis status.
- Worker status.
- API health.
- Storage usage.
- Scheduled tasks.
- Application logs.

Include audit logs for important administrator actions.

---

# 13. Automated research and weekly updates

Build an automated scheduler.

Default:
- Weekly benchmark research.
- Weekly game database refresh.
- Weekly hardware database refresh.
- New game discovery.
- Recheck outdated benchmark sources.

Allow administrators to configure:
- Research frequency.
- Research limits.
- Maximum concurrent jobs.
- Websites and sources to prioritize.
- Websites and sources to exclude.
- Automatic approval versus manual approval.

New information should not overwrite good existing benchmark records without preserving history.

Record:
- What changed.
- Previous value.
- New value.
- Source.
- Research date.
- Confidence change.

Allow users to manually trigger research for a particular game and PC.

Use background workers so research never blocks the main web application.

Include retry handling and rate limiting.

---

# 14. AI-assisted research

Implement an optional provider-based AI integration layer.

Support configurable providers using API keys and compatible endpoints.

Potential providers:
- OpenAI-compatible APIs.
- Anthropic.
- Local Ollama servers.
- Other compatible providers.

AI may help:
- Extract information from sources.
- Summarise benchmark findings.
- Identify hardware differences.
- Classify benchmark relevance.
- Explain performance limitations.

AI must never invent a source or turn an unsupported guess into a measured benchmark.

Keep the application usable without an AI provider.

Allow administrators to choose the provider and model.

Store API keys securely in environment variables or an appropriate secret store.

---

# 15. Search and filtering

Implement global search for:
- Games.
- CPUs.
- GPUs.
- PCs.
- Benchmark records.
- Users (admin only).

Provide advanced filters:
- Platform.
- Manufacturer.
- CPU.
- GPU.
- RAM.
- Resolution.
- Graphics preset.
- FPS range.
- Benchmark confidence.
- Measurement type.
- Release date.

Allow sorting and pagination.

---

# 16. Export and import

Support:
- CSV export.
- JSON export.
- PC configuration export.
- Benchmark report export.
- PDF benchmark reports.
- Full user data export.

Allow importing existing hardware configurations.

Make backups straightforward.

---

# 17. API

Create a documented REST API.

Use:
- OpenAPI.
- Authentication.
- Authorization.
- Pagination.
- Validation.
- Rate limiting.

Provide endpoints for:
- Users.
- PCs.
- Hardware.
- Games.
- Benchmarks.
- Research.
- Comparisons.
- Dashboard statistics.

Include API documentation through FastAPI Swagger UI.

---

# 18. Docker and Dockge deployment

Support self-hosting on Debian or Ubuntu with Docker and Dockge.

Create a complete deployment package.

Required files:

- Dockerfile
- docker-compose.yml
- .env.example
- .dockerignore
- README.md
- Alembic configuration
- Database migrations
- Health checks
- Startup scripts
- Backup scripts
- Restore scripts

Services:
- rigscope-web
- rigscope-worker
- rigscope-scheduler
- rigscope-postgres
- rigscope-redis

Use persistent Docker volumes.

All services must have restart policies.

Use health checks and dependency conditions.

Make the Docker Compose file suitable for importing into Dockge as a stack.

Do not require Docker-in-Docker.

Do not expose PostgreSQL or Redis publicly.

The application should listen on an internal configurable port, default 8000.

Support reverse proxy deployment through Nginx Proxy Manager.

Support HTTPS termination at the reverse proxy.

Provide instructions for configuring a domain such as:

rigscope.example.com

Include instructions for:
1. Uploading the project to the server.
2. Creating the Dockge stack.
3. Configuring environment variables.
4. Starting the services.
5. Creating the first administrator.
6. Configuring the reverse proxy.
7. Backing up the database.
8. Updating the application.

---

# 19. Security and reliability

Implement:
- Secure password hashing.
- CSRF protection where applicable.
- XSS protection.
- SQL injection protection.
- SSRF protection for URL importers.
- File upload validation.
- Rate limiting.
- Secure cookie settings.
- Permission checks.
- Input validation.
- Audit logging.
- Secrets management.
- Database backups.

URL importing is particularly important: block private IP ranges, localhost, internal network addresses, cloud metadata endpoints, unsafe redirects, and DNS rebinding attempts.

Do not allow users to use the URL importer as an unrestricted proxy.

---

# 20. Performance and scalability

The application should be suitable for a small self-hosted server but architected to scale.

Requirements:
- Efficient database queries.
- Pagination.
- Caching.
- Background jobs.
- Database indexes.
- Avoid loading entire benchmark datasets into memory.
- Limit research concurrency.
- Configurable worker counts.
- Graceful shutdown.
- Structured logging.

Make CPU and memory usage configurable.

---

# 21. Initial hardware and game data

Create initial example records using the following reference PC configuration:

PC name: Main Gaming PC

CPU: Intel Core i7-6700
GPU: NVIDIA GeForce RTX 2060 6GB
RAM: 16GB DDR4
Memory configuration: 2×8GB dual-channel
Storage: SSD
Resolution: 1920×1080
Motherboard: MSI H110M PRO-VD PLUS

Support tracking this reference configuration as a saved PC.

Existing performance estimates may be imported as historical estimated records, but they must be labelled as estimates and must not be represented as verified physical benchmark results.

Allow users to add games including:
- GTA V Legacy.
- GTA V Enhanced.
- FiveM.
- Rust.
- Minecraft.
- Cyberpunk 2077.
- Red Dead Redemption 2.
- Fortnite.
- Marvel Rivals.
- Spider-Man 2.
- Helldivers 2.
- Sons of the Forest.
- DayZ.
- Palworld.
- Watch Dogs 2.
- Battlefield 2042.
- Escape from Tarkov.
- BeamNG.drive.
- Resident Evil 4 Remake.
- The Forest.
- Project Zomboid.
- 7 Days to Die.
- Subnautica.
- Subnautica: Below Zero.
- Far Cry series.
- Additional games can be added at any time.

Do not fabricate benchmark records for these games.

---

# 22. Testing and quality assurance

Write automated tests for:
- Authentication.
- User isolation.
- Shared PC permissions.
- Hardware management.
- Game importing.
- Benchmark creation.
- Benchmark confidence.
- Research job scheduling.
- SSRF protection.
- API endpoints.
- Database migrations.

Test the Docker Compose deployment.

Ensure the frontend builds successfully.

Ensure database migrations work on a clean installation.

Fix errors rather than documenting them as known issues.

---

# 23. Development workflow and deliverables

Build the project in logical stages:

Stage 1:
Architecture, database, authentication, Docker infrastructure.

Stage 2:
Hardware database and PC profile management.

Stage 3:
Game database and URL importer.

Stage 4:
Benchmark database and performance estimation engine.

Stage 5:
Research engine and background jobs.

Stage 6:
Dashboard, charts, comparisons, and analytics.

Stage 7:
Admin interface and user sharing.

Stage 8:
Testing, security, documentation, deployment.

Do not leave important features as empty placeholder pages.

Do not use hardcoded frontend statistics to make the dashboard appear functional.

If an external API requires credentials, build the integration and document the required configuration. The rest of the application must continue working without those credentials.

Create a clean and understandable project structure.

Maintain a TODO file for genuinely incomplete integrations, but complete all core functionality.

At completion, provide:

1. Full source code.
2. Docker Compose deployment.
3. Dockge installation instructions.
4. Environment variable documentation.
5. Administrator setup instructions.
6. Database backup and restore instructions.
7. Testing results.
8. Security notes.
9. Known external API limitations.
10. A list of features that are genuinely implemented versus still pending.

**Final objective** — Deliver a fully functional, attractive, self-hosted multi-user PC benchmarking and hardware intelligence platform deployable through Dockge on a custom domain. Support household PC tracking and games across all supported platforms.


---

# 24. Advanced security, privacy and protection requirements

Treat public deployment on a custom domain as a security boundary. Account for malicious users and automated abuse.

Build with a security-first approach.

## Authentication security

Implement:
- Argon2id password hashing.
- Secure session management.
- Short-lived access tokens where appropriate.
- Refresh token rotation if using JWT authentication.
- Login rate limiting.
- Account lockout or progressive delays after repeated failed attempts.
- Password strength checks.
- Secure password reset tokens.
- Session revocation.
- Logout from all devices.
- Optional two-factor authentication using TOTP.
- Recovery codes for two-factor authentication.
- Secure cookie configuration.
- Protection against session fixation.
- Protection against brute-force attacks.

Never store plaintext passwords, authentication tokens, or recovery codes.

Never expose secrets in API responses, application logs, frontend code, or error messages.

## Authorization and account isolation

Implement strict multi-user data isolation.

A user must never be able to access another user's:
- PCs.
- Hardware configurations.
- Private benchmark collections.
- Personal notes.
- Account settings.
- Private research history.
- API keys.

Use backend authorization checks for every protected resource.

Never trust user IDs supplied by the frontend.

Implement explicit ownership checks and shared-resource permissions.

Support:
- Private.
- Shared with selected users.
- Administrator-managed.

Administrators should not automatically have unrestricted access to private user content unless explicitly required for an administrative operation and appropriately audited.

## Network and API security

Implement:
- HTTPS deployment documentation.
- Strict CORS allowlists.
- Security headers.
- Content Security Policy.
- HSTS when HTTPS is correctly configured.
- Request size limits.
- API rate limiting.
- Input validation.
- Output encoding.
- SQL injection protection.
- XSS protection.
- CSRF protection where applicable.
- Secure error handling.
- API authentication and authorization.
- Protection against mass assignment.
- Protection against insecure direct object references.

Never expose internal stack traces to normal users.

Provide useful errors without disclosing internal infrastructure details.

## SSRF protection and URL importer security

The game URL importer and benchmark source fetcher are potential attack surfaces.

Implement strict SSRF protection.

Block:
- localhost.
- 127.0.0.0/8.
- Private IPv4 ranges.
- Private IPv6 ranges.
- Link-local addresses.
- Cloud metadata endpoints.
- Internal Docker network addresses.
- Internal DNS names.
- Localhost aliases.
- Non-public IP destinations.

Resolve DNS before making requests and validate the actual resolved destination.

Revalidate destinations after redirects.

Protect against DNS rebinding.

Only allow HTTP and HTTPS.

Restrict redirects, response sizes, connection times, download sizes and content types.

Never allow URL import functionality to become an unrestricted proxy.

Do not execute downloaded files or scripts.

Do not automatically open arbitrary user-supplied URLs inside an administrator's browser.

Use safe parsing and sanitization for extracted metadata.

---

# 25. Data integrity, provenance and benchmark trust

Benchmark accuracy is one of the most important parts of RigScope.

Implement a complete provenance system.

Every benchmark record must retain:
- Original source URL.
- Source name.
- Source type.
- Original publication date where known.
- Date collected.
- Collection method.
- Hardware tested.
- CPU.
- GPU.
- RAM.
- Resolution.
- Graphics settings.
- Average FPS.
- 1% lows.
- 0.1% lows when available.
- Upscaling configuration.
- Ray tracing configuration.
- Game version where available.
- Driver version where available.
- Measurement or estimation classification.
- Confidence level.

Never silently replace benchmark information.

Store revisions so that previous results can be inspected.

Allow sources to be:
- Unverified.
- Pending review.
- Verified.
- Questionable.
- Rejected.

Create duplicate detection for benchmark records.

Do not treat repeated copies of the same original benchmark as independent sources.

Build a source reliability scoring system that considers:
- Source reputation.
- Methodology transparency.
- Hardware matching.
- Game version matching.
- Recency.
- Availability of actual measured results.
- Reproducibility.

Display a clear explanation of why a result received its confidence rating.

Do not create false precision. A benchmark estimate of 73.42 FPS is not justified if the evidence only supports an approximate range.

Allow estimated results to be displayed as ranges, for example:

60–75 FPS estimated.

---

# 26. Windows RigScope Agent

Plan and implement an optional lightweight Windows companion application.

Its purpose is to detect real PC hardware automatically and register that hardware with the RigScope server.

Technology preference:
- Python initially, with the option to package into a standalone Windows executable.
- PySide6 for a lightweight desktop interface if needed.
- Hardware detection through reliable Windows APIs and established libraries.

Detect:
- CPU model.
- CPU cores and threads.
- CPU frequency where available.
- GPU model.
- GPU VRAM.
- Multiple GPUs.
- Installed RAM.
- RAM modules where accessible.
- Motherboard.
- BIOS information.
- Storage devices.
- Windows version.
- Display resolution.
- Monitor refresh rate where accessible.

Optional:
- GPU driver version.
- CPU and GPU temperature where available.
- Current CPU/GPU utilisation.
- RAM utilisation.
- Storage utilisation.

Do not require administrator permissions for basic hardware detection unless absolutely necessary.

## Agent security

Each registered PC must have its own unique enrollment credential.

Use:
- One-time enrollment tokens.
- Revocable device credentials.
- HTTPS-only communication.
- Signed or authenticated requests.
- Device identity.
- Rate limiting.
- User ownership verification.

Never embed a shared server-wide API key in the executable.

Do not transmit files, browsing history, personal documents, passwords, or unrelated system information.

The user must explicitly enable optional telemetry.

Provide a visible pause/disable control.

The agent must not:
- Overclock hardware.
- Change BIOS settings.
- Install drivers.
- Modify Windows configuration.
- Run benchmarks without permission.
- Execute remote commands.
- Act as a remote administration tool.

## Agent dashboard

The web interface should show:
- Registered devices.
- Last seen.
- Hardware changes.
- Agent version.
- Connection status.
- Telemetry settings.
- Device revocation controls.

If hardware changes, ask the user to confirm whether this is an upgrade or a replacement configuration.

Keep historical hardware snapshots.

---

# 27. Optional real benchmark collection

Eventually support real benchmark submissions from users.

Users should be able to submit:
- Game.
- PC configuration.
- Game version.
- Resolution.
- Graphics preset.
- Average FPS.
- 1% low.
- 0.1% low.
- Benchmark duration.
- Benchmark methodology.
- Optional screenshots or logs.

Require confirmation that the submitted result is genuine.

Submissions should initially enter a moderation queue.

Implement:
- Duplicate detection.
- Suspicious result detection.
- Hardware mismatch detection.
- Implausible FPS detection.
- Submission rate limiting.
- User reputation.
- Moderator approval.
- Source evidence.

Do not let unverified submissions automatically become trusted benchmark records.

Allow users to report inaccurate results.

---

# 28. Smart hardware upgrade recommendations

Create an optional upgrade analysis system.

Given a selected PC, identify potential improvements.

Examples:
- GPU upgrades.
- CPU upgrades.
- RAM capacity upgrades.
- RAM configuration improvements.
- Storage upgrades.

Compare the current configuration against hypothetical upgrade configurations.

Display:
- Estimated FPS improvement.
- Estimated 1% low improvement.
- VRAM differences.
- CPU limitations.
- GPU limitations.
- Compatibility considerations.
- Evidence confidence.

Support hypothetical configurations without overwriting the original PC.

Allow users to save planned builds.

Do not automatically recommend expensive components without explaining the expected benefit.

Do not claim compatibility unless the relevant motherboard, socket, memory and power requirements have been checked.

If prices are introduced later, clearly identify their country, currency, merchant and collection date.

---

# 29. Smart notifications and alerts

Create a notification system.

Notify users about:
- New benchmark discoveries.
- Updated FPS estimates.
- New game releases.
- Failed research jobs.
- Hardware changes detected by RigScope Agent.
- Shared PC access changes.
- New application versions.
- Scheduled maintenance.

Allow users to configure notification preferences.

Support in-app notifications first.

Optional future integrations:
- Discord webhooks.
- Email.
- Other notification providers.

Allow users to disable individual notification categories.

Do not send repeated notifications for unchanged information.

---

# 30. Backup, recovery and disaster protection

The application must be recoverable after server failure.

Implement:
- Automated PostgreSQL backups.
- Configurable backup schedule.
- Backup retention.
- Backup integrity checks.
- Restore documentation.
- Database migration backups.
- User-upload backup procedures.
- Exportable configuration.
- Recovery instructions.

Do not store database backups inside ephemeral containers.

Make it possible to move the entire RigScope installation to another server.

Document which environment variables and secrets must be preserved.

Never include passwords, private keys, or live API credentials in exported backups unless explicitly encrypted.

---

# 31. Monitoring and operational health

Create an internal operational status page for administrators.

Monitor:
- Web application health.
- PostgreSQL health.
- Redis health.
- Worker status.
- Scheduler status.
- Background queue size.
- Failed jobs.
- API response times.
- Storage consumption.
- Database size.
- Last successful backup.
- Last successful scheduled research.

Add structured logs with timestamps and severity levels.

Implement log rotation.

Avoid logging sensitive personal information.

Provide a way to download diagnostic reports with secrets and personal data redacted.

Add resource limits to Docker services where appropriate.

The application must degrade gracefully if Redis, an AI provider or an external research source becomes unavailable.

---

# 32. External integration and plugin architecture

Design RigScope so additional integrations can be added without rewriting the application.

Use modular adapters for:
- Game storefronts.
- Hardware databases.
- Benchmark sources.
- AI providers.
- Notification services.
- Data export providers.

Each integration should have:
- A clearly defined interface.
- Configuration.
- Error handling.
- Rate limits.
- Logging.
- Health status.

Allow administrators to enable or disable integrations.

Keep external API credentials server-side.

Use official APIs when available.

Respect API terms, rate limits, website terms and copyright.

Do not bypass authentication, access restrictions or anti-bot protections.

---

# 33. Advanced search, saved views and personalisation

Allow users to create saved dashboard views.

Examples:
- Current gaming PCs.
- Planned upgrades.
- Games running below 60 FPS.
- Games running above 120 FPS.
- All games at 1080p Ultra.
- All games on another account’s PC, where shared.
- Latest benchmark discoveries.

Support:
- Saved filters.
- Favourite games.
- Favourite PCs.
- Custom dashboard layouts.
- Configurable chart preferences.
- Light and dark themes.
- Accent colour selection.

Remember personal dashboard preferences across sessions.

---

# 34. Future feature architecture

Do not implement unnecessary complexity immediately, but structure the application so these features can be added later.

Potential future features:
- Linux hardware detection agent.
- macOS hardware detection agent.
- Automatic benchmark execution.
- Integration with Steam libraries.
- Integration with game launchers.
- Public PC profile pages.
- Public benchmark sharing.
- Community hardware database.
- Community benchmark leaderboard.
- Hardware price tracking.
- Australian hardware pricing in AUD.
- Upgrade cost versus FPS improvement.
- Game compatibility ratings.
- Game settings recommendations.
- Automatic detection of new PC games.
- Game patch performance tracking.
- GPU driver performance tracking.
- Machine-learning-assisted performance estimation.
- Multiple server installations synchronised together.

The architecture must not prevent these additions.

---

# 35. UI/UX finishing requirements

Make the application feel like a complete premium software product.

Include:
- Animated dashboard transitions.
- Loading skeletons.
- Toast notifications.
- Confirmation dialogs.
- Context menus.
- Search overlays.
- Keyboard shortcuts.
- Empty-state illustrations.
- Useful onboarding.
- Tooltips for technical metrics.
- Responsive charts.
- Clear data labels.
- Consistent iconography.
- Accessible colour contrast.
- Keyboard navigation.
- Screen-reader-friendly controls.

Provide a guided first-time setup wizard.

The first administrator should be able to:
1. Create the first account.
2. Register their first PC.
3. Import their first game.
4. Start the first benchmark research job.
5. View their first performance dashboard.

Make the entire process straightforward.

Do not overwhelm new users with every advanced setting immediately.

Provide beginner-friendly explanations for technical metrics while retaining detailed information for advanced users.

---

# 36. Final security and delivery requirements

Before declaring the application complete:

1. Review the entire application for security vulnerabilities.
2. Run automated dependency vulnerability checks.
3. Run static analysis and linting.
4. Test account isolation.
5. Test authentication and authorization.
6. Test SSRF protections, including redirects and DNS rebinding scenarios.
7. Test file uploads.
8. Test malicious input handling.
9. Test database migrations.
10. Test backup and restore.
11. Test Docker startup and recovery.
12. Test background job failure handling.
13. Test rate limits.
14. Test user sharing permissions.
15. Test the Windows Agent enrollment and revocation workflow.

Do not claim that the application is secure simply because these checks passed. Document the checks performed, their results and any remaining limitations.

Never hardcode credentials.

Never commit `.env` files containing real secrets.

Include a `.gitignore` that excludes:
- Environment files.
- Database files.
- Private keys.
- API credentials.
- Local uploads.
- Logs.
- Temporary files.
- Build artefacts where appropriate.

Provide a security policy and responsible vulnerability reporting instructions.

The application must be safe to expose through a reverse proxy once configured correctly.

**FINAL PRODUCT VISION**

RigScope should support personal and household-wide PC hardware intelligence.

I want to be able to log in from anywhere, select any of our PCs, add a game from almost any gaming platform, research how well that game should run on that exact hardware, compare it against every other PC we own, track upgrades, view detailed charts, and automatically receive updated benchmark information.

I want a genuinely useful application with reliable data, beautiful analytics, proper account security, automated research, and straightforward self-hosted deployment.

Prioritise accuracy, security, maintainability and user experience over rushing out a visually impressive but unreliable application.

Build the actual product, not just a demonstration.


# 37. RigScope Desktop — Official PC Companion Application

The RigScope desktop application is a core component of this project.

I want an optional desktop application that users install on their Windows PCs. Its primary purpose is to automatically detect hardware specifications and register PC configurations with the RigScope web server.

This should eliminate the need for users to manually enter all their hardware specifications.

Build this as a proper companion application, not simply a script.

## 37.1 Supported operating systems

Initial priority:
- Windows 10.
- Windows 11.

Design the architecture to support future:
- Linux.
- macOS.

The desktop application should be independently installable and should communicate securely with the RigScope web server.

Preferred technologies:
- Python.
- PySide6 for the desktop interface.
- PyInstaller or Nuitka for standalone packaging.
- Reliable Windows hardware detection libraries and Windows APIs.

The application should not require users to install Python separately.

Provide a Windows installer or portable executable.

## 37.2 Automatic hardware detection

On first launch, automatically detect:

**CPU**
- Manufacturer.
- Exact model.
- Cores.
- Threads.
- Base frequency.
- Current frequency where available.
- Architecture.

**GPU**
- Manufacturer.
- Exact model.
- VRAM.
- Dedicated versus shared memory.
- Driver version.
- Multiple GPU detection.
- Integrated graphics detection.

**RAM**
- Total installed RAM.
- DDR generation where available.
- Number of modules where accessible.
- Module capacity.
- Frequency.
- Channel configuration where reliably detectable.

**Motherboard**
- Manufacturer.
- Model.
- Chipset where available.
- BIOS version.
- BIOS date.

**Storage**
- Drive models.
- SSD/HDD classification.
- NVMe/SATA where available.
- Capacity.
- Available space where permitted.

**Operating system**
- Windows edition.
- Windows version.
- Build number.
- System architecture.

**Displays**
- Connected monitors.
- Resolution.
- Refresh rate.
- Display model where available.

Show the detected information before registration so users can review and correct incorrect specifications.

Do not guess missing specifications.

Clearly mark fields that cannot be reliably detected.

## 37.3 One-click PC registration

After detecting hardware, display a summary:

- Detected PC name.
- CPU.
- GPU.
- RAM.
- Motherboard.
- Storage.
- Operating system.

Allow users to:
- Register this PC.
- Choose an existing PC profile to update.
- Create a new PC profile.
- Edit detected specifications.
- Save the configuration as a previous, current or planned build.

Each registered device must be associated with the authenticated user's account.

Allow a user to manage multiple registered devices.

Example:

Account A:
- Main Gaming PC.
- Secondary Gaming PC.
- Laptop.
- Server.
- Future Gaming Build.

Account B:
- Gaming PC.
- Laptop.
- Future Build.

Do not automatically merge devices belonging to different accounts.

## 37.4 Secure pairing and device enrollment

The first connection must use a secure pairing process.

Suggested workflow:

1. User installs RigScope Desktop.
2. User opens the application.
3. User signs into RigScope through a secure browser-based login or enters a one-time enrollment code.
4. The server verifies the user's identity.
5. The application registers the device.
6. The server issues a unique revocable device credential.
7. The device appears in the user's RigScope dashboard.

Security requirements:
- One-time enrollment tokens.
- Short-lived pairing codes.
- Unique device credentials.
- HTTPS-only communication.
- Credential revocation.
- Secure local credential storage using Windows Credential Manager or DPAPI.
- Device ownership verification.
- Request authentication.
- Rate limiting.
- Device-specific audit history.

Never embed a shared permanent API key inside the desktop application.

Never store user passwords in plaintext.

## 37.5 Hardware change detection

The application should periodically check whether important hardware has changed.

Examples:
- GPU replacement.
- RAM upgrade.
- CPU replacement.
- Motherboard replacement.
- Storage upgrade.

When a change is detected:

1. Record the newly detected hardware.
2. Compare it against the existing PC configuration.
3. Show the detected changes.
4. Ask the user whether this is an upgrade, replacement or correction.
5. Update the PC configuration only after confirmation.
6. Preserve the previous configuration in the PC's history.

Never silently overwrite historical hardware configurations.

## 37.6 Optional live hardware monitoring

Provide an optional monitoring mode.

When enabled, users can view:

- CPU utilisation.
- GPU utilisation.
- CPU temperature where supported.
- GPU temperature where supported.
- RAM usage.
- VRAM usage.
- CPU frequency.
- GPU frequency.
- GPU power consumption where supported.
- Storage utilisation.
- Fan speeds where supported.

This information should be displayed in the RigScope web dashboard when the user chooses to share it.

Monitoring must be:
- Disabled by default.
- Clearly indicated when active.
- Configurable.
- Pausable.
- Completely disableable.

Provide configurable update intervals.

Do not collect more data than necessary.

Never transmit live telemetry without explicit user consent.

Do not transmit passwords, documents, browser history, personal files, or unrelated system information.

## 37.7 Optional gaming benchmark capture

Plan a future-compatible feature for collecting actual gaming performance data.

Do not implement invasive game monitoring.

Only capture game performance when the user explicitly enables a benchmark session.

Potential measurements:
- Average FPS.
- 1% lows.
- 0.1% lows.
- Frame-time distribution.
- GPU utilisation.
- CPU utilisation.
- RAM usage.
- VRAM usage.
- Resolution.
- Graphics preset.
- Upscaling settings.

Provide a visible recording indicator.

The user must be able to stop recording immediately.

Never inject code into games, bypass anti-cheat systems, or interfere with protected game processes.

Prefer legitimate external monitoring and benchmark tools.

Benchmark submissions must include enough information to reproduce and evaluate the result.

Do not label estimated performance as an actual measurement.

## 37.8 Desktop application interface

Create a polished desktop UI matching the RigScope website.

Include:

- Dashboard.
- Hardware overview.
- Registered PC information.
- Hardware change history.
- Monitoring controls.
- Account connection status.
- Server connection status.
- Synchronisation status.
- Application settings.
- Privacy controls.
- Update management.

Use the same teal/cyan cyber design language.

Display:
- Connection status.
- Last successful synchronisation.
- Last hardware scan.
- Agent version.
- Current monitoring status.

Provide useful error messages when the server cannot be reached.

## 37.9 Automatic startup and background operation

Offer optional Windows startup integration.

Users should be able to choose:

- Launch manually.
- Start when Windows starts.
- Minimise to system tray.
- Run hardware detection only.
- Enable optional live monitoring.

Hardware detection and synchronisation should use minimal resources.

Do not create unnecessary background services.

The application must be easy to completely uninstall.

Uninstalling should remove local credentials and background components, but must not automatically delete the user's cloud PC history.

## 37.10 Remote management restrictions

The desktop agent is a hardware information and optional monitoring client.

It is NOT a remote administration application.

Never implement:
- Remote command execution.
- Remote shell access.
- Remote desktop access.
- Arbitrary file access.
- Remote driver installation.
- Remote software installation.
- Remote BIOS modifications.
- Remote overclocking.

The server should only be able to request permitted hardware scans and explicitly consented telemetry.

## 37.11 Desktop application updates

Implement a secure update mechanism.

Requirements:
- Version checking.
- Release notes.
- Update notifications.
- Signed release verification where supported.
- Secure download verification.
- Rollback or recovery instructions.

Never execute unverified update files.

Allow users to disable automatic updates while still receiving notifications.

## 37.12 Desktop application deliverables

Produce:
- Complete Python source code.
- Windows executable.
- Windows installer.
- Application icon and branding.
- Configuration documentation.
- Installation guide.
- Uninstallation guide.
- API integration documentation.
- Hardware detection tests.
- Secure enrollment tests.
- Device revocation tests.

The desktop application must be tested against the actual RigScope backend.

Do not create a disconnected desktop mock-up.

The website and desktop application must share the same device, user and hardware data.

---

# 38. Desktop-to-web integration

The desktop application and web dashboard must operate as one unified platform.

When a user registers a PC through the desktop application:

- It immediately appears in their web dashboard.
- Its hardware specifications populate automatically.
- The PC becomes available in game performance comparisons.
- The user can trigger game research for that configuration.
- Hardware changes appear in the PC history.
- The user can rename and manage the PC through either interface.

When a PC is deleted or its access is revoked, the desktop application must respect that change.

Device deletion must require confirmation.

Preserve historical benchmark records unless the user separately requests their deletion.

---

# 39. RigScope development priority

The desktop application must be included in the actual project scope.

Prioritise implementation as follows:

**Phase 1 — Core platform**
- Web application.
- Authentication.
- User profiles.
- Hardware database.
- PC management.
- Game database.
- Benchmark database.
- Docker deployment.

**Phase 2 — Automatic hardware detection**
- Windows desktop application.
- Secure device pairing.
- Hardware detection.
- PC registration.
- Hardware synchronisation.
- Device management.

**Phase 3 — Benchmark intelligence**
- Game URL importing.
- Research engine.
- Benchmark source verification.
- FPS estimation.
- Performance comparisons.
- Historical tracking.

**Phase 4 — Advanced functionality**
- AI research integrations.
- Optional live telemetry.
- Actual benchmark submissions.
- Upgrade simulator.
- Notifications.
- Advanced analytics.

**Phase 5 — Quality and security**
- Security audit.
- Performance optimisation.
- Backup and recovery.
- Desktop installer.
- Automated testing.
- Production deployment.

The desktop agent and web application must be designed together from the beginning, even if their implementation happens in separate phases.
