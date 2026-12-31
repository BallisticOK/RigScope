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
- [x] Change passwords, reset with a saved single-use code, list active sessions and revoke individual sessions.
- [x] Enroll a time-based authenticator, verify sign-in and recovery, and issue single-use backup codes.
- [x] Manage member and admin roles, suspend and restore accounts and record administrative actions.
- [x] Share a PC with view or edit access, revoke it, and leave a shared PC.
- [ ] Complete onboarding, profile preferences and account deletion with explicit confirmation.
- [x] Structure CPU, GPU, VRAM, RAM modules, drives, motherboard, OS, display, cooling, power and clock settings. Preserve historical snapshots.
- [ ] Replace the three-model starter set with searchable hardware specifications, aliases and deduplication. Add hardware administration.
- [ ] Add game metadata editing, artwork, platforms, store IDs, aliases and duplicate merging that preserves results.
- [x] Publish or withdraw reviewed native benchmarks with source URL, date, hardware, preset and test notes.
- [x] Add source reliability flags, job controls and research settings to Admin.
- [ ] Document versioned API contracts, validation errors, permissions, limits and pagination. Add integration tests for external clients.
- [ ] Complete deployment examples, environment template, proxy configuration, registration controls and operator documentation.

## Phase 2 · Windows companion (§§26, 37–39)

- [ ] Design the versioned device and scan API, consent screens and device ownership model before shipping the client.
- [ ] Build the Windows desktop app with hardware detection, scan preview, manual corrections and one-click PC registration.
- [x] Pair via single-use expiring codes. Store scoped credentials securely, support revocation and prevent cross-account uploads.
- [ ] Review hardware changes before creating new versions. Show devices, last sync, offline state and sync failures on the web.
- [ ] Add opt-in startup and background sync. Require confirmation to unlink or remove devices and retain benchmark history.
- [ ] Keep the agent free of remote shell or arbitrary command execution. Test disconnects, upgrades and credential rotation.

## Phase 3 · Benchmark intelligence (§§7–13, 25)

- [x] Resolve supported game URLs to canonical IDs and metadata. Validate every redirect, block private destinations and bound download sizes and timeouts.
- [x] Run a separate research worker with configurable schedules, retry, cancellation, run history and failure reports. The queue lives in PostgreSQL.
- [ ] Decide whether Redis is still needed. Nothing currently requires it.
- [ ] Research comparable CPU, GPU, resolution, preset and game-version combinations. Store citations, dates, methods and source snapshots.
- [x] Separate measured, reported, inferred and AI-assisted data. Score reliability, flag conflicts and let admins verify or reject sources.
- [ ] Estimate FPS ranges with confidence and explicit assumptions for graphics settings, ray tracing, upscaling and frame generation. Show insufficient evidence when appropriate.
- [x] Compare builds side by side with percentage changes and likely bottlenecks. Validate player-report estimates on held-out hardware pairs.
- [ ] Build PC and game detail pages with interactive charts, accessible tables and drill-down to supporting evidence.

## Phase 4 · Advanced features (§§14–16, 27–29, 32–35, 37)

- [x] Queue one game or a library for a saved build and preset. Store private, low-confidence AI ranges separately from logged results.
- [ ] Extend the OpenAI-compatible adapter to additional AI providers with server-side credentials, cost limits and traceable citations. Keep AI output separate from measured results.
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

## Detailed coverage

The five phases above summarise delivery. Use the checkboxes below for individual requirements, examples, constraints and release checks. Repeated requirements appear in their original sections. An open box means work or verification remains. Optional features, example scenarios and preferred technologies retain their original scope.

Each entry carries a source line reference in a Markdown comment for comparison with the local design plan.

| Section | Open | Checked |
| --- | ---: | ---: |
| [Product acceptance](#product-acceptance) | 5 | 0 |
| [1. Main concept](#1-main-concept) | 10 | 10 |
| [2. Technology stack](#2-technology-stack) | 7 | 13 |
| [3. Design and appearance](#3-design-and-appearance) | 10 | 6 |
| [4. User accounts and permissions](#4-user-accounts-and-permissions) | 6 | 10 |
| [5. Hardware and PC management](#5-hardware-and-pc-management) | 17 | 33 |
| [6. Hardware database](#6-hardware-database) | 4 | 16 |
| [7. Game database and universal game URL importer](#7-game-database-and-universal-game-url-importer) | 9 | 20 |
| [8. Automated benchmark research engine](#8-automated-benchmark-research-engine) | 20 | 21 |
| [9. FPS estimation engine](#9-fps-estimation-engine) | 13 | 23 |
| [10. Advanced dashboard](#10-advanced-dashboard) | 19 | 13 |
| [11. Advanced graphs and visualisations](#11-advanced-graphs-and-visualisations) | 3 | 19 |
| [12. Admin dashboard](#12-admin-dashboard) | 16 | 21 |
| [13. Automated research and weekly updates](#13-automated-research-and-weekly-updates) | 3 | 19 |
| [14. AI-assisted research](#14-ai-assisted-research) | 8 | 7 |
| [15. Search and filtering](#15-search-and-filtering) | 0 | 18 |
| [16. Export and import](#16-export-and-import) | 2 | 6 |
| [17. API](#17-api) | 7 | 9 |
| [18. Docker and Dockge deployment](#18-docker-and-dockge-deployment) | 6 | 30 |
| [19. Security and reliability](#19-security-and-reliability) | 8 | 7 |
| [20. Performance and scalability](#20-performance-and-scalability) | 9 | 3 |
| [21. Initial hardware and game data](#21-initial-hardware-and-game-data) | 3 | 35 |
| [22. Testing and quality assurance](#22-testing-and-quality-assurance) | 3 | 12 |
| [23. Development workflow and deliverables](#23-development-workflow-and-deliverables) | 22 | 2 |
| [24. Advanced security, privacy and protection requirements](#24-advanced-security-privacy-and-protection-requirements) | 51 | 22 |
| [25. Data integrity, provenance and benchmark trust](#25-data-integrity-provenance-and-benchmark-trust) | 14 | 28 |
| [26. Windows RigScope Agent](#26-windows-rigscope-agent) | 9 | 44 |
| [27. Optional real benchmark collection](#27-optional-real-benchmark-collection) | 6 | 18 |
| [28. Smart hardware upgrade recommendations](#28-smart-hardware-upgrade-recommendations) | 19 | 1 |
| [29. Smart notifications and alerts](#29-smart-notifications-and-alerts) | 16 | 0 |
| [30. Backup, recovery and disaster protection](#30-backup-recovery-and-disaster-protection) | 14 | 0 |
| [31. Monitoring and operational health](#31-monitoring-and-operational-health) | 19 | 0 |
| [32. External integration and plugin architecture](#32-external-integration-and-plugin-architecture) | 17 | 1 |
| [33. Advanced search, saved views and personalisation](#33-advanced-search-saved-views-and-personalisation) | 16 | 0 |
| [34. Future feature architecture](#34-future-feature-architecture) | 21 | 0 |
| [35. UI/UX finishing requirements](#35-uiux-finishing-requirements) | 26 | 0 |
| [36. Final security and delivery requirements](#36-final-security-and-delivery-requirements) | 33 | 0 |
| [37. RigScope Desktop — Official PC Companion Application](#37-rigscope-desktop--official-pc-companion-application) | 217 | 0 |
| [38. Desktop-to-web integration](#38-desktop-to-web-integration) | 10 | 0 |
| [39. RigScope development priority](#39-rigscope-development-priority) | 34 | 0 |

<!-- plan:1 -->

## Product acceptance

- [ ] Review engineering, UX, deployment, database design and hardware research quality before release. <!-- plan:3 -->
- [ ] Deliver a production-ready self-hosted RigScope release. <!-- plan:5 -->
- [ ] Verify multi-user hardware profiles, game discovery, research, estimation, performance history and analytics together. <!-- plan:7 -->
- [ ] Test and document the complete application for Docker and Dockge. <!-- plan:9 -->
- [ ] Deliver working end-to-end features for each phase. <!-- plan:11 -->

<!-- plan:15 -->

## 1. Main concept

**Multi-user capabilities** <!-- plan:17 -->

- [x] Create accounts and personal profiles with editable display names. <!-- plan:19 -->
- [x] Allow multiple builds per account without a fixed application limit. <!-- plan:20 -->
- [x] Maintain historical, current, and planned future PC configurations. <!-- plan:21 -->
- [x] Add games from virtually any gaming platform using URLs. <!-- plan:22 -->
- [ ] Automatically research game requirements and real-world benchmarks. <!-- plan:23 -->
- [x] Estimate FPS for each game against each saved PC configuration. <!-- plan:24 -->
- [x] Compare multiple PCs against each other. <!-- plan:25 -->
- [x] Track performance changes over time. <!-- plan:26 -->
- [ ] Monitor new game releases and benchmark information. <!-- plan:27 -->
- [x] Maintain sources and confidence ratings for every performance estimate. <!-- plan:28 -->
- [ ] View everything through an advanced, modern analytics dashboard. <!-- plan:29 -->
- [x] The platform should support individual accounts with isolated personal data, alongside optional shared PCs and builds. <!-- plan:31 -->

**Example household scenarios** <!-- plan:33 -->

**Example account A** <!-- plan:35 -->

- [ ] Main Gaming PC <!-- plan:36 -->
- [ ] Old Gaming PC <!-- plan:37 -->
- [ ] Future Upgrade Build <!-- plan:38 -->
- [ ] Server PC <!-- plan:39 -->

**Example account B** <!-- plan:41 -->

- [ ] Gaming PC <!-- plan:42 -->
- [ ] Laptop <!-- plan:43 -->
- [ ] Future PC Build <!-- plan:44 -->
- [x] Each user manages their own hardware and can optionally share a PC with another user. <!-- plan:46 -->

<!-- plan:50 -->

## 2. Technology stack

**Preferred stack** <!-- plan:52 -->

**Backend** <!-- plan:54 -->

- [x] Python 3.12+ <!-- plan:55 -->
- [x] FastAPI <!-- plan:56 -->
- [x] SQLAlchemy 2 <!-- plan:57 -->
- [x] Alembic migrations <!-- plan:58 -->
- [x] Pydantic <!-- plan:59 -->
- [x] PostgreSQL <!-- plan:60 -->

**Frontend** <!-- plan:62 -->

- [x] React <!-- plan:63 -->
- [x] TypeScript <!-- plan:64 -->
- [x] Vite <!-- plan:65 -->
- [ ] Tailwind CSS <!-- plan:66 -->
- [ ] shadcn/ui <!-- plan:67 -->
- [x] Recharts or Apache ECharts <!-- plan:68 -->
- [ ] Framer Motion <!-- plan:69 -->

**Additional infrastructure** <!-- plan:71 -->

- [ ] Redis for caching and background tasks. <!-- plan:72 -->
- [ ] Celery or Dramatiq for background jobs. <!-- plan:73 -->
- [ ] WebSockets or server-sent events for live task updates. <!-- plan:74 -->
- [x] Playwright for automated frontend tests. <!-- plan:75 -->
- [x] Pytest for backend testing. <!-- plan:76 -->
- [x] Use Docker Compose for deployment. <!-- plan:78 -->
- [ ] All services must run independently and be configurable through environment variables. <!-- plan:80 -->

<!-- plan:84 -->

## 3. Design and appearance

- [ ] Review the visual design across all screens for a consistent premium technology theme. <!-- plan:86 -->

**Design direction** <!-- plan:88 -->

- [x] Dark cyber/technology aesthetic. <!-- plan:89 -->
- [x] Teal and cyan accents. <!-- plan:90 -->
- [x] Subtle gradients. <!-- plan:91 -->
- [ ] Glass-like panels. <!-- plan:92 -->
- [ ] Modern typography. <!-- plan:93 -->
- [ ] Smooth animations. <!-- plan:94 -->
- [x] Adapt the current dashboard and sign-in layout to mobile widths. <!-- plan:95 -->
- [x] Professional data visualisations. <!-- plan:96 -->
- [ ] Excellent desktop experience, while remaining mobile-friendly. <!-- plan:97 -->

**Visual references** <!-- plan:99 -->

- [ ] A professional hardware monitoring platform. <!-- plan:100 -->
- [ ] A premium analytics dashboard. <!-- plan:101 -->
- [ ] A modern gaming statistics application. <!-- plan:102 -->
- [x] Avoid generic Bootstrap dashboards. <!-- plan:104 -->
- [ ] Unify spacing, icons, components, loading states, skeletons, notifications and empty states. <!-- plan:106 -->
- [ ] Complete navigation with a user avatar and profile menu, global PC selector and notification centre. Keep the sidebar and top navigation consistent. <!-- plan:108 -->

<!-- plan:112 -->

## 4. User accounts and permissions

Profile includes password changes, offline recovery codes and session management. Optional two-factor authentication is available. Sharing and full account preferences remain open.

- [ ] Implement a complete authentication system. <!-- plan:114 -->

**Features** <!-- plan:116 -->

- [x] Registration. <!-- plan:117 -->
- [x] Login/logout. <!-- plan:118 -->
- [x] Secure password hashing. <!-- plan:119 -->
- [x] Password reset with a previously saved single-use recovery code. <!-- plan:120 -->
- [x] Add an active session inventory and per-session revocation alongside current and all-device logout. <!-- plan:121 -->
- [ ] Complete user profiles beyond editable display names. <!-- plan:122 -->
- [ ] Avatar uploads. <!-- plan:123 -->
- [ ] Account settings. <!-- plan:124 -->
- [ ] Optional email verification. <!-- plan:125 -->
- [x] Admin role. <!-- plan:126 -->
- [x] Normal user role. <!-- plan:127 -->
- [x] Shared PC permissions. <!-- plan:128 -->
- [x] Users must only see their own private PCs and data unless a PC has explicitly been shared. <!-- plan:130 -->
- [x] Provide a separate admin dashboard for game publication and moderation. See §12 for remaining modules. <!-- plan:132 -->
- [ ] Exercise backend authorization checks across every protected endpoint as roles and sharing expand. <!-- plan:134 -->

<!-- plan:138 -->

## 5. Hardware and PC management

- [ ] Treat PC management as a core release requirement. <!-- plan:140 -->
- [x] Users must be able to create unlimited PC profiles. <!-- plan:142 -->

**PC specification fields** <!-- plan:144 -->

**CPU** <!-- plan:146 -->

- [ ] Manufacturer. <!-- plan:147 -->
- [x] Model. <!-- plan:148 -->
- [ ] Architecture. <!-- plan:149 -->
- [x] Cores. <!-- plan:150 -->
- [x] Threads. <!-- plan:151 -->
- [x] Base clock. <!-- plan:152 -->
- [ ] Boost clock. <!-- plan:153 -->
- [ ] Cache. <!-- plan:154 -->
- [ ] TDP. <!-- plan:155 -->

**GPU** <!-- plan:157 -->

- [ ] Manufacturer. <!-- plan:158 -->
- [x] Model. <!-- plan:159 -->
- [x] VRAM. <!-- plan:160 -->
- [ ] Memory type. <!-- plan:161 -->
- [ ] Architecture. <!-- plan:162 -->
- [ ] Core specifications. <!-- plan:163 -->
- [ ] Power limit. <!-- plan:164 -->

**Memory** <!-- plan:166 -->

- [x] Total RAM. <!-- plan:167 -->
- [x] DDR generation. <!-- plan:168 -->
- [x] Number of modules. <!-- plan:169 -->
- [x] Channel configuration. <!-- plan:170 -->
- [x] Frequency. <!-- plan:171 -->
- [x] Timings where known. <!-- plan:172 -->

**Storage** <!-- plan:174 -->

- [x] Drive type. <!-- plan:175 -->
- [x] SSD/HDD. <!-- plan:176 -->
- [x] Interface. <!-- plan:177 -->
- [x] Capacity. <!-- plan:178 -->

**Other** <!-- plan:180 -->

- [x] Motherboard name. <!-- plan:181 -->
- [x] Operating system. <!-- plan:182 -->
- [x] Resolution field. <!-- plan:183 -->
- [x] Monitor refresh rate. <!-- plan:184 -->
- [x] Cooling configuration. <!-- plan:185 -->
- [x] Power supply. <!-- plan:186 -->
- [x] Case. <!-- plan:187 -->
- [x] Notes. <!-- plan:188 -->
- [x] Extend the starter hardware suggestions into component search across the full database. <!-- plan:190 -->
- [x] Allow manual entries for unknown or custom hardware. <!-- plan:192 -->

**PC status** <!-- plan:194 -->

- [x] Current. <!-- plan:195 -->
- [x] Previous. <!-- plan:196 -->
- [x] Planned. <!-- plan:197 -->
- [x] Archived. <!-- plan:198 -->
- [x] Support upgrade history. <!-- plan:200 -->

**Upgrade history scenarios** <!-- plan:202 -->

- [ ] Original configuration. <!-- plan:203 -->
- [ ] GPU upgrade. <!-- plan:204 -->
- [ ] RAM upgrade. <!-- plan:205 -->
- [ ] CPU upgrade. <!-- plan:206 -->
- [ ] Future planned configuration. <!-- plan:207 -->
- [x] Never overwrite historical configurations. Preserve the ability to see how a PC performed before and after upgrades. <!-- plan:209 -->
- [ ] Each PC should have its own dashboard and performance history. <!-- plan:211 -->

<!-- plan:215 -->

## 6. Hardware database

The starter database has three models. Full manufacturer coverage and structured specifications remain open.

- [x] Build a reusable hardware database. <!-- plan:217 -->

**Support** <!-- plan:219 -->

- [x] Intel CPUs. <!-- plan:220 -->
- [x] AMD CPUs. <!-- plan:221 -->
- [x] NVIDIA GPUs. <!-- plan:222 -->
- [x] AMD GPUs. <!-- plan:223 -->
- [x] Intel GPUs. <!-- plan:224 -->
- [x] Desktop hardware. <!-- plan:225 -->
- [x] Laptop hardware. <!-- plan:226 -->
- [x] Store hardware specifications and aliases. <!-- plan:228 -->
- [ ] Prevent duplicate hardware entries through manufacturer/model normalization. <!-- plan:230 -->
- [ ] Allow administrators to add, edit, merge, and correct hardware records. <!-- plan:232 -->
- [x] Include a hardware comparison engine. <!-- plan:234 -->

**Allow users to compare two or more PC configurations and see** <!-- plan:236 -->

- [x] CPU performance differences. <!-- plan:237 -->
- [x] GPU performance differences. <!-- plan:238 -->
- [x] VRAM differences. <!-- plan:239 -->
- [ ] Memory differences. <!-- plan:240 -->
- [x] Estimated gaming performance differences. <!-- plan:241 -->
- [x] Bottleneck analysis. <!-- plan:242 -->
- [ ] Upgrade recommendations. <!-- plan:243 -->
- [x] Never treat synthetic benchmark scores as direct gaming FPS measurements. <!-- plan:245 -->

<!-- plan:249 -->

## 7. Game database and universal game URL importer

- [x] Let administrators import a game by pasting a URL from a supported platform. The current link field only stores the supplied URL. <!-- plan:251 -->

**Example platforms for import** <!-- plan:253 -->

- [x] Steam. <!-- plan:254 -->
- [ ] Epic Games Store. <!-- plan:255 -->
- [x] GOG. <!-- plan:256 -->
- [ ] Ubisoft Connect. <!-- plan:257 -->
- [ ] EA App. <!-- plan:258 -->
- [ ] Microsoft Store. <!-- plan:259 -->
- [ ] Xbox. <!-- plan:260 -->
- [ ] PlayStation. <!-- plan:261 -->
- [ ] Battle.net. <!-- plan:262 -->
- [ ] itch.io. <!-- plan:263 -->
- [x] Official game websites. <!-- plan:264 -->
- [ ] Other gaming storefronts. <!-- plan:265 -->

**The importer should attempt to identify** <!-- plan:267 -->

- [x] Game title. <!-- plan:268 -->
- [x] Developer. <!-- plan:269 -->
- [x] Publisher. <!-- plan:270 -->
- [x] Release date. <!-- plan:271 -->
- [x] Store/platform. <!-- plan:272 -->
- [x] Game description. <!-- plan:273 -->
- [x] Cover image. <!-- plan:274 -->
- [x] Genre. <!-- plan:275 -->
- [x] System requirements. <!-- plan:276 -->
- [x] Supported operating systems. <!-- plan:277 -->
- [x] Store identifiers. <!-- plan:278 -->
- [x] Create a flexible importer architecture using individual platform adapters. <!-- plan:280 -->
- [x] If a platform is not recognized, attempt generic page metadata extraction. <!-- plan:282 -->
- [x] Provide a manual correction interface when automatic extraction fails. <!-- plan:284 -->
- [x] Do not assume every URL can be accessed or scraped. Respect website terms, robots policies, authentication restrictions, and rate limits. <!-- plan:286 -->
- [x] Never silently invent game information. <!-- plan:288 -->

<!-- plan:292 -->

## 8. Automated benchmark research engine

Records can be entered manually. Automated source discovery and verification are outstanding.

- [ ] Treat automated research as a core release requirement. <!-- plan:294 -->
- [ ] For every game and saved PC configuration, research available real-world gaming benchmark information. <!-- plan:296 -->

**Research** <!-- plan:298 -->

- [ ] YouTube benchmark videos. <!-- plan:299 -->
- [x] Published benchmark articles. <!-- plan:300 -->
- [x] Hardware review websites. <!-- plan:301 -->
- [ ] Gaming performance databases. <!-- plan:302 -->
- [x] Public benchmark datasets. <!-- plan:303 -->
- [x] Community benchmark submissions. <!-- plan:304 -->
- [ ] Official system requirements. <!-- plan:305 -->
- [ ] Independent hardware testing. <!-- plan:306 -->
- [ ] Use multiple sources where possible. <!-- plan:308 -->

**Search criteria** <!-- plan:310 -->

- [ ] Game + CPU + GPU + RAM + resolution + graphics preset + FPS. <!-- plan:312 -->

**Example research query and required metrics** <!-- plan:314 -->

- [ ] Cyberpunk 2077 <!-- plan:316 -->
- [ ] Intel Core i7-6700 <!-- plan:317 -->
- [ ] RTX 2060 6GB <!-- plan:318 -->
- [ ] 16GB DDR4 dual-channel <!-- plan:319 -->
- [ ] 1080p High <!-- plan:320 -->
- [ ] Average FPS <!-- plan:321 -->
- [ ] 1% low <!-- plan:322 -->
- [ ] 0.1% low <!-- plan:323 -->

**Evidence classifications** <!-- plan:325 -->

- [ ] Direct benchmark — An actual benchmark using the same or sufficiently similar hardware. <!-- plan:327,328 -->
- [ ] Comparable benchmark — A benchmark using similar hardware, with documented differences. <!-- plan:330,331 -->
- [ ] Estimated benchmark — An estimate calculated from available comparable data. <!-- plan:333,334 -->
- [ ] Unknown — Insufficient evidence to provide a responsible estimate. <!-- plan:336,337 -->

**Every result must include** <!-- plan:339 -->

- [x] Game. <!-- plan:340 -->
- [x] PC configuration. <!-- plan:341 -->
- [x] Resolution. <!-- plan:342 -->
- [x] Graphics preset. <!-- plan:343 -->
- [x] Average FPS. <!-- plan:344 -->
- [x] 1% low FPS. <!-- plan:345 -->
- [x] 0.1% low FPS when available. <!-- plan:346 -->
- [x] Source URL. <!-- plan:347 -->
- [x] Source publication date. <!-- plan:348 -->
- [x] Research date. <!-- plan:349 -->
- [x] Benchmark methodology. <!-- plan:350 -->
- [x] Confidence rating. <!-- plan:351 -->
- [x] Whether the result is measured or estimated. <!-- plan:352 -->
- [x] Any important hardware differences. <!-- plan:353 -->
- [x] Never fabricate benchmark measurements. <!-- plan:355 -->
- [x] Never present an estimated FPS value as an actual measured result. <!-- plan:357 -->
- [x] If no reliable data exists, display "Insufficient benchmark data". <!-- plan:359 -->

<!-- plan:363 -->

## 9. FPS estimation engine

Matching admin-reviewed tests take precedence. The AI fallback estimates separate CPU and GPU ceilings for the selected game, memory, resolution and preset. Automated evidence retrieval, calibrated confidence, percentile lows and independent accuracy validation remain open.

- [x] Build a modular performance estimation engine. <!-- plan:365 -->

**Estimation inputs** <!-- plan:367 -->

- [x] CPU performance. <!-- plan:368 -->
- [x] GPU performance. <!-- plan:369 -->
- [x] VRAM capacity. <!-- plan:370 -->
- [x] System RAM. <!-- plan:371 -->
- [ ] RAM configuration. <!-- plan:372 -->
- [ ] Game engine. <!-- plan:373 -->
- [x] Graphics settings. <!-- plan:374 -->
- [x] Resolution. <!-- plan:375 -->
- [ ] Upscaling technologies. <!-- plan:376 -->
- [ ] Ray tracing. <!-- plan:377 -->
- [x] CPU bottlenecks. <!-- plan:378 -->
- [x] GPU bottlenecks. <!-- plan:379 -->
- [ ] Storage where relevant. <!-- plan:380 -->

**Supported display modes** <!-- plan:382 -->

- [x] 720p. <!-- plan:383 -->
- [x] 1080p. <!-- plan:384 -->
- [x] 1440p. <!-- plan:385 -->
- [x] 4K. <!-- plan:386 -->
- [x] Custom resolutions. <!-- plan:387 -->

**Graphics presets** <!-- plan:389 -->

- [ ] Lowest. <!-- plan:390 -->
- [x] Low. <!-- plan:391 -->
- [x] Medium. <!-- plan:392 -->
- [x] High. <!-- plan:393 -->
- [x] Ultra. <!-- plan:394 -->
- [ ] Custom. <!-- plan:395 -->

**Technologies** <!-- plan:397 -->

- [ ] DLSS. <!-- plan:398 -->
- [ ] FSR. <!-- plan:399 -->
- [ ] XeSS. <!-- plan:400 -->
- [ ] Frame generation. <!-- plan:401 -->
- [ ] Ray tracing. <!-- plan:402 -->
- [ ] Path tracing. <!-- plan:403 -->
- [x] The engine should use real benchmark data as its foundation. <!-- plan:405 -->
- [x] Where actual data is unavailable, estimates must be explicitly labelled and have a confidence score. <!-- plan:407 -->
- [x] Do not simply multiply GPU benchmark scores to calculate FPS. <!-- plan:409 -->
- [x] Do not claim that a CPU/GPU combination has been physically tested when it has not. <!-- plan:411 -->
- [x] Keep estimation methodology modular so better algorithms and datasets can be integrated later. <!-- plan:413 -->

<!-- plan:417 -->

## 10. Advanced dashboard

- [ ] Create a premium dashboard with interactive charts. <!-- plan:419 -->

**Main dashboard** <!-- plan:421 -->

- [x] Total registered PCs. <!-- plan:422 -->
- [x] Total tracked games. <!-- plan:423 -->
- [x] Available benchmark records. <!-- plan:424 -->
- [ ] Research jobs running. <!-- plan:425 -->
- [ ] Recent discoveries. <!-- plan:426 -->
- [ ] Recently updated benchmarks. <!-- plan:427 -->
- [ ] Hardware performance overview. <!-- plan:428 -->
- [ ] Best performing PC. <!-- plan:429 -->
- [ ] Upcoming hardware upgrades. <!-- plan:430 -->

**PC dashboard** <!-- plan:432 -->

- [ ] Expand the CPU and GPU model labels to detailed specifications. <!-- plan:433 -->
- [ ] Show structured RAM configuration beyond the saved memory text. <!-- plan:434 -->
- [x] Estimated performance summary. <!-- plan:435 -->
- [x] Gaming performance charts. <!-- plan:436 -->
- [ ] Performance distribution. <!-- plan:437 -->
- [x] Hardware bottleneck indicators. <!-- plan:438 -->
- [x] Upgrade comparison. <!-- plan:439 -->
- [x] Historical changes. <!-- plan:440 -->

**Game dashboard** <!-- plan:442 -->

- [ ] Game information. <!-- plan:443 -->
- [ ] Cover artwork. <!-- plan:444 -->
- [ ] System requirements. <!-- plan:445 -->
- [ ] Available benchmark sources. <!-- plan:446 -->
- [ ] Performance across all saved PCs. <!-- plan:447 -->
- [ ] Graphics preset comparisons. <!-- plan:448 -->
- [ ] Resolution comparisons. <!-- plan:449 -->
- [ ] Historical benchmark records. <!-- plan:450 -->

**Build comparison dashboard** <!-- plan:452 -->

- [x] Select multiple PCs. <!-- plan:453 -->
- [x] Compare hardware. <!-- plan:454 -->
- [x] Compare FPS. <!-- plan:455 -->
- [ ] Compare 1% lows. <!-- plan:456 -->
- [x] Compare performance per resolution. <!-- plan:457 -->
- [x] Highlight the strongest configuration. <!-- plan:458 -->

<!-- plan:462 -->

## 11. Advanced graphs and visualisations

- [x] Provide interactive data visualisations. <!-- plan:464 -->

**Implement** <!-- plan:466 -->

- [x] FPS comparison bar charts. <!-- plan:467 -->
- [x] Average FPS versus 1% low charts. <!-- plan:468 -->
- [x] Performance over time line charts. <!-- plan:469 -->
- [x] CPU/GPU comparison charts. <!-- plan:470 -->
- [x] Hardware upgrade impact charts. <!-- plan:471 -->
- [x] Resolution scaling charts. <!-- plan:472 -->
- [x] Graphics preset comparisons. <!-- plan:473 -->
- [ ] Performance distribution graphs. <!-- plan:474 -->
- [x] Radar charts for hardware comparisons. <!-- plan:475 -->
- [x] Historical benchmark timelines. <!-- plan:476 -->

**Charts should support** <!-- plan:478 -->

- [x] Tooltips. <!-- plan:479 -->
- [x] Legends. <!-- plan:480 -->
- [x] Filtering. <!-- plan:481 -->
- [ ] Zooming where useful. <!-- plan:482 -->
- [x] Multiple PC selections. <!-- plan:483 -->
- [x] Multiple games. <!-- plan:484 -->
- [x] Different resolutions. <!-- plan:485 -->
- [x] Different presets. <!-- plan:486 -->
- [x] Make all charts responsive and readable. <!-- plan:488 -->
- [x] Never use fake sample data in the production dashboard. <!-- plan:490 -->
- [ ] Use clearly labelled demo data only in development mode. <!-- plan:492 -->

<!-- plan:496 -->

## 12. Admin dashboard

Admin includes game approvals, account roles and suspension, recent actions, and reviewed benchmark sources. Research jobs, hardware and system settings remain open.

- [ ] Build a comprehensive administrator interface. <!-- plan:498 -->

**Administration modules** <!-- plan:500 -->

**Games** <!-- plan:502 -->

- [x] Publish games manually and moderate private submissions. <!-- plan:503 -->
- [x] Import games using URLs. <!-- plan:504 -->
- [x] Edit game information. <!-- plan:505 -->
- [x] Merge duplicates. <!-- plan:506 -->
- [ ] Manage artwork. <!-- plan:507 -->
- [x] Manage platform identifiers. <!-- plan:508 -->

**Hardware** <!-- plan:510 -->

- [ ] Add CPUs. <!-- plan:511 -->
- [ ] Add GPUs. <!-- plan:512 -->
- [ ] Edit hardware specifications. <!-- plan:513 -->
- [ ] Merge duplicates. <!-- plan:514 -->
- [ ] Manage aliases. <!-- plan:515 -->

**Benchmark sources** <!-- plan:517 -->

- [x] View sources. <!-- plan:518 -->
- [x] Verify sources. <!-- plan:519 -->
- [x] Flag unreliable sources. <!-- plan:520 -->
- [ ] Correct benchmark records. <!-- plan:521 -->
- [ ] Delete incorrect records. <!-- plan:522 -->
- [ ] Review confidence ratings. <!-- plan:523 -->

**Research jobs** <!-- plan:525 -->

- [x] View queued jobs. <!-- plan:526 -->
- [x] View running jobs. <!-- plan:527 -->
- [x] Retry failed jobs. <!-- plan:528 -->
- [x] Cancel jobs. <!-- plan:529 -->
- [x] Inspect errors. <!-- plan:530 -->
- [x] See source discovery progress. <!-- plan:531 -->

**Users** <!-- plan:533 -->

- [x] View users. <!-- plan:534 -->
- [x] Manage accounts. <!-- plan:535 -->
- [x] Suspend accounts. <!-- plan:536 -->
- [x] Manage administrator and member permissions. <!-- plan:537 -->
- [ ] View shared PC access. <!-- plan:538 -->

**System** <!-- plan:540 -->

- [x] Database status. <!-- plan:541 -->
- [ ] Redis status. <!-- plan:542 -->
- [x] Worker status. <!-- plan:543 -->
- [ ] API health. <!-- plan:544 -->
- [ ] Storage usage. <!-- plan:545 -->
- [ ] Scheduled tasks. <!-- plan:546 -->
- [ ] Application logs. <!-- plan:547 -->
- [x] Include audit logs for important administrator actions. <!-- plan:549 -->

<!-- plan:553 -->

## 13. Automated research and weekly updates

- [x] Build an automated scheduler. <!-- plan:555 -->

**Default** <!-- plan:557 -->

- [x] Weekly benchmark research. <!-- plan:558 -->
- [x] Weekly game database refresh. <!-- plan:559 -->
- [ ] Weekly hardware database refresh. <!-- plan:560 -->
- [ ] New game discovery. <!-- plan:561 -->
- [x] Recheck outdated benchmark sources. <!-- plan:562 -->

**Allow administrators to configure** <!-- plan:564 -->

- [x] Research frequency. <!-- plan:565 -->
- [x] Research limits. <!-- plan:566 -->
- [x] Maximum concurrent jobs. <!-- plan:567 -->
- [x] Websites and sources to prioritize. <!-- plan:568 -->
- [x] Websites and sources to exclude. <!-- plan:569 -->
- [x] Automatic approval versus manual approval. <!-- plan:570 -->
- [x] New information should not overwrite good existing benchmark records without preserving history. <!-- plan:572 -->

**Record** <!-- plan:574 -->

- [x] What changed. <!-- plan:575 -->
- [x] Previous value. <!-- plan:576 -->
- [x] New value. <!-- plan:577 -->
- [x] Source. <!-- plan:578 -->
- [x] Research date. <!-- plan:579 -->
- [ ] Confidence change. <!-- plan:580 -->
- [x] Allow users to manually trigger research for a particular game and PC. <!-- plan:582 -->
- [x] Use background workers so research never blocks the main web application. <!-- plan:584 -->
- [x] Include retry handling and rate limiting. <!-- plan:586 -->

<!-- plan:590 -->

## 14. AI-assisted research

The server operator can configure an HTTPS endpoint and model through the environment. In-app provider controls and automated source research remain open.

- [x] Implement an optional provider-based AI integration layer. <!-- plan:592 -->
- [x] Support configurable providers using API keys and compatible endpoints. <!-- plan:594 -->

**Candidate providers** <!-- plan:596 -->

- [x] OpenAI-compatible APIs. <!-- plan:597 -->
- [ ] Anthropic. <!-- plan:598 -->
- [ ] Local Ollama servers. <!-- plan:599 -->
- [ ] Other compatible providers. <!-- plan:600 -->

**AI may help** <!-- plan:602 -->

- [x] Extract information from sources. <!-- plan:603 -->
- [ ] Summarise benchmark findings. <!-- plan:604 -->
- [ ] Identify hardware differences. <!-- plan:605 -->
- [ ] Classify benchmark relevance. <!-- plan:606 -->
- [ ] Explain performance limitations. <!-- plan:607 -->
- [x] AI must never invent a source or turn an unsupported guess into a measured benchmark. <!-- plan:609 -->
- [x] Keep the application usable without an AI provider. <!-- plan:611 -->
- [ ] Allow administrators to choose the provider and model. <!-- plan:613 -->
- [x] Store API keys securely in environment variables or an appropriate secret store. <!-- plan:615 -->

<!-- plan:619 -->

## 15. Search and filtering

**Implement global search for** <!-- plan:621 -->

- [x] Extend game library search to global search. <!-- plan:622 -->
- [x] CPUs. <!-- plan:623 -->
- [x] GPUs. <!-- plan:624 -->
- [x] PCs. <!-- plan:625 -->
- [x] Benchmark records. <!-- plan:626 -->
- [x] Integrate the admin username search into global search. <!-- plan:627 -->

**Provide advanced filters** <!-- plan:629 -->

- [x] Platform. <!-- plan:630 -->
- [x] Manufacturer. <!-- plan:631 -->
- [x] CPU. <!-- plan:632 -->
- [x] GPU. <!-- plan:633 -->
- [x] RAM. <!-- plan:634 -->
- [x] Resolution. <!-- plan:635 -->
- [x] Graphics preset. <!-- plan:636 -->
- [x] FPS range. <!-- plan:637 -->
- [x] Benchmark confidence. <!-- plan:638 -->
- [x] Extend the existing estimate and measurement filter to global search. <!-- plan:639 -->
- [x] Release date. <!-- plan:640 -->
- [x] Allow sorting and pagination. <!-- plan:642 -->

<!-- plan:646 -->

## 16. Export and import

**Support** <!-- plan:648 -->

- [x] CSV export. <!-- plan:649 -->
- [x] JSON export. <!-- plan:650 -->
- [x] PC configuration export. <!-- plan:651 -->
- [ ] Benchmark report export. <!-- plan:652 -->
- [ ] PDF benchmark reports. <!-- plan:653 -->
- [x] Full user data export. <!-- plan:654 -->
- [x] Allow importing existing hardware configurations. <!-- plan:656 -->
- [x] Make backups straightforward. <!-- plan:658 -->

<!-- plan:662 -->

## 17. API

- [ ] Create a documented REST API. <!-- plan:664 -->

**Use** <!-- plan:666 -->

- [ ] OpenAPI. <!-- plan:667 -->
- [x] Authentication. <!-- plan:668 -->
- [x] Authorization. <!-- plan:669 -->
- [ ] Pagination. <!-- plan:670 -->
- [x] Validate current request bodies with Pydantic. <!-- plan:671 -->
- [ ] Rate limiting. <!-- plan:672 -->

**Provide endpoints for** <!-- plan:674 -->

- [x] Complete user management endpoints beyond login and profile editing. <!-- plan:675 -->
- [x] Create PCs and save new configuration versions. <!-- plan:676 -->
- [x] Hardware. <!-- plan:677 -->
- [x] Add games, import a JSON catalogue and moderate global publication. <!-- plan:678 -->
- [ ] Complete benchmark API coverage beyond manual result creation and dashboard reads. <!-- plan:679 -->
- [x] Research. <!-- plan:680 -->
- [x] Comparisons. <!-- plan:681 -->
- [ ] Provide dashboard statistics endpoints beyond the current client-side counts. <!-- plan:682 -->
- [ ] Include API documentation through FastAPI Swagger UI. <!-- plan:684 -->

<!-- plan:688 -->

## 18. Docker and Dockge deployment

The current stack has two services. Recheck persistence, startup and health policies as services are added.

- [x] Run the current web and PostgreSQL services on Debian or Ubuntu under Docker and Dockge. <!-- plan:690 -->
- [ ] Create a complete deployment package. <!-- plan:692 -->

**Required files** <!-- plan:694 -->

- [x] Dockerfile <!-- plan:696 -->
- [x] Supply the requested docker-compose.yml entry point or document the equivalent compose.yaml for all planned services. <!-- plan:697 -->
- [x] .env.example <!-- plan:698 -->
- [x] .dockerignore <!-- plan:699 -->
- [x] README.md <!-- plan:700 -->
- [x] Alembic configuration <!-- plan:701 -->
- [x] Database migrations <!-- plan:702 -->
- [x] Health checks <!-- plan:703 -->
- [ ] Startup scripts <!-- plan:704 -->
- [x] Backup scripts <!-- plan:705 -->
- [x] Restore scripts <!-- plan:706 -->

**Services** <!-- plan:708 -->

- [x] Map rigscope-web to the deployed app service. <!-- plan:709 -->
- [x] rigscope-worker <!-- plan:710 -->
- [ ] rigscope-scheduler <!-- plan:711 -->
- [x] Map rigscope-postgres to the deployed db service. <!-- plan:712 -->
- [ ] rigscope-redis <!-- plan:713 -->
- [x] Use persistent Docker volumes. <!-- plan:715 -->
- [x] All services must have restart policies. <!-- plan:717 -->
- [x] Use health checks and dependency conditions. <!-- plan:719 -->
- [x] Make the Docker Compose file suitable for importing into Dockge as a stack. <!-- plan:721 -->
- [x] Do not require Docker-in-Docker. <!-- plan:723 -->
- [ ] Verify Redis stays internal when introduced. PostgreSQL already has no published host port. <!-- plan:725 -->
- [ ] Make the internal listening port configurable while keeping the existing 8000 default. <!-- plan:727 -->
- [x] Support reverse proxy deployment through Nginx Proxy Manager. <!-- plan:729 -->
- [x] Support HTTPS termination at the reverse proxy. <!-- plan:731 -->
- [x] Document domain configuration using rigscope.example.com as an example. <!-- plan:733,735 -->

**Include instructions for** <!-- plan:737 -->

- [x] Uploading the project to the server. <!-- plan:738 -->
- [x] Creating the Dockge stack. <!-- plan:739 -->
- [x] Configuring environment variables. <!-- plan:740 -->
- [x] Starting the services. <!-- plan:741 -->
- [x] Document how to promote the first verified account to administrator. <!-- plan:742 -->
- [x] Configuring the reverse proxy. <!-- plan:743 -->
- [x] Backing up the database. <!-- plan:744 -->
- [x] Updating the application. <!-- plan:745 -->

<!-- plan:749 -->

## 19. Security and reliability

**Implement** <!-- plan:751 -->

- [x] Secure password hashing. <!-- plan:752 -->
- [ ] CSRF protection where applicable. <!-- plan:753 -->
- [ ] XSS protection. <!-- plan:754 -->
- [ ] SQL injection protection. <!-- plan:755 -->
- [x] SSRF protection for URL importers. <!-- plan:756 -->
- [ ] File upload validation. <!-- plan:757 -->
- [ ] Extend authentication throttling to other sensitive APIs and verify client attribution behind the proxy. <!-- plan:758 -->
- [x] Secure cookie settings. <!-- plan:759 -->
- [x] Check permissions for existing private data and moderation endpoints. <!-- plan:760 -->
- [x] Validate current API inputs. <!-- plan:761 -->
- [ ] Audit logging. <!-- plan:762 -->
- [ ] Secrets management. <!-- plan:763 -->
- [ ] Database backups. <!-- plan:764 -->
- [x] URL importing is particularly important. Block private IP ranges, localhost, internal network addresses, cloud metadata endpoints, unsafe redirects, and DNS rebinding attempts. <!-- plan:766 -->
- [x] Do not allow users to use the URL importer as an unrestricted proxy. <!-- plan:768 -->

<!-- plan:772 -->

## 20. Performance and scalability

- [ ] The application should be suitable for a small self-hosted server but architected to scale. <!-- plan:774 -->

**Requirements** <!-- plan:776 -->

- [ ] Efficient database queries. <!-- plan:777 -->
- [ ] Paginate library, history and result queries on the server. <!-- plan:778 -->
- [ ] Caching. <!-- plan:779 -->
- [x] Background jobs. <!-- plan:780 -->
- [ ] Review query plans and add indexes beyond current foreign keys and uniqueness constraints. <!-- plan:781 -->
- [ ] Avoid loading entire benchmark datasets into memory. <!-- plan:782 -->
- [x] Limit research concurrency. <!-- plan:783 -->
- [x] Configurable worker counts. <!-- plan:784 -->
- [ ] Graceful shutdown. <!-- plan:785 -->
- [ ] Structured logging. <!-- plan:786 -->
- [ ] Make CPU and memory usage configurable. <!-- plan:788 -->

<!-- plan:792 -->

## 21. Initial hardware and game data

Checked PC fields describe the available preset. No personal account data is required to ship it. Game entries cover manual addition and the starter catalogue, without importing performance figures.

- [ ] Create and verify initial saved records using the Main Gaming PC preset. The preset is available in the form. <!-- plan:794 -->
- [x] PC name — Main Gaming PC <!-- plan:796 -->
- [x] CPU — Intel Core i7-6700 <!-- plan:798 -->
- [x] GPU — NVIDIA GeForce RTX 2060 6GB <!-- plan:799 -->
- [x] RAM — 16GB DDR4 <!-- plan:800 -->
- [x] Memory configuration — 2×8GB dual-channel <!-- plan:801 -->
- [x] Storage — SSD <!-- plan:802 -->
- [x] Resolution — 1920×1080 <!-- plan:803 -->
- [x] Motherboard — MSI H110M PRO-VD PLUS <!-- plan:804 -->
- [ ] Verify the reference build persists across upgrades with its performance history. <!-- plan:806 -->
- [ ] Existing performance estimates may be imported as historical estimated records, but they must be labelled as estimates and must not be represented as verified physical benchmark results. <!-- plan:808 -->

**Manual game entry and starter catalogue examples** <!-- plan:810 -->

- [x] GTA V Legacy. <!-- plan:811 -->
- [x] GTA V Enhanced. <!-- plan:812 -->
- [x] FiveM. <!-- plan:813 -->
- [x] Rust. <!-- plan:814 -->
- [x] Minecraft. <!-- plan:815 -->
- [x] Cyberpunk 2077. <!-- plan:816 -->
- [x] Red Dead Redemption 2. <!-- plan:817 -->
- [x] Fortnite. <!-- plan:818 -->
- [x] Marvel Rivals. <!-- plan:819 -->
- [x] Spider-Man 2. <!-- plan:820 -->
- [x] Helldivers 2. <!-- plan:821 -->
- [x] Sons of the Forest. <!-- plan:822 -->
- [x] DayZ. <!-- plan:823 -->
- [x] Palworld. <!-- plan:824 -->
- [x] Watch Dogs 2. <!-- plan:825 -->
- [x] Battlefield 2042. <!-- plan:826 -->
- [x] Escape from Tarkov. <!-- plan:827 -->
- [x] BeamNG.drive. <!-- plan:828 -->
- [x] Resident Evil 4 Remake. <!-- plan:829 -->
- [x] The Forest. <!-- plan:830 -->
- [x] Project Zomboid. <!-- plan:831 -->
- [x] 7 Days to Die. <!-- plan:832 -->
- [x] Subnautica. <!-- plan:833 -->
- [x] Subnautica: Below Zero. <!-- plan:834 -->
- [x] Support Far Cry series entries through manual addition, including the supplied Far Cry 5 and 6 entries. <!-- plan:835 -->
- [x] Additional games can be added at any time. <!-- plan:836 -->
- [x] Do not fabricate benchmark records for these games. <!-- plan:838 -->

<!-- plan:842 -->

## 22. Testing and quality assurance

**Write automated tests for** <!-- plan:844 -->

- [x] Test registration, authentication, logout and rate limits. <!-- plan:845 -->
- [x] User isolation. <!-- plan:846 -->
- [x] Shared PC permissions. <!-- plan:847 -->
- [ ] Hardware management. <!-- plan:848 -->
- [x] Exercise platform URL import and metadata extraction beyond the tested JSON batch path. <!-- plan:849 -->
- [x] Benchmark creation. <!-- plan:850 -->
- [x] Benchmark confidence. <!-- plan:851 -->
- [x] Research job scheduling. <!-- plan:852 -->
- [x] SSRF protection. <!-- plan:853 -->
- [ ] Cover API routes and validation failures beyond the existing smoke and isolation tests. <!-- plan:854 -->
- [x] Run migrations on an empty SQLite database in the automated suite. <!-- plan:855 -->
- [x] Exercise Compose startup on the existing deployment. <!-- plan:857 -->
- [x] Ensure the frontend builds successfully. <!-- plan:859 -->
- [x] Verify clean migrations against PostgreSQL as well as the tested SQLite path. <!-- plan:861 -->
- [ ] Fix errors rather than documenting them as known issues. <!-- plan:863 -->

<!-- plan:867 -->

## 23. Development workflow and deliverables

**Delivery stages** <!-- plan:869 -->

- [ ] Stage 1 — Architecture, database, authentication, Docker infrastructure. <!-- plan:871,872 -->
- [ ] Stage 2 — Hardware database and PC profile management. <!-- plan:874,875 -->
- [ ] Stage 3 — Game database and URL importer. <!-- plan:877,878 -->
- [ ] Stage 4 — Benchmark database and performance estimation engine. <!-- plan:880,881 -->
- [ ] Stage 5 — Research engine and background jobs. <!-- plan:883,884 -->
- [ ] Stage 6 — Dashboard, charts, comparisons, and analytics. <!-- plan:886,887 -->
- [ ] Stage 7 — Admin interface and user sharing. <!-- plan:889,890 -->
- [ ] Stage 8 — Testing, security, documentation, deployment. <!-- plan:892,893 -->
- [ ] Do not leave important features as empty placeholder pages. <!-- plan:895 -->
- [x] Do not use hardcoded frontend statistics to make the dashboard appear functional. <!-- plan:897 -->
- [ ] If an external API requires credentials, build the integration and document the required configuration. The rest of the application must continue working without those credentials. <!-- plan:899 -->
- [ ] Create a clean and understandable project structure. <!-- plan:901 -->
- [ ] Maintain a TODO file for genuinely incomplete integrations, but complete all core functionality. <!-- plan:903 -->

**Release deliverables** <!-- plan:905 -->

- [ ] Full source code. <!-- plan:907 -->
- [ ] Docker Compose deployment. <!-- plan:908 -->
- [ ] Dockge installation instructions. <!-- plan:909 -->
- [ ] Environment variable documentation. <!-- plan:910 -->
- [x] Supply administrator setup instructions for the current role. <!-- plan:911 -->
- [ ] Database backup and restore instructions. <!-- plan:912 -->
- [ ] Testing results. <!-- plan:913 -->
- [ ] Security notes. <!-- plan:914 -->
- [ ] Known external API limitations. <!-- plan:915 -->
- [ ] A list of features that are genuinely implemented versus still pending. <!-- plan:916 -->
- [ ] Verify remote access through a custom domain, separate household accounts, shared PC tracking and cross-platform game benchmarking on a self-hosted Dockge installation. <!-- plan:918 -->

<!-- plan:923 -->

## 24. Advanced security, privacy and protection requirements

These checks apply to current features and must be repeated for new endpoints. Conditional items only apply when the corresponding technology is used.

- [ ] Include malicious clients and automated abuse in the threat model for an internet-facing deployment. <!-- plan:925 -->
- [ ] Build with a security-first approach. <!-- plan:927 -->

<!-- plan:929 -->

### Authentication security

**Implement** <!-- plan:931 -->

- [x] Argon2id password hashing. <!-- plan:932 -->
- [ ] Secure session management. <!-- plan:933 -->
- [ ] Short-lived access tokens where appropriate. <!-- plan:934 -->
- [ ] Refresh token rotation if using JWT authentication. <!-- plan:935 -->
- [x] Throttle login attempts per observed client address. <!-- plan:936 -->
- [ ] Account lockout or progressive delays after repeated failed attempts. <!-- plan:937 -->
- [ ] Password strength checks. <!-- plan:938 -->
- [x] Store only digests of 90-day single-use password recovery tokens. <!-- plan:939 -->
- [x] Revoke current or all sessions. <!-- plan:940 -->
- [x] Logout from all devices. <!-- plan:941 -->
- [x] Optional two-factor authentication using TOTP. <!-- plan:942 -->
- [x] Recovery codes for two-factor authentication. <!-- plan:943 -->
- [x] Secure cookie configuration. <!-- plan:944 -->
- [x] Protection against session fixation. <!-- plan:945 -->
- [ ] Protection against brute-force attacks. <!-- plan:946 -->
- [ ] Never store plaintext passwords, authentication tokens, or recovery codes. <!-- plan:948 -->
- [ ] Never expose secrets in API responses, application logs, frontend code, or error messages. <!-- plan:950 -->

<!-- plan:952 -->

### Authorization and account isolation

- [ ] Implement strict multi-user data isolation. <!-- plan:954 -->

**Prevent access to another account’s private data** <!-- plan:956 -->

- [x] Private PCs. <!-- plan:957 -->
- [x] Private hardware configurations. <!-- plan:958 -->
- [x] Private benchmark collections. <!-- plan:959 -->
- [x] Personal PC notes. <!-- plan:960 -->
- [x] Account display settings. <!-- plan:961 -->
- [ ] Private research history. <!-- plan:962 -->
- [ ] API keys. <!-- plan:963 -->
- [ ] Use backend authorization checks for every protected resource. <!-- plan:965 -->
- [x] Never trust user IDs supplied by the frontend. <!-- plan:967 -->
- [x] Implement explicit ownership checks and shared-resource permissions. <!-- plan:969 -->

**Support** <!-- plan:971 -->

- [x] Private. <!-- plan:972 -->
- [x] Shared with selected users. <!-- plan:973 -->
- [ ] Administrator-managed. <!-- plan:974 -->
- [ ] Administrators should not automatically have unrestricted access to private user content unless explicitly required for an administrative operation and appropriately audited. <!-- plan:976 -->

<!-- plan:978 -->

### Network and API security

**Implement** <!-- plan:980 -->

- [x] HTTPS deployment documentation. <!-- plan:981 -->
- [ ] Strict CORS allowlists. <!-- plan:982 -->
- [x] Security headers. <!-- plan:983 -->
- [x] Send a restrictive Content Security Policy. <!-- plan:984 -->
- [x] HSTS when HTTPS is correctly configured. <!-- plan:985 -->
- [ ] Request size limits. <!-- plan:986 -->
- [ ] API rate limiting. <!-- plan:987 -->
- [ ] Input validation. <!-- plan:988 -->
- [ ] Output encoding. <!-- plan:989 -->
- [ ] SQL injection protection. <!-- plan:990 -->
- [ ] XSS protection. <!-- plan:991 -->
- [ ] CSRF protection where applicable. <!-- plan:992 -->
- [ ] Secure error handling. <!-- plan:993 -->
- [ ] API authentication and authorization. <!-- plan:994 -->
- [ ] Protection against mass assignment. <!-- plan:995 -->
- [ ] Protection against insecure direct object references. <!-- plan:996 -->
- [ ] Never expose internal stack traces to normal users. <!-- plan:998 -->
- [ ] Provide useful errors without disclosing internal infrastructure details. <!-- plan:1000 -->

<!-- plan:1002 -->

### SSRF protection and URL importer security

- [ ] The game URL importer and benchmark source fetcher are potential attack surfaces. <!-- plan:1004 -->
- [ ] Implement strict SSRF protection. <!-- plan:1006 -->

**Block these destinations** <!-- plan:1008 -->

- [ ] localhost. <!-- plan:1009 -->
- [ ] 127.0.0.0/8. <!-- plan:1010 -->
- [ ] Private IPv4 ranges. <!-- plan:1011 -->
- [ ] Private IPv6 ranges. <!-- plan:1012 -->
- [ ] Link-local addresses. <!-- plan:1013 -->
- [ ] Cloud metadata endpoints. <!-- plan:1014 -->
- [ ] Internal Docker network addresses. <!-- plan:1015 -->
- [ ] Internal DNS names. <!-- plan:1016 -->
- [ ] Localhost aliases. <!-- plan:1017 -->
- [ ] Non-public IP destinations. <!-- plan:1018 -->
- [ ] Resolve DNS before making requests and validate the actual resolved destination. <!-- plan:1020 -->
- [ ] Revalidate destinations after redirects. <!-- plan:1022 -->
- [ ] Protect against DNS rebinding. <!-- plan:1024 -->
- [ ] Only allow HTTP and HTTPS. <!-- plan:1026 -->
- [ ] Restrict redirects, response sizes, connection times, download sizes and content types. <!-- plan:1028 -->
- [ ] Never allow URL import functionality to become an unrestricted proxy. <!-- plan:1030 -->
- [ ] Do not execute downloaded files or scripts. <!-- plan:1032 -->
- [ ] Do not automatically open arbitrary user-supplied URLs inside an administrator's browser. <!-- plan:1034 -->
- [ ] Use safe parsing and sanitization for extracted metadata. <!-- plan:1036 -->

<!-- plan:1040 -->

## 25. Data integrity, provenance and benchmark trust

- [ ] Make benchmark accuracy a release criterion. <!-- plan:1042 -->
- [ ] Implement a complete provenance system. <!-- plan:1044 -->

**Every benchmark record must retain** <!-- plan:1046 -->

- [x] Original source URL. <!-- plan:1047 -->
- [ ] Source name. <!-- plan:1048 -->
- [ ] Source type. <!-- plan:1049 -->
- [x] Original publication date where known. <!-- plan:1050 -->
- [x] Date collected. <!-- plan:1051 -->
- [x] Collection method. <!-- plan:1052 -->
- [x] Hardware tested. <!-- plan:1053 -->
- [x] CPU. <!-- plan:1054 -->
- [x] GPU. <!-- plan:1055 -->
- [x] RAM. <!-- plan:1056 -->
- [x] Resolution. <!-- plan:1057 -->
- [x] Graphics settings. <!-- plan:1058 -->
- [x] Average FPS. <!-- plan:1059 -->
- [x] 1% lows. <!-- plan:1060 -->
- [x] 0.1% lows when available. <!-- plan:1061 -->
- [ ] Upscaling configuration. <!-- plan:1062 -->
- [ ] Ray tracing configuration. <!-- plan:1063 -->
- [x] Game version where available. <!-- plan:1064 -->
- [x] Driver version where available. <!-- plan:1065 -->
- [ ] Measurement or estimation classification. <!-- plan:1066 -->
- [ ] Confidence level. <!-- plan:1067 -->
- [x] Never silently replace benchmark information. <!-- plan:1069 -->
- [ ] Store revisions so that previous results can be inspected. <!-- plan:1071 -->

**Allow sources to be** <!-- plan:1073 -->

- [ ] Unverified. <!-- plan:1074 -->
- [x] Pending review. <!-- plan:1075 -->
- [x] Verified. <!-- plan:1076 -->
- [x] Questionable. <!-- plan:1077 -->
- [x] Rejected. <!-- plan:1078 -->
- [x] Create duplicate detection for benchmark records. <!-- plan:1080 -->
- [x] Do not treat repeated copies of the same original benchmark as independent sources. <!-- plan:1082 -->

**Build a source reliability scoring system that considers** <!-- plan:1084 -->

- [x] Source reputation. <!-- plan:1085 -->
- [x] Methodology transparency. <!-- plan:1086 -->
- [ ] Hardware matching. <!-- plan:1087 -->
- [ ] Game version matching. <!-- plan:1088 -->
- [x] Recency. <!-- plan:1089 -->
- [ ] Availability of actual measured results. <!-- plan:1090 -->
- [ ] Reproducibility. <!-- plan:1091 -->
- [x] Display a clear explanation of why a result received its confidence rating. <!-- plan:1093 -->
- [x] Do not create false precision. A benchmark estimate of 73.42 FPS is not justified if the evidence only supports an approximate range. <!-- plan:1095 -->
- [x] Allow estimates to be displayed as ranges such as 60–75 FPS. <!-- plan:1097,1099 -->

<!-- plan:1103 -->

## 26. Windows RigScope Agent

- [x] Plan and implement an optional lightweight Windows companion application. <!-- plan:1105 -->
- [x] Its purpose is to detect real PC hardware automatically and register that hardware with the RigScope server. <!-- plan:1107 -->

**Technology preference** <!-- plan:1109 -->

- [x] Python initially, with the option to package into a standalone Windows executable. <!-- plan:1110 -->
- [ ] PySide6 for a lightweight desktop interface if needed. <!-- plan:1111 -->
- [x] Hardware detection through reliable Windows APIs and established libraries. <!-- plan:1112 -->

**Detect** <!-- plan:1114 -->

- [x] CPU model. <!-- plan:1115 -->
- [x] CPU cores and threads. <!-- plan:1116 -->
- [x] CPU frequency where available. <!-- plan:1117 -->
- [x] GPU model. <!-- plan:1118 -->
- [x] GPU VRAM. <!-- plan:1119 -->
- [x] Multiple GPUs. <!-- plan:1120 -->
- [x] Installed RAM. <!-- plan:1121 -->
- [x] RAM modules where accessible. <!-- plan:1122 -->
- [x] Motherboard. <!-- plan:1123 -->
- [x] BIOS information. <!-- plan:1124 -->
- [x] Storage devices. <!-- plan:1125 -->
- [x] Windows version. <!-- plan:1126 -->
- [x] Display resolution. <!-- plan:1127 -->
- [x] Monitor refresh rate where accessible. <!-- plan:1128 -->

**Optional** <!-- plan:1130 -->

- [x] GPU driver version. <!-- plan:1131 -->
- [ ] CPU and GPU temperature where available. <!-- plan:1132 -->
- [ ] Current CPU/GPU utilisation. <!-- plan:1133 -->
- [ ] RAM utilisation. <!-- plan:1134 -->
- [ ] Storage utilisation. <!-- plan:1135 -->
- [x] Do not require administrator permissions for basic hardware detection unless absolutely necessary. <!-- plan:1137 -->

<!-- plan:1139 -->

### Agent security

- [x] Each registered PC must have its own unique enrollment credential. <!-- plan:1141 -->

**Use** <!-- plan:1143 -->

- [x] One-time enrollment tokens. <!-- plan:1144 -->
- [x] Revocable device credentials. <!-- plan:1145 -->
- [x] HTTPS-only communication. <!-- plan:1146 -->
- [x] Signed or authenticated requests. <!-- plan:1147 -->
- [x] Device identity. <!-- plan:1148 -->
- [x] Rate limiting. <!-- plan:1149 -->
- [x] User ownership verification. <!-- plan:1150 -->
- [x] Never embed a shared server-wide API key in the executable. <!-- plan:1152 -->
- [x] Do not transmit files, browsing history, personal documents, passwords, or unrelated system information. <!-- plan:1154 -->
- [ ] The user must explicitly enable optional telemetry. <!-- plan:1156 -->
- [ ] Provide a visible pause/disable control. <!-- plan:1158 -->

**Prohibited agent behaviours · verify each remains impossible** <!-- plan:1160 -->

- [x] Overclock hardware. <!-- plan:1161 -->
- [x] Change BIOS settings. <!-- plan:1162 -->
- [x] Install drivers. <!-- plan:1163 -->
- [x] Modify Windows configuration. <!-- plan:1164 -->
- [x] Run benchmarks without permission. <!-- plan:1165 -->
- [x] Execute remote commands. <!-- plan:1166 -->
- [x] Act as a remote administration tool. <!-- plan:1167 -->

<!-- plan:1169 -->

### Agent dashboard

**The web interface should show** <!-- plan:1171 -->

- [x] Registered devices. <!-- plan:1172 -->
- [x] Last seen. <!-- plan:1173 -->
- [x] Hardware changes. <!-- plan:1174 -->
- [x] Agent version. <!-- plan:1175 -->
- [ ] Connection status. <!-- plan:1176 -->
- [ ] Telemetry settings. <!-- plan:1177 -->
- [x] Device revocation controls. <!-- plan:1178 -->
- [x] If hardware changes, ask the user to confirm whether this is an upgrade or a replacement configuration. <!-- plan:1180 -->
- [x] Keep historical hardware snapshots. <!-- plan:1182 -->

<!-- plan:1186 -->

## 27. Optional real benchmark collection

- [x] Eventually support real benchmark submissions from users. <!-- plan:1188 -->

**Users should be able to submit** <!-- plan:1190 -->

- [x] Game. <!-- plan:1191 -->
- [x] PC configuration. <!-- plan:1192 -->
- [x] Game version. <!-- plan:1193 -->
- [x] Resolution. <!-- plan:1194 -->
- [x] Graphics preset. <!-- plan:1195 -->
- [x] Average FPS. <!-- plan:1196 -->
- [x] 1% low. <!-- plan:1197 -->
- [x] 0.1% low. <!-- plan:1198 -->
- [x] Benchmark duration. <!-- plan:1199 -->
- [x] Benchmark methodology. <!-- plan:1200 -->
- [ ] Optional screenshots or logs. <!-- plan:1201 -->
- [x] Require confirmation that the submitted result is genuine. <!-- plan:1203 -->
- [x] Submissions should initially enter a moderation queue. <!-- plan:1205 -->

**Implement** <!-- plan:1207 -->

- [x] Duplicate detection. <!-- plan:1208 -->
- [ ] Suspicious result detection. <!-- plan:1209 -->
- [ ] Hardware mismatch detection. <!-- plan:1210 -->
- [x] Implausible FPS detection. <!-- plan:1211 -->
- [x] Submission rate limiting. <!-- plan:1212 -->
- [ ] User reputation. <!-- plan:1213 -->
- [x] Moderator approval. <!-- plan:1214 -->
- [ ] Source evidence. <!-- plan:1215 -->
- [x] Do not let unverified submissions automatically become trusted benchmark records. <!-- plan:1217 -->
- [ ] Allow users to report inaccurate results. <!-- plan:1219 -->

<!-- plan:1223 -->

## 28. Smart hardware upgrade recommendations

- [ ] Create an optional upgrade analysis system. <!-- plan:1225 -->
- [ ] Given a selected PC, identify potential improvements. <!-- plan:1227 -->

**Examples** <!-- plan:1229 -->

- [ ] GPU upgrades. <!-- plan:1230 -->
- [ ] CPU upgrades. <!-- plan:1231 -->
- [ ] RAM capacity upgrades. <!-- plan:1232 -->
- [ ] RAM configuration improvements. <!-- plan:1233 -->
- [ ] Storage upgrades. <!-- plan:1234 -->
- [ ] Compare the current configuration against hypothetical upgrade configurations. <!-- plan:1236 -->

**Display** <!-- plan:1238 -->

- [ ] Estimated FPS improvement. <!-- plan:1239 -->
- [ ] Estimated 1% low improvement. <!-- plan:1240 -->
- [ ] VRAM differences. <!-- plan:1241 -->
- [ ] CPU limitations. <!-- plan:1242 -->
- [ ] GPU limitations. <!-- plan:1243 -->
- [ ] Compatibility considerations. <!-- plan:1244 -->
- [ ] Evidence confidence. <!-- plan:1245 -->
- [ ] Support hypothetical configurations without overwriting the original PC. <!-- plan:1247 -->
- [x] Allow users to save planned builds. <!-- plan:1249 -->
- [ ] Do not automatically recommend expensive components without explaining the expected benefit. <!-- plan:1251 -->
- [ ] Do not claim compatibility unless the relevant motherboard, socket, memory and power requirements have been checked. <!-- plan:1253 -->
- [ ] If prices are introduced later, clearly identify their country, currency, merchant and collection date. <!-- plan:1255 -->

<!-- plan:1259 -->

## 29. Smart notifications and alerts

- [ ] Create a notification system. <!-- plan:1261 -->

**Notify users about** <!-- plan:1263 -->

- [ ] New benchmark discoveries. <!-- plan:1264 -->
- [ ] Updated FPS estimates. <!-- plan:1265 -->
- [ ] New game releases. <!-- plan:1266 -->
- [ ] Failed research jobs. <!-- plan:1267 -->
- [ ] Hardware changes detected by RigScope Agent. <!-- plan:1268 -->
- [ ] Shared PC access changes. <!-- plan:1269 -->
- [ ] New application versions. <!-- plan:1270 -->
- [ ] Scheduled maintenance. <!-- plan:1271 -->
- [ ] Allow users to configure notification preferences. <!-- plan:1273 -->
- [ ] Support in-app notifications first. <!-- plan:1275 -->

**Optional future integrations** <!-- plan:1277 -->

- [ ] Discord webhooks. <!-- plan:1278 -->
- [ ] Email. <!-- plan:1279 -->
- [ ] Other notification providers. <!-- plan:1280 -->
- [ ] Allow users to disable individual notification categories. <!-- plan:1282 -->
- [ ] Do not send repeated notifications for unchanged information. <!-- plan:1284 -->

<!-- plan:1288 -->

## 30. Backup, recovery and disaster protection

- [ ] The application must be recoverable after server failure. <!-- plan:1290 -->

**Implement** <!-- plan:1292 -->

- [ ] Automated PostgreSQL backups. <!-- plan:1293 -->
- [ ] Configurable backup schedule. <!-- plan:1294 -->
- [ ] Backup retention. <!-- plan:1295 -->
- [ ] Backup integrity checks. <!-- plan:1296 -->
- [ ] Restore documentation. <!-- plan:1297 -->
- [ ] Database migration backups. <!-- plan:1298 -->
- [ ] User-upload backup procedures. <!-- plan:1299 -->
- [ ] Exportable configuration. <!-- plan:1300 -->
- [ ] Recovery instructions. <!-- plan:1301 -->
- [ ] Do not store database backups inside ephemeral containers. <!-- plan:1303 -->
- [ ] Make it possible to move the entire RigScope installation to another server. <!-- plan:1305 -->
- [ ] Document which environment variables and secrets must be preserved. <!-- plan:1307 -->
- [ ] Never include passwords, private keys, or live API credentials in exported backups unless explicitly encrypted. <!-- plan:1309 -->

<!-- plan:1313 -->

## 31. Monitoring and operational health

- [ ] Create an internal operational status page for administrators. <!-- plan:1315 -->

**Monitor** <!-- plan:1317 -->

- [ ] Web application health. <!-- plan:1318 -->
- [ ] PostgreSQL health. <!-- plan:1319 -->
- [ ] Redis health. <!-- plan:1320 -->
- [ ] Worker status. <!-- plan:1321 -->
- [ ] Scheduler status. <!-- plan:1322 -->
- [ ] Background queue size. <!-- plan:1323 -->
- [ ] Failed jobs. <!-- plan:1324 -->
- [ ] API response times. <!-- plan:1325 -->
- [ ] Storage consumption. <!-- plan:1326 -->
- [ ] Database size. <!-- plan:1327 -->
- [ ] Last successful backup. <!-- plan:1328 -->
- [ ] Last successful scheduled research. <!-- plan:1329 -->
- [ ] Add structured logs with timestamps and severity levels. <!-- plan:1331 -->
- [ ] Implement log rotation. <!-- plan:1333 -->
- [ ] Avoid logging sensitive personal information. <!-- plan:1335 -->
- [ ] Provide a way to download diagnostic reports with secrets and personal data redacted. <!-- plan:1337 -->
- [ ] Add resource limits to Docker services where appropriate. <!-- plan:1339 -->
- [ ] The application must degrade gracefully if Redis, an AI provider or an external research source becomes unavailable. <!-- plan:1341 -->

<!-- plan:1345 -->

## 32. External integration and plugin architecture

- [ ] Design RigScope so additional integrations can be added without rewriting the application. <!-- plan:1347 -->

**Use modular adapters for** <!-- plan:1349 -->

- [ ] Game storefronts. <!-- plan:1350 -->
- [ ] Hardware databases. <!-- plan:1351 -->
- [ ] Benchmark sources. <!-- plan:1352 -->
- [ ] AI providers. <!-- plan:1353 -->
- [ ] Notification services. <!-- plan:1354 -->
- [ ] Data export providers. <!-- plan:1355 -->

**Each integration should have** <!-- plan:1357 -->

- [ ] A clearly defined interface. <!-- plan:1358 -->
- [ ] Configuration. <!-- plan:1359 -->
- [ ] Error handling. <!-- plan:1360 -->
- [ ] Rate limits. <!-- plan:1361 -->
- [ ] Logging. <!-- plan:1362 -->
- [ ] Health status. <!-- plan:1363 -->
- [ ] Allow administrators to enable or disable integrations. <!-- plan:1365 -->
- [x] Keep external API credentials server-side. <!-- plan:1367 -->
- [ ] Use official APIs when available. <!-- plan:1369 -->
- [ ] Respect API terms, rate limits, website terms and copyright. <!-- plan:1371 -->
- [ ] Do not bypass authentication, access restrictions or anti-bot protections. <!-- plan:1373 -->

<!-- plan:1377 -->

## 33. Advanced search, saved views and personalisation

- [ ] Allow users to create saved dashboard views. <!-- plan:1379 -->

**Examples** <!-- plan:1381 -->

- [ ] Current gaming PCs. <!-- plan:1382 -->
- [ ] Planned upgrades. <!-- plan:1383 -->
- [ ] Games running below 60 FPS. <!-- plan:1384 -->
- [ ] Games running above 120 FPS. <!-- plan:1385 -->
- [ ] All games at 1080p Ultra. <!-- plan:1386 -->
- [ ] Every game on a shared family member’s PC, subject to granted access. <!-- plan:1387 -->
- [ ] Latest benchmark discoveries. <!-- plan:1388 -->

**Support** <!-- plan:1390 -->

- [ ] Saved filters. <!-- plan:1391 -->
- [ ] Favourite games. <!-- plan:1392 -->
- [ ] Favourite PCs. <!-- plan:1393 -->
- [ ] Custom dashboard layouts. <!-- plan:1394 -->
- [ ] Configurable chart preferences. <!-- plan:1395 -->
- [ ] Light and dark themes. <!-- plan:1396 -->
- [ ] Accent colour selection. <!-- plan:1397 -->
- [ ] Remember personal dashboard preferences across sessions. <!-- plan:1399 -->

<!-- plan:1403 -->

## 34. Future feature architecture

This section tracks compatibility decisions. It does not commit the current release to implementing every future feature.

- [ ] Do not implement unnecessary complexity immediately, but structure the application so these features can be added later. <!-- plan:1405 -->

**Future options · preserve architectural flexibility for each item** <!-- plan:1407 -->

- [ ] Linux hardware detection agent. <!-- plan:1408 -->
- [ ] macOS hardware detection agent. <!-- plan:1409 -->
- [ ] Automatic benchmark execution. <!-- plan:1410 -->
- [ ] Integration with Steam libraries. <!-- plan:1411 -->
- [ ] Integration with game launchers. <!-- plan:1412 -->
- [ ] Public PC profile pages. <!-- plan:1413 -->
- [ ] Public benchmark sharing. <!-- plan:1414 -->
- [ ] Community hardware database. <!-- plan:1415 -->
- [ ] Community benchmark leaderboard. <!-- plan:1416 -->
- [ ] Hardware price tracking. <!-- plan:1417 -->
- [ ] Australian hardware pricing in AUD. <!-- plan:1418 -->
- [ ] Upgrade cost versus FPS improvement. <!-- plan:1419 -->
- [ ] Game compatibility ratings. <!-- plan:1420 -->
- [ ] Game settings recommendations. <!-- plan:1421 -->
- [ ] Automatic detection of new PC games. <!-- plan:1422 -->
- [ ] Game patch performance tracking. <!-- plan:1423 -->
- [ ] GPU driver performance tracking. <!-- plan:1424 -->
- [ ] Machine-learning-assisted performance estimation. <!-- plan:1425 -->
- [ ] Multiple server installations synchronised together. <!-- plan:1426 -->
- [ ] The architecture must not prevent these additions. <!-- plan:1428 -->

<!-- plan:1432 -->

## 35. UI/UX finishing requirements

- [ ] Make the application feel like a complete premium software product. <!-- plan:1434 -->

**Include** <!-- plan:1436 -->

- [ ] Animated dashboard transitions. <!-- plan:1437 -->
- [ ] Loading skeletons. <!-- plan:1438 -->
- [ ] Toast notifications. <!-- plan:1439 -->
- [ ] Confirmation dialogs. <!-- plan:1440 -->
- [ ] Context menus. <!-- plan:1441 -->
- [ ] Search overlays. <!-- plan:1442 -->
- [ ] Keyboard shortcuts. <!-- plan:1443 -->
- [ ] Empty-state illustrations. <!-- plan:1444 -->
- [ ] Useful onboarding. <!-- plan:1445 -->
- [ ] Tooltips for technical metrics. <!-- plan:1446 -->
- [ ] Responsive charts. <!-- plan:1447 -->
- [ ] Clear data labels. <!-- plan:1448 -->
- [ ] Consistent iconography. <!-- plan:1449 -->
- [ ] Accessible colour contrast. <!-- plan:1450 -->
- [ ] Keyboard navigation. <!-- plan:1451 -->
- [ ] Screen-reader-friendly controls. <!-- plan:1452 -->
- [ ] Provide a guided first-time setup wizard. <!-- plan:1454 -->

**The first administrator should be able to** <!-- plan:1456 -->

- [ ] Create the first account. <!-- plan:1457 -->
- [ ] Register their first PC. <!-- plan:1458 -->
- [ ] Import their first game. <!-- plan:1459 -->
- [ ] Start the first benchmark research job. <!-- plan:1460 -->
- [ ] View their first performance dashboard. <!-- plan:1461 -->
- [ ] Make the entire process straightforward. <!-- plan:1463 -->
- [ ] Do not overwhelm new users with every advanced setting immediately. <!-- plan:1465 -->
- [ ] Provide beginner-friendly explanations for technical metrics while retaining detailed information for advanced users. <!-- plan:1467 -->

<!-- plan:1471 -->

## 36. Final security and delivery requirements

These are release checks. Earlier development tests do not sign off the final release.

**Run these checks again against the complete release candidate** <!-- plan:1473 -->

- [ ] Review the entire application for security vulnerabilities. <!-- plan:1475 -->
- [ ] Run automated dependency vulnerability checks. <!-- plan:1476 -->
- [ ] Run static analysis and linting. <!-- plan:1477 -->
- [ ] Test account isolation. <!-- plan:1478 -->
- [ ] Test authentication and authorization. <!-- plan:1479 -->
- [ ] Test SSRF protections, including redirects and DNS rebinding scenarios. <!-- plan:1480 -->
- [ ] Test file uploads. <!-- plan:1481 -->
- [ ] Test malicious input handling. <!-- plan:1482 -->
- [ ] Test database migrations. <!-- plan:1483 -->
- [ ] Test backup and restore. <!-- plan:1484 -->
- [ ] Test Docker startup and recovery. <!-- plan:1485 -->
- [ ] Test background job failure handling. <!-- plan:1486 -->
- [ ] Test rate limits. <!-- plan:1487 -->
- [ ] Test user sharing permissions. <!-- plan:1488 -->
- [ ] Test the Windows Agent enrollment and revocation workflow. <!-- plan:1489 -->
- [ ] Do not claim that the application is secure simply because these checks passed. Document the checks performed, their results and any remaining limitations. <!-- plan:1491 -->
- [ ] Never hardcode credentials. <!-- plan:1493 -->
- [ ] Never commit `.env` files containing real secrets. <!-- plan:1495 -->

**Include a `.gitignore` that excludes** <!-- plan:1497 -->

- [ ] Environment files. <!-- plan:1498 -->
- [ ] Extend local database exclusions to dump and backup files. <!-- plan:1499 -->
- [ ] Private keys. <!-- plan:1500 -->
- [ ] API credentials. <!-- plan:1501 -->
- [ ] Local uploads. <!-- plan:1502 -->
- [ ] Logs. <!-- plan:1503 -->
- [ ] Temporary files. <!-- plan:1504 -->
- [ ] Build artefacts where appropriate. <!-- plan:1505 -->
- [ ] Provide a security policy and responsible vulnerability reporting instructions. <!-- plan:1507 -->
- [ ] The application must be safe to expose through a reverse proxy once configured correctly. <!-- plan:1509 -->

**FINAL PRODUCT VISION** <!-- plan:1511 -->

- [ ] Verify household-wide PC management across isolated accounts. <!-- plan:1513 -->
- [ ] Test remote sign-in, selecting an authorised PC, adding games from different stores, researching that hardware, comparing PCs, viewing charts, tracking upgrades and receiving automatic updates. <!-- plan:1515 -->
- [ ] Validate data reliability, analytics usability, account protections, research automation and installation with a new user. <!-- plan:1517 -->
- [ ] Prioritise accuracy, security, maintainability and user experience over rushing out a visually impressive but unreliable application. <!-- plan:1519 -->
- [ ] Build the actual product, not just a demonstration. <!-- plan:1521 -->

<!-- plan:1524 -->

## 37. RigScope Desktop — Official PC Companion Application

- [ ] The RigScope desktop application is a core component of this project. <!-- plan:1526 -->
- [ ] Deliver an optional Windows client that detects hardware and registers a PC with the web server. <!-- plan:1528 -->
- [ ] This should eliminate the need for users to manually enter all their hardware specifications. <!-- plan:1530 -->
- [ ] Build this as a proper companion application, not simply a script. <!-- plan:1532 -->

<!-- plan:1534 -->

### 37.1 Supported operating systems

**Initial priority** <!-- plan:1536 -->

- [ ] Windows 10. <!-- plan:1537 -->
- [ ] Windows 11. <!-- plan:1538 -->

**Design the architecture to support future** <!-- plan:1540 -->

- [ ] Linux. <!-- plan:1541 -->
- [ ] macOS. <!-- plan:1542 -->
- [ ] The desktop application should be independently installable and should communicate securely with the RigScope web server. <!-- plan:1544 -->

**Preferred technologies** <!-- plan:1546 -->

- [ ] Python. <!-- plan:1547 -->
- [ ] PySide6 for the desktop interface. <!-- plan:1548 -->
- [ ] PyInstaller or Nuitka for standalone packaging. <!-- plan:1549 -->
- [ ] Reliable Windows hardware detection libraries and Windows APIs. <!-- plan:1550 -->
- [ ] The application should not require users to install Python separately. <!-- plan:1552 -->
- [ ] Provide a Windows installer or portable executable. <!-- plan:1554 -->

<!-- plan:1556 -->

### 37.2 Automatic hardware detection

**On first launch, automatically detect** <!-- plan:1558 -->

**CPU** <!-- plan:1560 -->

- [ ] Manufacturer. <!-- plan:1561 -->
- [ ] Exact model. <!-- plan:1562 -->
- [ ] Cores. <!-- plan:1563 -->
- [ ] Threads. <!-- plan:1564 -->
- [ ] Base frequency. <!-- plan:1565 -->
- [ ] Current frequency where available. <!-- plan:1566 -->
- [ ] Architecture. <!-- plan:1567 -->

**GPU** <!-- plan:1569 -->

- [ ] Manufacturer. <!-- plan:1570 -->
- [ ] Exact model. <!-- plan:1571 -->
- [ ] VRAM. <!-- plan:1572 -->
- [ ] Dedicated versus shared memory. <!-- plan:1573 -->
- [ ] Driver version. <!-- plan:1574 -->
- [ ] Multiple GPU detection. <!-- plan:1575 -->
- [ ] Integrated graphics detection. <!-- plan:1576 -->

**RAM** <!-- plan:1578 -->

- [ ] Total installed RAM. <!-- plan:1579 -->
- [ ] DDR generation where available. <!-- plan:1580 -->
- [ ] Number of modules where accessible. <!-- plan:1581 -->
- [ ] Module capacity. <!-- plan:1582 -->
- [ ] Frequency. <!-- plan:1583 -->
- [ ] Channel configuration where reliably detectable. <!-- plan:1584 -->

**Motherboard** <!-- plan:1586 -->

- [ ] Manufacturer. <!-- plan:1587 -->
- [ ] Model. <!-- plan:1588 -->
- [ ] Chipset where available. <!-- plan:1589 -->
- [ ] BIOS version. <!-- plan:1590 -->
- [ ] BIOS date. <!-- plan:1591 -->

**Storage** <!-- plan:1593 -->

- [ ] Drive models. <!-- plan:1594 -->
- [ ] SSD/HDD classification. <!-- plan:1595 -->
- [ ] NVMe/SATA where available. <!-- plan:1596 -->
- [ ] Capacity. <!-- plan:1597 -->
- [ ] Available space where permitted. <!-- plan:1598 -->

**Operating system** <!-- plan:1600 -->

- [ ] Windows edition. <!-- plan:1601 -->
- [ ] Windows version. <!-- plan:1602 -->
- [ ] Build number. <!-- plan:1603 -->
- [ ] System architecture. <!-- plan:1604 -->

**Displays** <!-- plan:1606 -->

- [ ] Connected monitors. <!-- plan:1607 -->
- [ ] Resolution. <!-- plan:1608 -->
- [ ] Refresh rate. <!-- plan:1609 -->
- [ ] Display model where available. <!-- plan:1610 -->
- [ ] Show the detected information before registration so users can review and correct incorrect specifications. <!-- plan:1612 -->
- [ ] Do not guess missing specifications. <!-- plan:1614 -->
- [ ] Clearly mark fields that cannot be reliably detected. <!-- plan:1616 -->

<!-- plan:1618 -->

### 37.3 One-click PC registration

**After detecting hardware, display a summary** <!-- plan:1620 -->

- [ ] Detected PC name. <!-- plan:1622 -->
- [ ] CPU. <!-- plan:1623 -->
- [ ] GPU. <!-- plan:1624 -->
- [ ] RAM. <!-- plan:1625 -->
- [ ] Motherboard. <!-- plan:1626 -->
- [ ] Storage. <!-- plan:1627 -->
- [ ] Operating system. <!-- plan:1628 -->

**Allow users to** <!-- plan:1630 -->

- [ ] Register this PC. <!-- plan:1631 -->
- [ ] Choose an existing PC profile to update. <!-- plan:1632 -->
- [ ] Create a new PC profile. <!-- plan:1633 -->
- [ ] Edit detected specifications. <!-- plan:1634 -->
- [ ] Save the configuration as a previous, current or planned build. <!-- plan:1635 -->
- [ ] Each registered device must be associated with the authenticated user's account. <!-- plan:1637 -->
- [ ] Allow a user to manage multiple registered devices. <!-- plan:1639 -->

**Multi-device acceptance scenarios** <!-- plan:1641 -->

**Example account A** <!-- plan:1643 -->

- [ ] Main Gaming PC. <!-- plan:1644 -->
- [ ] Secondary Gaming PC. <!-- plan:1645 -->
- [ ] Laptop. <!-- plan:1646 -->
- [ ] Server. <!-- plan:1647 -->
- [ ] Future Gaming Build. <!-- plan:1648 -->

**Example account B** <!-- plan:1650 -->

- [ ] Gaming PC. <!-- plan:1651 -->
- [ ] Laptop. <!-- plan:1652 -->
- [ ] Future Build. <!-- plan:1653 -->
- [ ] Do not automatically merge devices belonging to different accounts. <!-- plan:1655 -->

<!-- plan:1657 -->

### 37.4 Secure pairing and device enrollment

- [ ] The first connection must use a secure pairing process. <!-- plan:1659 -->

**Suggested workflow** <!-- plan:1661 -->

- [ ] User installs RigScope Desktop. <!-- plan:1663 -->
- [ ] User opens the application. <!-- plan:1664 -->
- [ ] User signs into RigScope through a secure browser-based login or enters a one-time enrollment code. <!-- plan:1665 -->
- [ ] The server verifies the user's identity. <!-- plan:1666 -->
- [ ] The application registers the device. <!-- plan:1667 -->
- [ ] The server issues a unique revocable device credential. <!-- plan:1668 -->
- [ ] The device appears in the user's RigScope dashboard. <!-- plan:1669 -->

**Security requirements** <!-- plan:1671 -->

- [ ] One-time enrollment tokens. <!-- plan:1672 -->
- [ ] Short-lived pairing codes. <!-- plan:1673 -->
- [ ] Unique device credentials. <!-- plan:1674 -->
- [ ] HTTPS-only communication. <!-- plan:1675 -->
- [ ] Credential revocation. <!-- plan:1676 -->
- [ ] Secure local credential storage using Windows Credential Manager or DPAPI. <!-- plan:1677 -->
- [ ] Device ownership verification. <!-- plan:1678 -->
- [ ] Request authentication. <!-- plan:1679 -->
- [ ] Rate limiting. <!-- plan:1680 -->
- [ ] Device-specific audit history. <!-- plan:1681 -->
- [ ] Never embed a shared permanent API key inside the desktop application. <!-- plan:1683 -->
- [ ] Never store user passwords in plaintext. <!-- plan:1685 -->

<!-- plan:1687 -->

### 37.5 Hardware change detection

- [ ] The application should periodically check whether important hardware has changed. <!-- plan:1689 -->

**Examples** <!-- plan:1691 -->

- [ ] GPU replacement. <!-- plan:1692 -->
- [ ] RAM upgrade. <!-- plan:1693 -->
- [ ] CPU replacement. <!-- plan:1694 -->
- [ ] Motherboard replacement. <!-- plan:1695 -->
- [ ] Storage upgrade. <!-- plan:1696 -->

**When a change is detected** <!-- plan:1698 -->

- [ ] Record the newly detected hardware. <!-- plan:1700 -->
- [ ] Compare it against the existing PC configuration. <!-- plan:1701 -->
- [ ] Show the detected changes. <!-- plan:1702 -->
- [ ] Ask the user whether this is an upgrade, replacement or correction. <!-- plan:1703 -->
- [ ] Update the PC configuration only after confirmation. <!-- plan:1704 -->
- [ ] Preserve the previous configuration in the PC's history. <!-- plan:1705 -->
- [ ] Never silently overwrite historical hardware configurations. <!-- plan:1707 -->

<!-- plan:1709 -->

### 37.6 Optional live hardware monitoring

- [ ] Provide an optional monitoring mode. <!-- plan:1711 -->

**When enabled, users can view** <!-- plan:1713 -->

- [ ] CPU utilisation. <!-- plan:1715 -->
- [ ] GPU utilisation. <!-- plan:1716 -->
- [ ] CPU temperature where supported. <!-- plan:1717 -->
- [ ] GPU temperature where supported. <!-- plan:1718 -->
- [ ] RAM usage. <!-- plan:1719 -->
- [ ] VRAM usage. <!-- plan:1720 -->
- [ ] CPU frequency. <!-- plan:1721 -->
- [ ] GPU frequency. <!-- plan:1722 -->
- [ ] GPU power consumption where supported. <!-- plan:1723 -->
- [ ] Storage utilisation. <!-- plan:1724 -->
- [ ] Fan speeds where supported. <!-- plan:1725 -->
- [ ] This information should be displayed in the RigScope web dashboard when the user chooses to share it. <!-- plan:1727 -->

**Monitoring must be** <!-- plan:1729 -->

- [ ] Disabled by default. <!-- plan:1730 -->
- [ ] Clearly indicated when active. <!-- plan:1731 -->
- [ ] Configurable. <!-- plan:1732 -->
- [ ] Pausable. <!-- plan:1733 -->
- [ ] Completely disableable. <!-- plan:1734 -->
- [ ] Provide configurable update intervals. <!-- plan:1736 -->
- [ ] Do not collect more data than necessary. <!-- plan:1738 -->
- [ ] Never transmit live telemetry without explicit user consent. <!-- plan:1740 -->
- [ ] Do not transmit passwords, documents, browser history, personal files, or unrelated system information. <!-- plan:1742 -->

<!-- plan:1744 -->

### 37.7 Optional gaming benchmark capture

- [ ] Plan a future-compatible feature for collecting actual gaming performance data. <!-- plan:1746 -->
- [ ] Do not implement invasive game monitoring. <!-- plan:1748 -->
- [ ] Only capture game performance when the user explicitly enables a benchmark session. <!-- plan:1750 -->

**Potential measurements** <!-- plan:1752 -->

- [ ] Average FPS. <!-- plan:1753 -->
- [ ] 1% lows. <!-- plan:1754 -->
- [ ] 0.1% lows. <!-- plan:1755 -->
- [ ] Frame-time distribution. <!-- plan:1756 -->
- [ ] GPU utilisation. <!-- plan:1757 -->
- [ ] CPU utilisation. <!-- plan:1758 -->
- [ ] RAM usage. <!-- plan:1759 -->
- [ ] VRAM usage. <!-- plan:1760 -->
- [ ] Resolution. <!-- plan:1761 -->
- [ ] Graphics preset. <!-- plan:1762 -->
- [ ] Upscaling settings. <!-- plan:1763 -->
- [ ] Provide a visible recording indicator. <!-- plan:1765 -->
- [ ] The user must be able to stop recording immediately. <!-- plan:1767 -->
- [ ] Never inject code into games, bypass anti-cheat systems, or interfere with protected game processes. <!-- plan:1769 -->
- [ ] Prefer legitimate external monitoring and benchmark tools. <!-- plan:1771 -->
- [ ] Benchmark submissions must include enough information to reproduce and evaluate the result. <!-- plan:1773 -->
- [ ] Do not label estimated performance as an actual measurement. <!-- plan:1775 -->

<!-- plan:1777 -->

### 37.8 Desktop application interface

- [ ] Create a polished desktop UI matching the RigScope website. <!-- plan:1779 -->

**Include** <!-- plan:1781 -->

- [ ] Dashboard. <!-- plan:1783 -->
- [ ] Hardware overview. <!-- plan:1784 -->
- [ ] Registered PC information. <!-- plan:1785 -->
- [ ] Hardware change history. <!-- plan:1786 -->
- [ ] Monitoring controls. <!-- plan:1787 -->
- [ ] Account connection status. <!-- plan:1788 -->
- [ ] Server connection status. <!-- plan:1789 -->
- [ ] Synchronisation status. <!-- plan:1790 -->
- [ ] Application settings. <!-- plan:1791 -->
- [ ] Privacy controls. <!-- plan:1792 -->
- [ ] Update management. <!-- plan:1793 -->
- [ ] Use the same teal/cyan cyber design language. <!-- plan:1795 -->

**Display** <!-- plan:1797 -->

- [ ] Connection status. <!-- plan:1798 -->
- [ ] Last successful synchronisation. <!-- plan:1799 -->
- [ ] Last hardware scan. <!-- plan:1800 -->
- [ ] Agent version. <!-- plan:1801 -->
- [ ] Current monitoring status. <!-- plan:1802 -->
- [ ] Provide useful error messages when the server cannot be reached. <!-- plan:1804 -->

<!-- plan:1806 -->

### 37.9 Automatic startup and background operation

- [ ] Offer optional Windows startup integration. <!-- plan:1808 -->

**Users should be able to choose** <!-- plan:1810 -->

- [ ] Launch manually. <!-- plan:1812 -->
- [ ] Start when Windows starts. <!-- plan:1813 -->
- [ ] Minimise to system tray. <!-- plan:1814 -->
- [ ] Run hardware detection only. <!-- plan:1815 -->
- [ ] Enable optional live monitoring. <!-- plan:1816 -->
- [ ] Hardware detection and synchronisation should use minimal resources. <!-- plan:1818 -->
- [ ] Do not create unnecessary background services. <!-- plan:1820 -->
- [ ] The application must be easy to completely uninstall. <!-- plan:1822 -->
- [ ] Uninstalling should remove local credentials and background components, but must not automatically delete the user's cloud PC history. <!-- plan:1824 -->

<!-- plan:1826 -->

### 37.10 Remote management restrictions

- [ ] The desktop agent is a hardware information and optional monitoring client. <!-- plan:1828 -->
- [ ] It is NOT a remote administration application. <!-- plan:1830 -->

**Prohibited remote capabilities · verify each remains impossible** <!-- plan:1832 -->

- [ ] Remote command execution. <!-- plan:1833 -->
- [ ] Remote shell access. <!-- plan:1834 -->
- [ ] Remote desktop access. <!-- plan:1835 -->
- [ ] Arbitrary file access. <!-- plan:1836 -->
- [ ] Remote driver installation. <!-- plan:1837 -->
- [ ] Remote software installation. <!-- plan:1838 -->
- [ ] Remote BIOS modifications. <!-- plan:1839 -->
- [ ] Remote overclocking. <!-- plan:1840 -->
- [ ] The server should only be able to request permitted hardware scans and explicitly consented telemetry. <!-- plan:1842 -->

<!-- plan:1844 -->

### 37.11 Desktop application updates

- [ ] Implement a secure update mechanism. <!-- plan:1846 -->

**Requirements** <!-- plan:1848 -->

- [ ] Version checking. <!-- plan:1849 -->
- [ ] Release notes. <!-- plan:1850 -->
- [ ] Update notifications. <!-- plan:1851 -->
- [ ] Signed release verification where supported. <!-- plan:1852 -->
- [ ] Secure download verification. <!-- plan:1853 -->
- [ ] Rollback or recovery instructions. <!-- plan:1854 -->
- [ ] Never execute unverified update files. <!-- plan:1856 -->
- [ ] Allow users to disable automatic updates while still receiving notifications. <!-- plan:1858 -->

<!-- plan:1860 -->

### 37.12 Desktop application deliverables

**Produce** <!-- plan:1862 -->

- [ ] Complete Python source code. <!-- plan:1863 -->
- [ ] Windows executable. <!-- plan:1864 -->
- [ ] Windows installer. <!-- plan:1865 -->
- [ ] Application icon and branding. <!-- plan:1866 -->
- [ ] Configuration documentation. <!-- plan:1867 -->
- [ ] Installation guide. <!-- plan:1868 -->
- [ ] Uninstallation guide. <!-- plan:1869 -->
- [ ] API integration documentation. <!-- plan:1870 -->
- [ ] Hardware detection tests. <!-- plan:1871 -->
- [ ] Secure enrollment tests. <!-- plan:1872 -->
- [ ] Device revocation tests. <!-- plan:1873 -->
- [ ] The desktop application must be tested against the actual RigScope backend. <!-- plan:1875 -->
- [ ] Do not create a disconnected desktop mock-up. <!-- plan:1877 -->
- [ ] The website and desktop application must share the same device, user and hardware data. <!-- plan:1879 -->

<!-- plan:1883 -->

## 38. Desktop-to-web integration

- [ ] The desktop application and web dashboard must operate as one unified platform. <!-- plan:1885 -->

**When a user registers a PC through the desktop application** <!-- plan:1887 -->

- [ ] It immediately appears in their web dashboard. <!-- plan:1889 -->
- [ ] Its hardware specifications populate automatically. <!-- plan:1890 -->
- [ ] The PC becomes available in game performance comparisons. <!-- plan:1891 -->
- [ ] The user can trigger game research for that configuration. <!-- plan:1892 -->
- [ ] Hardware changes appear in the PC history. <!-- plan:1893 -->
- [ ] The user can rename and manage the PC through either interface. <!-- plan:1894 -->
- [ ] When a PC is deleted or its access is revoked, the desktop application must respect that change. <!-- plan:1896 -->
- [ ] Device deletion must require confirmation. <!-- plan:1898 -->
- [ ] Preserve historical benchmark records unless the user separately requests their deletion. <!-- plan:1900 -->

<!-- plan:1904 -->

## 39. RigScope development priority

This is the phase-level completion review. The detailed work appears in the preceding sections.

- [ ] The desktop application must be included in the actual project scope. <!-- plan:1906 -->

**Prioritise implementation as follows** <!-- plan:1908 -->

**Phase 1 — Core platform** <!-- plan:1910 -->

- [ ] Finish the web application beyond the current dashboard. <!-- plan:1911 -->
- [ ] Finish remaining login protections, including progressive delays or lockout. <!-- plan:1912 -->
- [ ] Complete profiles beyond display name editing. <!-- plan:1913 -->
- [ ] Expand the starter hardware database to the specifications in §6. <!-- plan:1914 -->
- [ ] Complete PC management and sharing across §§4–5. <!-- plan:1915 -->
- [ ] Complete game metadata and platform support in §7. <!-- plan:1916 -->
- [ ] Complete benchmark storage, revision history and provenance in §§8 and 25. <!-- plan:1917 -->
- [ ] Finish Docker deployment for the full service set. <!-- plan:1918 -->

**Phase 2 — Automatic hardware detection** <!-- plan:1920 -->

- [ ] Windows desktop application. <!-- plan:1921 -->
- [ ] Secure device pairing. <!-- plan:1922 -->
- [ ] Hardware detection. <!-- plan:1923 -->
- [ ] PC registration. <!-- plan:1924 -->
- [ ] Hardware synchronisation. <!-- plan:1925 -->
- [ ] Device management. <!-- plan:1926 -->

**Phase 3 — Benchmark intelligence** <!-- plan:1928 -->

- [ ] Game URL importing. <!-- plan:1929 -->
- [ ] Research engine. <!-- plan:1930 -->
- [ ] Benchmark source verification. <!-- plan:1931 -->
- [ ] FPS estimation. <!-- plan:1932 -->
- [ ] Performance comparisons. <!-- plan:1933 -->
- [ ] Historical tracking. <!-- plan:1934 -->

**Phase 4 — Advanced functionality** <!-- plan:1936 -->

- [ ] AI research integrations. <!-- plan:1937 -->
- [ ] Optional live telemetry. <!-- plan:1938 -->
- [ ] Actual benchmark submissions. <!-- plan:1939 -->
- [ ] Upgrade simulator. <!-- plan:1940 -->
- [ ] Notifications. <!-- plan:1941 -->
- [ ] Advanced analytics. <!-- plan:1942 -->

**Phase 5 — Quality and security** <!-- plan:1944 -->

- [ ] Security audit. <!-- plan:1945 -->
- [ ] Performance optimisation. <!-- plan:1946 -->
- [ ] Backup and recovery. <!-- plan:1947 -->
- [ ] Desktop installer. <!-- plan:1948 -->
- [ ] Complete the release test matrix in §§22 and 36. <!-- plan:1949 -->
- [ ] Production deployment. <!-- plan:1950 -->
- [ ] The desktop agent and web application must be designed together from the beginning, even if their implementation happens in separate phases. <!-- plan:1952 -->
