# Agent work log

Persistent chronological handoff record. Append entries before implementation, update at milestones and finalize before stopping. Preserve prior history. Never store secrets, raw user data or invented results.

## Bootstrap status

Documentation starter provided to the team. Implementation, Git initialization, tests and deployment have not been performed in the target repository by this starter package. First agent: inspect the workspace and follow section 0 of `spec.md` and `AGENTS.md`.

## Entry template (copy for each task)

### YYYY-MM-DDTHH:MM:SS±HH:MM — Agent/session — Task title

- Status: IN PROGRESS / DONE / PARTIAL / BLOCKED
- Starting branch/commit:
- Objective and acceptance criteria:
- Plan — what I will do and how:
- Expected files and tests:
- Progress / actual implementation (what, how, why):
- Files changed and relevant functions:
- Commands executed and observed results:
- Tests not run / known limitations:
- Spec deviations: None or IDs from `SPEC_DEVIATIONS.md`
- Git state / commit reference if available:
- Blockers:
- Next steps (ordered, actionable):
- Handoff: how to reproduce and resume:

### 2026-11-27T22:50:00-05:00 — Codex — CicloLocal v0.2 implementation

- Status: IN PROGRESS
- Starting branch/commit: Empty workspace apart from the user's code-first Impeccable preference. Initialized local `main` with GitHub Desktop's bundled Git. No starting commit or remote.
- Objective: Implement the P0 consumer and business demo against the versioned API and persist scoped plans in PostgreSQL.
- Plan: Record product context from the supplied spec. Build the schema, migrations, fixtures and acceptance tests, then wire the Expo and Next.js shells, and exercise both from a browser. Validate offline delivery and account dependencies separately.
- Expected files and tests: `backend/`, `apps/`, `packages/`, `data/`, and repository docs. Pytest, TypeScript checks, production builds and browser acceptance.
- Spec deviations: None identified at startup. Public deployment depends on authorized hosting access.

### 2026-11-27T23:06:00-05:00 — Codex — Backend and toolchain milestone

- Status: IN PROGRESS
- Initial documentation commit: deb0b49. Supplied Markdown hard breaks were preserved after reviewing the staged source separately.
- Set up portable Node 22.23.5, Python 3.13.18 and PostgreSQL 17.12 for this Windows workspace. Local DB listens on 127.0.0.1:55432. Connection secret is in ignored .env only.
- Added typed contracts, explicit Alembic migration, versioned fictional fixtures, separate matching/sourcing/persistence services, scoped bearer keys and provider-portable AI. Monthly releases use fixed non-overlapping groups and suppress fewer than 10 requests. The seeded baseline is independent of consent contributions.
- Next: generate frontend DTOs from OpenAPI, complete the Next.js and Expo shells, validate the migrated PostgreSQL workflow and run both browser workflows.

### 2026-11-27T23:19:00-05:00 — Codex — Integrated local demo

- Status: IN PROGRESS
- `python -m alembic upgrade head` applied migration 0001 to PostgreSQL 17.12. `python -m app.seed` ran twice. `/health` and `/ready` responded successfully.
- Added independently built Expo and Next.js frontends, Spanish/English consumer copy, replaceable UI and shared generated API types. The tests exercise recovery keys in fresh browser contexts, matching failure and retry, disabled AI, suppression, sourcing and accessibility. Production exports ran from `apps/mobile/dist` and `apps/web/out` over separate loopback origins.
- Initial backend pytest run: 10 passed. Initial browser checks passed the viewport/keyboard/axe cases at both widths. Workflow checks exposed overly broad saved-plan selectors and an ambiguous dashboard select label. Updated these together with a heading hierarchy and price detail layout on listing results and inline consumer save errors. Rebuilding and rerunning the tests.
- Spec deviations: DEV-001 local-only deployment while hosting credentials and off-network phone verification remain pending. DEV-002 fixed monthly publication for contributed sample signals.

### 2026-11-27T23:22:53-05:00 — Codex — Verification and handoff

- Status: PARTIAL for the complete deployment brief. Local P0 workflows and builds are complete. Public hosting, physical off-network phone verification and the optional APK remain pending (DEV-001). Reporting behavior and its demo tradeoff are tracked in DEV-002.
- Delivered: shared OpenAPI types, FastAPI, PostgreSQL migration and fictional seed, Expo consumer app, Next.js landing page and dashboard, provider-portable optional assistant, scoped consumer and production plan persistence, and release-based demand suppression. README and API, data, UI, evidence and test docs are current.
- Validation: PostgreSQL migration and idempotent seed, live `/health` and `/ready`, 10 pytest tests, Ruff lint and format, both TypeScript checks, both production exports, 5 Chromium workflow/accessibility tests and the design detector. See docs/TEST_RESULTS.md for exact commands, the test client deprecation warning and untested items.
- Preview: API http://localhost:8000, Expo http://localhost:8081/, website http://localhost:3000/ and business http://localhost:3000/negocios/. Static preview processes were started from the repo root using `http.server --directory` so Windows does not lock the export directories during rebuilds.
- Reproduce: follow README. This Windows session used portable Node and Python under `%TEMP%/ciclolocal-toolchain`; the venv and local PostgreSQL URL are ignored. If restarting the same local database, use its existing cluster on port 55432 before restarting Uvicorn. Reuse the dedicated DB to preserve test plans. The initial docs commit was deb0b49; the implementation commit appears in Git history and the final handoff.
- Remaining work: obtain authorized database, API, website and mobile hosting access; publish the three HTTPS origins with the corresponding environment settings; verify both plan flows from a fresh physical phone off-network; then complete organizer submission metadata. Confirm optional EAS APK distribution with the team.

### 2026-11-27T23:28:41-05:00 — Codex — Public deployment rehearsal

- Status: BLOCKED on account access. User authorized proceeding with the deployment and requested verification. Starting branch main at f0b638b, no remote configured.
- Re-ran `npm run test:e2e` against the local production exports and PostgreSQL. All 5 browser tests passed. A production-settings TestClient smoke passed readiness, both HTTPS origin preflights, rejection of a loopback origin and no-store assertions. Details are in TEST_RESULTS.md.
- No provider CLI session, environment credentials or connected Railway, Supabase or Vercel account was available to this workspace. Surfaced provider connection options. Verified current Railway pre-deploy, Vercel monorepo and Expo static hosting documentation. README now covers an independent Expo export on a separate static project.
- Organizer's public rules and current schedule give Sunday, November 29 at 3:00 PM ET as the submission deadline. The public pages did not confirm Expo web acceptance for Track 1. Verify this with the participant portal or organizers. [Rules](https://kdubhacks.com/rules) and [current schedule](https://kdubhacks.com/schedule).
- Spec deviations: DEV-001 is still active. No public deployment was attempted. No hosting provider selection or phone acceptance claim changed.
- Resume: use authorized account access to provision PostgreSQL, reserve the frontend origins, deploy the Railway API with migrations and seed, build and publish the two clients, and verify public HTTPS and fresh physical-phone persistence. The local previews remain available.

### 2026-11-27T23:36:41-05:00 — Codex — Homepage language switch

- Status: IN PROGRESS. Starting branch main at 651e171 with a clean worktree.
- Objective: Put an English option on the public homepage in the screenshot and pass the chosen language into the local consumer app.
- Plan: Use static Spanish and English homepage URLs with correct document language. Reuse website chrome and copy module, and use the consumer app’s stored language preference alongside a link parameter. Expected files are the website routes, shared UI and copy, consumer initialization and the browser suite.
- Validation: Typecheck, rebuild the two exports, test both language directions and app launch, and rerun the browser workflow and accessibility suite. Spec deviations: None.

### 2026-11-27T23:39:56-05:00 — Codex — Homepage language switch verification

- Status: DONE. Added the English homepage at `/en/`, with a visible language switch in both homepage headers. Static locale-specific layouts set the document language. The homepage passes the selected language into the Expo app and the app saves it locally. The business dashboard link from the English homepage identifies its Spanish language.
- `npm run build`, `npm run typecheck` and `npm run test:e2e` passed against the local previews. All 6 browser tests passed, including accessibility scans at 390px and 1440px. Additional Chromium verification covered opening the English homepage from the consumer app. Impeccable detect returned no findings. See TEST_RESULTS.md.
- Handoff: Refresh http://localhost:3000/ and choose English, or open http://localhost:3000/en/ directly. The local preview serves the new builds. Spec deviations: None. Public hosting remains tracked under DEV-001.

### 2026-11-27T23:46:20-05:00 — Codex — Catalogue addendum 1.0

- Status: IN PROGRESS. Starting from clean `main` at 1d70b22. No remote configured. Copied the supplied addendum verbatim to `docs/CATALOGUE_SPEC.md`.
- WHAT: Add a fictional, attributed Costa Rican product catalogue, transactionally imported observations, and catalogue search and comparison in the existing consumer app.
- HOW: Add scope-consistent SQL tables and a forward backfill for legacy listing IDs. Project the latest eligible price and separate stock date through API v1, retain plan snapshots, and isolate any research imports from public use. Keep the existing business and AI services. Seed a diverse fictional slice and verify the full API and browser paths.
- WHY: Preserve existing plan and endpoint contracts while separating pack identity, availability and price history. The fictional dataset remains usable without approved retailer feeds or AI.
- Validation: Source documentation, Alembic upgrade from 0001, PostgreSQL and importer dry-run/apply, pytest, generated schema, typecheck, builds and Chromium. Files are in the existing backend, Expo app, shared API client and docs. No catalogue-specific deviations identified at kickoff. Public hosting remains DEV-001.

### 2026-11-27T23:57:22-05:00 — Codex — Catalogue persistence and migration milestone

- WHAT: Added the scoped relational catalogue, fictional source and CSV data, append-only price observations, and a validated operator import with dry-run and atomic apply.
- HOW: Revision 0002 builds the catalogue and backfills legacy listings. The first local PostgreSQL upgrade rolled back on a canonical identity collision between pre-existing equivalent products. Backfill now uses a canonical product and pack internally while retaining each historic API product and listing ID. The old JSON rows are retained as an archive.
- WHY: Keeps legacy links and saved plans stable while supporting normalized price comparison and later observations. No real source data was ingested. Next, verify the revised migration and API, then expose browse and comparison in the bilingual consumer UI.

### 2026-11-28T00:11:27-05:00 — Codex — Catalogue workflow verified and handed off

- Status: DONE for local implementation of catalogue P0. Hosted verification remains DEV-001. The optional target is represented by the addendum’s permitted vertical slice of 38 variants, 40 listings and 40 fictional price observations. No new spec deviation. No real source feed was imported or activated.
- WHAT: Added the catalogue source review, saved the addendum verbatim, shipped normalized packs and prices, connected the bilingual catalogue and recommendation flow, and documented additive API 1.1.0. The business page now shows sample catalogue coverage beside the existing suppressed demand report.
- HOW: Used revision 0002 and the existing import/seed environment. Verified legacy listing IDs, the original idempotency hash, and plan snapshots in an upgrade test. Scoped queries and composite foreign keys keep research records out of demo reads. The new Catalogue tab reuses listing cards and the existing recommendation controller. Read README and API.md for commands and contracts.
- WHY: Separates dated prices from stock and records the source while retaining access-plan history and storefront compatibility. Missing prices, eligibility, availability and costs remain visible. Demo use stays independent of external providers.
- Observed: 27 pytest tests, 7 Playwright browser tests, both production exports and TypeScript checks, Ruff lint/format, and Alembic check passed. An isolated PostgreSQL database verified clean migrations, two seeds, zero writes for dry-run and exactly one new observation across two identical applies. The local API is serving revision 0002 data on port 8000. Details and limitations are in TEST_RESULTS.md.
- Handoff: Refresh http://localhost:8081/ and open Catálogo. Use the example in README to compare prices and start a plan. CLI operators should use the fictional template for dry-run and apply. For public release, run a live Alembic upgrade and explicit seed, then deploy the rebuilt clients and verify the public API and off-network phone recovery. DEV-001 remains open. Candidate adapters and public history/export are P1.

### 2026-11-28T00:14:54-05:00 — Codex — Regional product discovery and education

- Status: IN PROGRESS. Start from clean main at 0b3b1da.
- WHAT: Replace the consumer’s default quantity/disposable-first form with a Central American locality and optional travel radius, currency-aware budget, specific products and an educational chat.
- HOW: Keep the v1 routes and saved-plan compatibility. Resolve public settlement names locally against an attributed gazetteer, estimate pack affordability from dated reference rates, and use the current fictional catalogue. Answer common education questions with bilingual source-reviewed content. If the AI provider is configured, give it only fixed topic and guidance IDs to choose from.
- WHY: Let people describe where and how they can shop without promising stock outside the sample dataset, requiring them to know quantities, or sharing private messages. The formula-based recommendation and fallback remain available without an AI key.
- Planned verification: Existing and new pytest cases, generated API types, build, local phone-sized browser flows, source links, no persistence of raw user-entered locality text or messages, and compatible plan recovery. Explicit changes to the prior consumer form and scope are tracked in DEV-003.

#### Implementation milestone

- WHAT: Added the local gazetteer, dated budget conversions, one-pack comparisons and reviewed educational Q&A. The consumer Search and Catalogue share locality and currency controls, and the Guide takes typed questions with product context for follow-ups.
- HOW: Kept the existing PostgreSQL catalogue, recommendation routes and client state boundaries. Extended the OpenAPI schemas and used the backend to resolve locality aliases, apply straight-line distances, convert budgets and select source-linked guide cards.
- WHY: Shared controls keep shopping criteria consistent. Saving canonical locality IDs and using reviewed cards keep location and health text out of persisted plans and provider prompts. The existing no-key workflow and API compatibility remain covered by regression tests.

#### Verification and handoff — 2026-11-28T00:36:39-05:00

- Status: DONE. DEV-003 implements the requested consumer changes on the existing API and app. The reference files and attribution are under `data/reference` and the contract, data dictionary, UI guide and README reflect the new workflow.
- WHAT: Verified location lookup in every country, geographic filtering, a USD budget, pack costs and category matching. Confirmed a bilingual no-key guide and bounded mock provider selection. Plan reopen and migration compatibility passed.
- HOW: Ran `python -m pytest -q` (39 passing), `ruff check app tests`, `ruff format --check app tests` and `python -m alembic check` from `backend`. Regenerated the OpenAPI client. Ran `npm run typecheck`, `npm run build` and `npm run test:e2e` (9 passing). Looked at phone and desktop renders and ran the Impeccable UI detector. See [TEST_RESULTS.md](TEST_RESULTS.md) for observations.
- WHY: The combination exercises current shopping and guide flows using their normal entry points while keeping legacy plans and API behavior recoverable.
- Handoff: Refresh http://localhost:8081/. Try Santa Cruz with a 30 km radius and a USD 4.50 budget, then open Product guide and ask a question about use or care. The local API on port 8000 uses the existing PostgreSQL schema and data. Live provider credentials and public hosting were not exercised. Public deployment and off-network device verification remain tracked under DEV-001.

### 2026-11-28T00:38:06-05:00 — Codex — English business dashboard

- Status: IN PROGRESS. Started from clean main at fef8c04.
- WHAT: Add an English option to the business dashboard and link each homepage to its matching dashboard.
- HOW: Use localized routes and the same demand, materials and sourcing components. Translate labels and status messages, use the selected locale for requests and formatting, and reuse existing proposal storage.
- WHY: English-speaking visitors need to complete the whole business workflow. Sharing the views and storage keeps the two languages aligned.
- Planned checks: TypeScript, static export, browser language navigation, an English comparison and proposal, saved proposal recovery across languages, and phone-width accessibility. Deviations: None.

#### Implementation milestone

- WHAT: Added `/en/business/` and an English/Español link on both dashboard routes. Localized demand reports, sourcing, saved proposals and feedback.
- HOW: Passed the route language through the shared site frame, controller, API client and UI. Used existing bilingual names for sample lots and the same saved proposal storage.
- WHY: The English homepage now leads directly to the matching dashboard. Bookmarked dashboard links and saved proposals work in either language.

#### Verification and handoff — 2026-11-28T00:43:00-05:00

- Status: DONE. Deviations: None. The English and Spanish pages share the same report, sourcing workflow and browser-stored proposal key. Changing language opens the corresponding page, which resets temporary filters and unsaved selections.
- WHAT and HOW: Ran `npm run typecheck`, `npm run build -w @ciclolocal/web` and `npm run test:e2e` (10 passed). Verified both routes live locally and inspected the dashboard at 390 and 1440 CSS pixels. The Impeccable detector returned zero source findings. See [TEST_RESULTS.md](TEST_RESULTS.md).
- Handoff: Refresh http://localhost:3000/negocios/ and choose English, or open http://localhost:3000/en/business/ directly. The static website export is in `apps/web/out`. Public deployment remains tracked under DEV-001.

### 2026-11-28T01:00:03-05:00 — Codex — Consumer discovery and primary SDG 6.2

- Status: IN PROGRESS. Started from clean main at ab97224.
- WHAT: Organize consumer discovery around location, budget and product interests. Add country and currency menus, local autocomplete with optional device location, distance presets, free and open budget choices, multiple product types and collapsed advanced preferences. Correct the primary SDG in both languages.
- HOW: Extend the existing Expo screens, shared API client and FastAPI models. Reuse the local gazetteer through a provider interface. Preserve legacy fields, saved snapshots and consent controls. Continue using known CRC prices and dated reference rates to calculate currency estimates. Update the landing page, public sources, dashboard and documentation.
- WHY: Make first use approachable, show what is locally available and protect location privacy. Center menstrual hygiene access on SDG 6.2 and keep responsible sourcing and reuse as supporting SDG 12 benefits.
- Planned checks: API compatibility, scoped locality lookup, allow/deny device access, trustworthy conversion and missing-rate fallback, multiple categories and free-only filters, saved plan recovery, bilingual static exports, phone and desktop interaction, and axe. See DEV-004 and DEV-005.

#### Implementation milestone

- WHAT: Added the shared location, budget and product sections, advanced distance and display settings, coordinate-free saved plans and multi-category and free-option logic. Updated the public site, dashboard, app metadata and product documents to make SDG 6.2 primary and explain the scope of indicator 6.2.1.
- HOW: The local provider serves debounced name suggestions and optional rounded device lookups. The consumer confirms the suggested locality. The additive 1.3.0 contract uses repeated category filters and separate display and budget currencies. The static Next.js site launches the same Expo workflow on phones and desktop.
- WHY: A single shared flow keeps the app and its browser export in step. Keeping original CRC prices, coverage limits and the consent step visible preserves the meaning of fictional results and aggregate requests.

#### Verification and handoff — 2026-11-28T02:02:30-05:00

- Status: DONE for the requested local implementation. DEV-004 corrects the primary SDG and DEV-005 extends the discovery flow. Website and evidence changes were committed as `7044f22`.
- WHAT: Verified consumer search and catalogue, independent currencies, opt-in locality suggestion and manual fallback, multiple categories, free-only filters, and saved plans. Checked English and Spanish public impact copy and separate official indicator language.
- HOW: 43 backend tests, 12 Chromium tests, both web builds, Expo Android bundle export, Ruff, TypeScript, Alembic consistency and axe at 390 and 1440 CSS pixels. Manually reviewed the discovery flow and ran Impeccable. See [TEST_RESULTS.md](TEST_RESULTS.md).
- WHY: The checks cover normal search, geography and price uncertainty, keyboard and screen-reader states, and recovery of existing plans through production entry points.
- Handoff: Refresh http://localhost:8081/ for the three-question flow and http://localhost:3000/ for the updated website. Rebuild Expo web after changing the optional default distance setting. Deploy the API and clients together for contract 1.3.0 and enable HTTPS for browser device location. Native permission behavior on a physical device and authorized public hosting remain under DEV-001.

### 2026-11-28T03:18:05-05:00 — Codex — Tailwind theme editor diagnostic

- Status: IN PROGRESS. Started from main at b55559f with a separate uncommitted `.gitignore` edit.
- WHAT: Check the diagnostic at `@theme inline` and resolve it in the workspace.
- HOW: Verify the Tailwind build and teach the CSS language service the directive if the compiler accepts it.
- WHY: Preserve theme tokens and continue reporting unknown CSS rules elsewhere. Planned verification includes the web build and targeted CSS validation. Deviations: None.

#### Verification and handoff — 2026-11-28T03:19:36-05:00

- Status: DONE. The web build accepts `@theme inline`. The default CSS language service reproduced the unknown at-rule warning.
- WHAT and HOW: Registered just `@theme` in `.vscode/tailwind-css-data.json` through the workspace's `css.customData` setting. `npm run build -w @ciclolocal/web` passed. A direct run of the CSS language service confirmed that the real stylesheet's `@theme` warning disappears and an injected unknown directive still produces a warning.
- WHY: This keeps Tailwind theme processing and regular CSS diagnostics active. The VS Code workspace setting is applied when the repository root is open. Deviations: None.

### 2026-11-28T03:46:28-05:00 — Codex — Consumer-to-business market intelligence

- Status: IN PROGRESS. Started from main at 4d76dbb with a separate uncommitted `.gitignore` edit.
- WHAT: Extend the consented search pipeline and release aggregates, then build a mechanism for filtered market metrics, supply evidence, opportunities, an assistant and saved reports. Keep the sourcing workflow available as a module.
- HOW: Reuse saved consumer plans, scoped demo sessions, the verified catalogue projection and the closed-month release service. Classify evidence server-side, publish only fixed eligible cohorts, provide an isolated reviewed live-data input and route manual and guide-assisted discovery through the same consent path.
- WHY: This connects consumer choice to commercial intelligence while preserving confidentiality and keeping observed supply, assumptions and requests distinct. Planned checks include migration and retry compatibility, suppression and mode isolation, working local reports and assistant, and bilingual responsive browser checks. See DEV-006 and DEV-007.

#### Implementation milestone

- WHAT: Added migration 0003, one consent pipeline, sealed cohort partitions and market API 1.4.0. Added six dashboard modules, a reviewed assistant and report persistence, with English and Spanish shared views.
- HOW: Use coarse scope and budget bins in private event metadata. Aggregate over consenting sessions, expose only released cohorts and keep every public filter tied to the same cohort set. Pair verified supply observations with compatible currency and pack context. Report reads verify owner or recovery key. Updated the local PostgreSQL schema and seeded the fictional market scenarios.
- WHY: Access gaps and unavailable evidence need separate treatment. Reviewed live data remains isolated from demo fixtures. Existing consumer plans and sourcing proposals use their prior recovery paths.

#### Verification and handoff — 2026-11-28T04:14:24-05:00

- Status: PARTIAL for the full brief. The local consumer-to-business demo, dashboard, consent privacy, reports and reviewed live-snapshot support are complete. Direct live intake and approved retailer/Places integrations remain pending under DEV-007. Public deployment remains under DEV-001.
- WHAT and HOW: Applied migration 0003 and seeded the existing local PostgreSQL database. The API schema export, Alembic check, Ruff and 48 pytest tests passed. TypeScript, both web builds, all 14 browser tests and the 390/1440 px accessibility checks passed. Reviewed the desktop and phone dashboard and the saved-report workflow. Core commit `780fe0a`. See [TEST_RESULTS.md](TEST_RESULTS.md).
- WHY: The demo demonstrates the closed-month release and investigative workflow using actual backend records while keeping real supply and unverified demand out of the demo. The workspace explains price, availability and missing evidence separately.
- Handoff: Open http://localhost:3000/en/business/ or http://localhost:3000/negocios/ and choose Market opportunities. A hosted upgrade must apply Alembic and reseed before serving API 1.4 clients. For a live pilot, obtain approved source access, review publication permissions and consent governance, and configure a separate reviewed snapshot per [MARKET_INTELLIGENCE.md](MARKET_INTELLIGENCE.md).

### 2026-11-28T13:37:00-05:00 — Codex — Reviewed live catalogue and community access

- Status: IN PROGRESS. Started on main at 1405ae9. An unrelated uncommitted .gitignore edit is preserved.
- WHAT: Review the attached v0.3 live-catalogue specification, extend the existing catalogue and public discovery, add bounded source ingestion and community access, and verify the migration path.
- HOW: Preserve the previous baseline and the demo, use additive Alembic changes and the existing FastAPI, Expo and Next.js services, and separate reviewed live evidence from sample records at the server. Verify databases and responses with synthetic test fixtures.
- WHY: Live discovery needs credible provenance and useful empty states before authorized observations are available. Scope separation preserves the fictional judging experience and historical records.
- Planned checks: Forward migration and idempotent replay, approval and collector limits, normalized prices, live/demo isolation, market evidence and community privacy, API exports, frontend types and builds. See DEV-008 and DEV-009.
- Preflight: The configured target is an HTTPS Supabase project with a Data API secret. No PostgreSQL DSN or DDL credential was available in project configuration. Data API probes returned HTTP 404 for two requested application resources. This does not establish the PostgreSQL revision.

#### Schema and intake milestone

- WHAT: Added revision 0004 and live-only catalogue, community and intake structures. Extended original-currency pricing and server-scoped plans while retaining the earlier import identities and CRC contract.
- HOW: Use the existing catalogue models and a shared normalized CSV/Firecrawl write path. Require explicit review and enabled source configuration. Keep credit debits and item decisions in durable audit records. Keep hosted project matching and DDL routing in Alembic configuration.
- WHY: A stable source and scope protect existing plans and price history. The collector cannot write fictional data to live scope or infer local stock from an online page. The next milestone wires live provenance, location fallback and public forms into the existing UI.

#### Consumer, market and partnership milestone

- WHAT: Added live consumer catalogue, recommendations and plans, opt-in Places lookups, optional quantity, accessible budget controls, community directory, business supply projection and bilingual partner inquiry.
- HOW: Use scoped sessions and recovery across the existing API client and apps. Require explicit source provenance, original currency, date and geographic confidence. Community offers and partner inquiries have dedicated validation and review.
- WHY: Support discovery even when keys or observations are unavailable. A local test can exercise the real persistence paths without treating fictional input as live evidence. See DEV-010.

#### Verification and handoff

- Status: PARTIAL for the full specification. Local implementation and managed migration checks are complete. Hosted migration, real collection and production scheduling are blocked under DEV-009. DEV-010 records the bounded discovery strategy, Places matching, native budget and material evidence limits.
- WHAT: Verified revision 0004 on two disposable local PostgreSQL schemas, the SQLite and PostgreSQL legacy-upgrade cases, the API scope boundary, and both browser experiences. The fictional demo projection returned 40 listings. The isolated live projection had zero published offers. The 15 local registry entries remained pending. No live observations, real consumer demand, or real partner leads were collected.
- HOW: Ran pytest with the isolated local PostgreSQL DSN, Ruff, Alembic current/heads/upgrade/check, offline SQL review, typed contract export, builds and Playwright. Exercise hosted setup using the corresponding commands in the database and operations runbooks. Test outcomes are in [TEST_RESULTS.md](TEST_RESULTS.md).
- WHY: Preserve original records and honest scope/coverage while providing a complete path to approve, ingest and surface traceable evidence.
- Next: Supply a PostgreSQL DSN for the existing Supabase project, confirm backups and runtime role, apply revision 0004, then run a capped approved retailer smoke and set the Railway schedule only after observing a successful run. See [HANDOFF.md](HANDOFF.md), [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) and [LIVE_OPERATIONS.md](LIVE_OPERATIONS.md).

### 2026-11-28T14:56:51-05:00 — Codex — PowerShell Alembic startup and configured Supabase

- Status: IN PROGRESS. Started on main at 3057689. The separate .gitignore edit remains untouched.
- WHAT: Reproduce the system Python module failure, verify the configured migration command, and correct the backend settings validation for the Google Places selection.
- HOW: Use the repository virtual environment, retain the bundled gazetteer and existing live-only Places policy, add a regression check to the migration fixture and document the PowerShell command.
- WHY: The user's configured provider should pass startup validation and allow Alembic to reach PostgreSQL.
- Preflight: The project venv contains Alembic. The actual configured matching Supabase session pooler at port 5432 returned password authentication failed after a per-process location setting override. No hosted schema or migration writes were performed. No spec deviation.

#### Confirmed connection milestone

- Corrected the template brackets and URL-encoding in the ignored dotenv entry after confirming authentication. The configured project, PostgreSQL database and public schema matched. The authenticated role can create tables. Read-only inspection found zero public tables and no Alembic revision, so there was no existing application data to preserve. The reviewed repository head is 0004. Proceeding with the previously authorized additive migration against this confirmed target.

#### Verification and handoff

- Status: DONE for the Alembic command and the previously authorized hosted schema upgrade. The configured Supabase target is redacted as `https://[redacted].supabase.co`. Revision 0004 is applied. The repeat upgrade and Alembic check succeeded.
- WHAT and HOW: Enabled validation of the existing Google selector while retaining the independent local gazetteer and live/key requirements. Used the project interpreter from PowerShell. Corrected and verified the ignored DSN's login before migration. Verified 18 managed tables, protected reads and zero records in the sampled application tables. Ran Ruff and all 61 local backend tests and three read-only live-scope HTTP endpoint checks against the hosted database.
- WHY: Keep Windows commands reproducible and preserve truthful empty states on a freshly migrated project. No demo seed, data collection or public deploy was performed. See the [database runbook](DATABASE_SCHEMA.md) and [test results](TEST_RESULTS.md).

### 2026-11-28T15:05:58-05:00 — Codex — Retailer branches and geographical precision

- Status: IN PROGRESS. Started from main at 5fa15dd with unrelated .gitignore and editor edits.
- WHAT: Add one-to-many retailer branches, community distribution locations, branch-scoped product listings, radius search, reviewed ingestion and coarse market geography.
- HOW: Reuse the existing catalogue tables and scope keys. Use additive Alembic operations and PostGIS geography indexes on supported PostgreSQL. Preserve legacy location facts and keep Google content transient except permitted place IDs. Rehearse with existing PostgreSQL and SQLite fixtures before applying to Supabase.
- WHY: Physical branch evidence and online product availability need independent records. Verified local distance improves discovery without retaining precise consumer locations.
- Preflight: The configured Supabase session pooler authenticated. Public schema is at 0004, and existing retailer, listing, community, plan and demand tables are empty. PostGIS 3.3.7 is available and was absent. The configured role can create in the existing extensions schema. See DEV-011.

#### Migration rehearsal and live preflight

- WHAT: Added revision 0005 for scoped branches, distribution sites, listing foreign keys and PostGIS geography indexes. Local SQLite and PostgreSQL migration tests preserved a legacy branch reference, locality, region and an online listing. The rehearsed PostgreSQL library does not include PostGIS.
- HOW: PostgreSQL uses additive schema operations. The migration copies only explicitly recorded branch references and leaves missing addresses, coordinates and verification dates null. The expression GiST indexes use the actual PostGIS extension schema. The configured Supabase target was confirmed at 0004 with extension availability and no existing branch-dependent records.
- WHY: Verified source records need stable, independent identities. Unknown positions stay outside measured radius results and online offers cannot inherit branch inventory. Applying the explicitly authorized 0005 upgrade to the confirmed hosted target.

#### Hosted verification and handoff

- Status: DONE for the schema migration, geographic API, reviewed ingestion and client changes. Remaining provider operations still require approved source records and operating permissions per DEV-009. DEV-011 records the scope revision, local distance fallback and online migration requirement.
- WHAT: Applied and verified 0005 on the configured Supabase database. PostGIS 3.3.7 and both geography GiST indexes are active. The listing and community foreign keys, constraints and role protections were verified. Existing managed counts were preserved. Hosted branch, offer and community results remain empty.
- HOW: Ran Alembic current, upgrade, repeat upgrade and check. The comparison now recognizes the PostGIS extension-owned spatial reference table. Verified index query planning, actual hosted distance in kilometres, and read-only routes. Ran Ruff, 65 backend tests, TypeScript checks, both frontend exports and 17 Playwright cases on separate local schemas. Updated the baseline, data dictionary, API, operations and handoff. See [test evidence](TEST_RESULTS.md).
- WHY: Preserve existing coverage while letting verified locations drive distance and branch-specific availability. Roll up only released demand and clearly differentiate physical retailer observations, online offers and missing evidence.
- Handoff: Start with [the geography contracts](GEOGRAPHY.md) and [migration evidence](DATABASE_SCHEMA.md). Register only approved branch and public distribution evidence. The local preview fixture is fictional. Real provider calls and public frontend deployment were not performed.

### 2026-11-28T16:16:20-05:00 — Codex — Local app access on port 8081

- Status: IN PROGRESS. Started from main at f5f327f with unrelated Git ignore and editor edits.
- WHAT: Restore the browser app on port 8081, whose current bundle calls the isolated API on port 8201.
- HOW: Add the exact browser origin to the preview API's launch configuration, restart that preview, and verify the real recommendation request from 8081. Use the existing isolated local fixture schema.
- WHY: The browser's preflight received HTTP 400 because 8081 was missing from that preview's allowlist. No spec deviation.

- Status: DONE. Added the exact port 8081 origin to the isolated port 8201 API and restarted it. Used Playwright to submit recommendations from ports 8081 and 8282. Both returned HTTP 200 and displayed results. The test used the existing local geo_live schema. No application code or database migration was needed.
- Reproduce: Preserve the existing origins and include http://localhost:8081 in ALLOWED_ORIGINS for the API named by the app build's EXPO_PUBLIC_API_URL. Restart that API process and reload the app. See [the handoff](HANDOFF.md).

### 2026-11-28T16:34:45-05:00 — Codex — OpenStreetMap location and geography pipeline

- Status: IN PROGRESS. Main starts at a90604f with existing user edits to Git ignore and editor settings.
- WHAT: Add a provider-independent OpenStreetMap lookup, a separately licensed mapped geographic layer, small Overpass discovery and country extract imports for all seven countries.
- HOW: Keep autocomplete on the bundled locality index. Use submitted, optional Nominatim queries with an application-wide gate and cache. Use Geofabrik extracts for the large import and a separate scheduled worker. Reuse the PostGIS branch schema with source separation and public ODbL export. Make Google Places opt-in.
- WHY: Offer geographical discovery without Google Cloud billing while preserving unknown inventory and independent Firecrawl evidence.
- Preflight: The configured Supabase project is at 0005 with PostGIS. Existing product, listing and location tables are empty. Reviewed the Nominatim service policy, Overpass guidelines, and Geofabrik/ODbL source terms. See DEV-012.

#### Provider and database milestone

- WHAT: Added API contract 1.7, migration 0006, OSM source and identity fields, a shared public-locality cache, and a distinct geospatial API projection and ODbL export. Google now requires an explicit enable flag.
- HOW: Rehearsed Alembic on the disposable PostgreSQL target, then applied 0006 to the configured Supabase project and confirmed it is the head. An actual submitted Liberia lookup returned a canonical locality with OSM attribution twice. The downloaded extracts passed provider checksums. Country shapes clip buffered extracts to limit cross-border attribution. Same-source upserts and the Nominatim lease use SQL RETURNING to work with the Supabase driver.
- WHY: Keep geographical provenance and public licensing visible without changing evidence for product listings, documented branches, verified aid or the market dashboard. The map refresh is a separate monthly worker.
- Operator notes: A first read-only Overpass request to the default instance returned HTTP 502. A subsequent request to the Private.coffee instance timed out. No Overpass-derived writes were attempted. Verified local bulk parsing and Supabase writes from the downloaded extracts are proceeding independently. See DEV-012.

#### Hosted checks and handoff

- Status: PARTIAL. The implementation, Supabase upgrade, all seven country imports, live lookups and local preview are verified. Automatic Railway activation and a public frontend rollout remain pending because the workspace has no Railway credentials or linked service. See DEV-012.
- WHAT: Imported 20,850 active OpenStreetMap places from the dated November 27 UTC snapshot. Confirmed independently documented and live product, stock, price, community programme and demand stores were unaffected. Added policy-compliant submitted lookup, separate public GeoJSON, bilingual map results and a monthly standalone Railway worker definition.
- HOW: Ran `python -m alembic current`, `python -m alembic upgrade head` and `python -m alembic check` against the authorized connection. For each checksum-verified country extract ran `python -m app.osm --country <ISO2> --extract <file> --full-extract --apply`. Replayed two countries to verify stable intake and exercised `python -m app.osm --download --country BZ`. Confirmed live Nominatim and bounded Overpass behavior, PostGIS distance and index usage, RLS and the ODbL download. See [test evidence](TEST_RESULTS.md) for counts and the observed service responses.
- WHY: Make local discovery useful without Google Cloud billing or a live retailer feed. Preserve the source and unknown status of every mapped place, with independently verified products and aid in their existing pipelines.
- Verification: `python -m ruff check app alembic tests` and `python -m pytest -q` passed with a disposable local PostgreSQL migration target and disabled live collection. `npm run api:types`, `npm run typecheck` and `npm run build` passed. Chromium checked the two language layouts on port 8081.
- Handoff: The [OpenStreetMap runbook](OPENSTREETMAP.md) names the config, commands, licensing, data limitations and the path to activate the monthly service. The current [local preview](http://localhost:8081/?lang=en) uses port 8302 for the live geography API.

### 2026-11-28T17:07:02-05:00 — Codex — Firecrawl collector diagnosis

- Status: DONE. Read-only diagnosis from main at 58ec865. No spec deviations.
- WHAT: Checked the effective collector settings, requested an offline plan, and inspected live source and run counts.
- HOW: The local environment resolves to demo and has ingestion enabled. It defines `FIRECRAWLER_API_KEY` while the collector reads `FIRECRAWL_API_KEY`. The default `python -m app.ingestion.run --dry-run` returned `blocked`. With only `DATASET_SCOPE=live` set in the diagnostic process, the command returned `no_eligible_sources` with zero pages and zero credits. `python -m app.ingestion.run --history` returned an empty run list. Supabase has seven OpenStreetMap sources and zero reviewed Firecrawl sources.
- WHY: The collector needs a live operator process, a correctly named Firecrawl key and a reviewed, enabled retailer source. The diagnosis used no Firecrawl requests or catalogue writes. See [live operations](LIVE_OPERATIONS.md) for the first authorized source and network dry-run.

### 2026-11-28T17:10:26-05:00 — Codex — Restart local API

- Status: DONE. Replaced the CicloLocal API process on port 8302 with the existing live preview settings. Verified readiness, the browser origin preflight and a live recommendation response from the port 8081 origin. No spec deviations.

### 2026-11-28T17:15:32-05:00 — Codex — Firecrawl key retest

- Status: DONE for diagnosis. Live retailer acquisition still requires a reviewed source. No spec deviations.
- WHAT: Rechecked the corrected `FIRECRAWL_API_KEY`. The configured key authenticated successfully and the account has available credits.
- HOW: Called the official read-only Firecrawl credit-usage endpoint. Repeated the collector offline dry run with `DATASET_SCOPE=live`, which returned `no_eligible_sources` and zero pages. Supabase has zero Firecrawl source records and zero collector runs. The two existing collector tests passed against a local fixture using `python -m pytest -q tests/test_live_catalogue.py -k 'collector or firecrawl'`.
- WHY: Live intake needs an exact retailer page with documented reuse permission and an enabled source review. No live scrape or catalogue write was performed. See [source setup](LIVE_OPERATIONS.md).

### 2026-11-28T17:37:31-05:00 — Codex — Prototype Firecrawl collection

- Status: IN PROGRESS. Started on main at 58ec865. Preserve the existing Git ignore, editor settings, and diagnostic log edits.
- WHAT: Add prototype discovery and bounded public collection for all seven countries, with a separate catalogue preview, review flags, durable jobs, and held NGO leads. Preserve the reviewed production collector.
- HOW: Reuse Firecrawl structured extraction and the scoped catalogue writer. Track discovered pages, source access evidence, commercial reuse status, credit usage and outcomes. Keep prototype rows under a separate preview scope. Verify site policy and access before scraping. Exercise discovery, Supabase migration, hosted reads and the consumer UI.
- WHY: Start from zero candidate retailer pages while protecting source rights, licensed OpenStreetMap data, and production publication. See DEV-013.

#### Migration, first acquisition and verification

- Status: PARTIAL for hosted scheduling and wider approved evidence coverage. The prototype collector, migration, live imports and local consumer proof are complete. See DEV-013.
- WHAT: Applied and verified 0007 in Supabase. Ran 11 funded discovery searches in the seven supported countries, retained eight candidate sources and collected two factual Costa Rican products with 16 variants and price and orderability observations. The verified commercial catalogue and community directory remain isolated.
- HOW: Used Firecrawl Search and bounded Scrape, public policy checks, a shared SQL credit lease, a private page queue and the existing normalized catalogue writer. The first run exposed an HTTPX response closing error in origin checks. Fixed it and resumed from saved results. Added extraction for explicit Shopify variant prices. Of four Firecrawl-fetched pages, two yielded products and two lacked structured programme evidence. Verified the audit counted 26 reported and 30 reserved credits in the configured cap.
- WHY: Let the prototype demonstrate current real source-attributed offers while commercial publication and verified assistance keep their prior evidence requirements. Product guidance uses the prototype data only for sourced catalogue examples. The separate OpenStreetMap layer still supplies geography.
- Validation: Ran Alembic upgrade, current and check, Ruff, all 72 backend tests, API type generation, workspace typecheck and production builds. Verified English and Spanish browser layouts, the actual FastAPI guide and recommendation responses, and production isolation against Supabase. Reproduction commands and exact counts are in [test evidence](TEST_RESULTS.md).
- Handoff: The [prototype app](http://localhost:8081/?lang=en) uses API port 8303. The [runbook](PROTOTYPE_INGESTION.md) documents source discovery, operator jobs and configuration. Railway credentials and service linkage are unavailable. The code includes separate cron definitions. Further country coverage depends on additional eligible sources and the configured credit cap. The current assistant uses deterministic built-in guidance because no remote model provider is configured.

### 2026-11-28T19:01:20-05:00 — Codex — Canonical catalogue and Spur architecture alignment

- Status: IN PROGRESS. Starting from main at 37c4e0e. Existing edits to Git ignore and the IDE settings are outside this task.
- WHAT: Trace and reconcile the repeated Foemi results, add canonical product and offer grouping, and wire Spur into a structured, audited catalogue processing job.
- HOW: Perform a hosted dry-run inventory and trace the database, API and UI. Preserve physical rows and price history. Add transactional product and variant membership and durable AI decisions. Test the configured provider against its documented OpenAI-compatible interface. Exercise grouped paging, recommendations, real catalogue guidance, commercial scope and saved-plan compatibility.
- WHY: One product can have several legitimate packs and retailer offers. Semantic matching must use protected source facts, validate model output and decline conflicting evidence. See DEV-014.

#### 2026-11-28T19:17:00-05:00 — Migration and hosted reconciliation milestone

- WHAT: Applied canonical membership and private decision tables in 0008. Rechecked one Foemi product page through Firecrawl. Preserved the original two products and 16 variants and listings.
- HOW: The SQLite and PostgreSQL migration rehearsals passed. Supabase `alembic upgrade head` and `alembic check` succeeded. The three new tables have RLS and no anonymous SELECT. The exact-page price refresh completed after the offline plan with one request, one reported credit and two reserved credits. It appended 13 dated price observations to the existing kit offers.
- WHY: Grouping retains meaningful packs and a complete price record while keeping the existing flat API available. Spur authenticated the model registry. Bounded completion requests timed out, so the real semantic queue retains explicit pending work.

#### 2026-11-28T19:37:07-05:00 — Implementation and verification handoff

- Status PARTIAL. Canonical grouping, scoped migration, measured Firecrawl work, consumer retrieval and private semantic processing are implemented. Spur completion and hosted scheduling remain blocked. See DEV-014 and DEV-015.
- **WHAT** The local consumer app renders one card per canonical product with genuine variants, offers and price history. The guide retrieves the same catalogue and active programme directory. The separate Spur job records structured product analysis, source and matching proposals and guarded membership decisions.
- **HOW** Verified Supabase remains on 0008 with two preview products, 16 variants, 16 offers, 29 price observations and 16 availability observations. Zero Foemi memberships were needed. Firecrawl advanced two Honduras retailer leads, checked one Honduras assistance lead and queued one Costa Rican material source. The authorization and evidence checks yielded zero additional product or active assistance publications. Verified five attributed OSM pharmacy locations within 5 km of Liberia and a suppressed live market release.
- **WHY** A price refresh can add evidence without re-creating offers. Exact product and source constraints protect the catalogue during a provider outage. The worker leaves its real work pending until the configured provider returns structured results. Source and placement checks protect the boundary between published offers and local inventory.
- **Validation** Ruff, 76 backend tests, SQLite and PostgreSQL migration rehearsals, workspace typecheck, Expo and Next.js builds, and 18 browser regression checks passed. Restored the Supabase-backed local preview at `http://localhost:8081/?lang=en`. See [test results](TEST_RESULTS.md) and [Foemi audit](FOEMI_RECONCILIATION.md).
- **Resume** Obtain a successful structured Spur completion through the documented operator settings, inspect a capped dry run, then retry the pending queue. Railway credentials and project linkage were unavailable. Link and verify the separate scheduled jobs before claiming deployment. Keep additional retailer, assistance and material leads in review until source facts qualify. See [handoff](HANDOFF.md).

### 2026-11-28T20:20:29-05:00 — Codex — Bulk local catalogue population

- Status IN PROGRESS on main at 874c06f. Preserve unrelated editor and Git ignore edits.
- **WHAT** Add one local command for regional retailer and community discovery, collection and semantic review. Run an initial paid batch and expand within the configured balance and daily cap.
- **HOW** Reuse the preview scope, Firecrawl client, durable collection queue, leases and exact-page policy checks. Recover usable catalogue URLs, classify rejection reasons and accept independently attributable offers in structured catalogue lists. Verify provider usage, stored results, API projection and the browser.
- **WHY** The operator asked for usable real sample coverage and one command. Preserve retail evidence and policy boundaries. Current Supabase revision 0008 has 16 Costa Rican offers. Firecrawl reports 984 remaining credits, and the local daily cap has 12 unreserved credits. Guatemala's prior audit stored only the aggregate rejection reason.

#### 2026-11-28T20:30:55-05:00 — Collection and parser corrections

- **WHAT** Three local runs reserved 12 credits and used nine, reaching the existing daily cap. The final run persisted the Cíclica cup and its six listed variants.
- **HOW** The first scrape exposed missing prices in the parser for a publisher ProductGroup. The source provided explicit prices, currency, variant identifiers and availability in its structured metadata. A rolled-back SQL reproduction identified a uniqueness constraint conflict from writing two availability observations at the same instant. The revised parser and persistence path recorded one observation per offer and timestamp.
- **WHY** Reuse the publisher's facts and existing uniqueness checks. Keep variant identities stable and preserve prior Foemi observations. The query scheduler leaves untried search phrases for subsequent runs.

#### Completion and handoff

- Status PARTIAL for regional coverage and Spur inference. No new migration was needed. Supabase remains at 0008 and Alembic found no schema drift.
- **Verified results** Three products, 22 retailer offers and variants, 35 price observations, 22 availability observations and zero programme records. Foemi and Cíclica have actual offers, all in Costa Rica. The three budgeted attempts made three discovery queries and three scrapes. They found zero new retailer or NGO leads, reconciled zero duplicate records, and left 17 semantic decisions pending. Firecrawl confirmed 975 account credits remaining. The local daily reservation cap has zero credits left.
- **Validation** The grouped FastAPI query returned three cards with 13, six and three variants. The English 390 px Chromium check verified one Cíclica card, six choices and the source link. Ruff and all 79 backend tests passed. Run results and remaining gaps are recorded in [test evidence](TEST_RESULTS.md) and DEV-016.
- **Resume** Run `python -m app.ingestion.populate` from `backend` once the configured daily allowance is available again. Keep collection separate from Railway scheduling and use the existing authorization rules.

### 2026-11-28T20:52:38-05:00 — Codex — Direct retailer catalogue collection

- Status IN PROGRESS on main at 9704235. Preserve the unrelated editor and ignore changes.
- **WHAT** Review existing staged sources and locate retailer category pages and assistance programmes across seven countries. Extract factual observed offers into a transferable manifest and import qualifying rows to Supabase preview.
- **HOW** Use public research and eligible publisher catalogues within the authorized credit budget. Review country, product, price, pack, availability and collection evidence. Reuse the normalized catalogue writer and route projections. Validate the dataset, make the live import and verify grouped API and browser results.
- **WHY** The hackathon requires real catalogue coverage. Direct reviewed data collection can progress independently of scheduled discovery and Spur. See DEV-017.

#### 2026-11-28T21:07:05-05:00 — Reviewed dataset and transactional dry run

- **WHAT** Assembled and validated 330 priced offers from 11 storefronts in six countries and six documented programme references. Removed accessories and the alternate link to the Foemi kit already in Supabase.
- **HOW** Used publisher category evidence and exact product pages, local currency proof, documented pack dimensions and GTIN matches. Reviewed rights and coverage before normalizing prices and availability. The Supabase import dry run validated 330 offer observations and six programme references across 17 source records and rolled back. Applied and checked schema 0009, which permits manually reviewed preview sources without adding tables.
- **WHY** Batch the source evidence rapidly while using the existing price and availability history, product identities, grouped API and verified programme boundary. Better Me Belize listed prices and restricted public reuse, so it was excluded. Firecrawl credits consumed so far are zero.

#### 2026-11-28T21:22:00-05:00 — Visible prototype and final verification

- Status PARTIAL against the collection targets. The user can browse the retained catalogue now. More reviewed sources or permission for larger catalogues are needed to reach the targets. See DEV-017.
- **WHAT** Added 77 eligible offers, six documented programme references and one published shop location. The visible prototype has 59 distinct products, 94 variants, 99 offers, 112 dated prices and ten retailers across six countries. The baseline had 22 offers and two retailers. Belize remains uncovered.
- **HOW** Applied 0009, validated and imported the reviewed evidence, then replayed the final 77-offer manifest with zero new price observations and one new shop location. Source facts were normalized from public category markup and product observations. Grouped SQL and FastAPI checks preserved genuine offers under unique product cards. Chromium verified Nicaragua at phone width with a publisher link.
- **Correction** A first import included six Walmart Centroamérica storefronts and Titan. An independent terms search found restrictions beyond the initial preflight. Applied reversible source holds to the seven affected storefronts and removed their 280 offers from the replayable dataset and API. Private historical records remain held.
- **WHY** The reviewed manifest favors traceable observations and usable storefronts under the existing source and publication controls. This pass used zero Firecrawl credits and made zero Spur calls.
- **Validation** Ruff and 79 tests passed, including SQLite and PostgreSQL migration rehearsal. See [source evidence](CATALOGUE_SOURCES.md), [test evidence](TEST_RESULTS.md) and the [reviewed manifest](../data/catalogue/2026-11-28-preview.json).

### 2026-11-28T21:30:23-05:00 — Codex — External research archive import

- Status IN PROGRESS on main at ba15868. Preserve unrelated local edits.
- **WHAT** Review the supplied research CSVs, reconcile them with the existing Supabase prototype, import eligible offers and unconfirmed programme evidence, and retain held records in private review.
- **HOW** Apply known source restrictions and direct terms checks. Require exact documented product, package and variant evidence before linking. Preserve unknown price dates, newer observations, the original research identifiers and the existing commercial and demo boundaries. Dry-run, commit twice and compare the API and browser results.
- **WHY** Reuse the verified catalogue writer and existing staging tables to get research evidence into the app without Firecrawl or Spur.

#### 2026-11-28 — Eligibility and dry run

- **WHAT** Read all 188 CSV rows and reviewed the archive's collection notes. The dry run projected 16 additional offers and 12 pending programme records, with the original 59 products and 99 visible offers as the baseline.
- **HOW** Bound the row decisions to the archive checksum, reused the prototype catalogue writer, and retained the full archive row dispositions in the private import audit. Specific source and offer checks are in the [import notes](RESEARCH_IMPORT.md).
- **WHY** The entire archive has blank price observation dates. Exact matches reuse the existing records. Reuse restrictions, ambiguous amounts, and unverified coverage keep the other rows in review.

#### 2026-11-28 — Import applied and verified

- Status DONE. Spec deviations for this import: None.
- **WHAT** The prototype now serves 75 unique products and 115 offers, up from 59 and 99. Added 16 undated observations and 12 private pending programme leads. Matched 11 research offers to existing listings, including two held conflicts, and matched four programmes. Updated zero existing records. The audit retains 109 offers for review.
- **HOW** The final dry run rolled back. The two following apply commands used the same archive checksum. The second insert pass added zero duplicate offers, observations, programmes or audit batches. Verified all seven country-filtered responses and one grouped offer in the browser. Commands, source decisions and per-country coverage are in the [research import notes](RESEARCH_IMPORT.md).
- **WHY** All price dates and physical stock remain unknown where the research supplied no observation. Prototype source controls exclude the held data. The configured Supabase database was already at revision 0009 and Alembic detected no pending changes. This task consumed zero Firecrawl credits and made zero Spur calls.
- **Tests** Ruff passed. Pytest passed 80 tests including the new replay regression and migration rehearsal. FastAPI and Chromium checks passed. See [test evidence](TEST_RESULTS.md).

### 2026-11-28T22:28:02-05:00 — Codex — Local English dashboard connection

- Status IN PROGRESS on main at 1aa0ba6. Existing edits to .gitignore and .vscode/settings.json are unrelated.
- **WHAT** Diagnose and restore the dashboard at localhost:3000. Chromium traced the error to a blocked session POST to port 8201, the isolated API configured for the site on port 3201.
- **HOW** Keep the existing session and commercial qualification rules. Rebuild the local site with the configured Supabase-backed API on port 8303 and add the dashboard origin to that API's local CORS allowlist. Verify business session, overview and consumer prototype connectivity.
- **WHY** The public API URL is embedded at build time and the backend requires exact allowed origins.

#### 2026-11-28 — Dashboard restored

- Status DONE. Spec deviations for this fix: None.
- **WHAT** Rebuilt the local static dashboard for a separate Supabase-backed business API on port 8304. That process permits the exact port 3000 browser origins.
- **HOW** The separate local process keeps port 8303 available to the consumer preview. Configured public URLs in the ignored web environment file and ran `npm run build -w @ciclolocal/web`. Chromium verified a 201 session and 200 overview, then switched from Costa Rica to Guatemala with no failed API requests. The consumer API still returned the imported Merula offer.
- **WHY** The isolated fixture has its own origin. The live analytics endpoint counts commercially reviewed data and returned limited supply coverage for both country checks. Consumer research offers remain in the prototype catalogue.
- Restart instructions are in the [handoff](HANDOFF.md). Application code and schema did not change.

### 2026-11-28T23:47:43-05:00 — Codex — Local restore point and GitHub

- Status IN PROGRESS on main at 3a028e4. The checkout has no Git remote.
- **WHAT** Save the project history, uncommitted editor configuration, local environment settings, available project reference PDFs and research inputs, and the configured Supabase application schema.
- **HOW** Use a private local backup directory outside the checkout. Verify the portable PostgreSQL archive and Git bundle, and record the restore steps and scope. Keep local configuration, project PDFs and database contents out of GitHub.
- **WHY** Provide a recoverable point before follow-up edits and push the tracked project only to the confirmed GitHub destination.

#### 2026-11-28 — Restore snapshot verified

- **WHAT** Saved the Supabase `public` application schema at Alembic 0009, the reference PDF and its two identical downloaded copies, the source archives, local settings and a patch for the two unrelated working-tree edits.
- **HOW** Downloaded the PostgreSQL 17.12 client tools from EDB and verified the supplied SHA-256. Exported a repeatable-read snapshot with `pg_dump --format=custom --schema=public`. Parsed the archive with `pg_restore --list` and decoded all data, matching 26 table counts and 43,462 rows against the same snapshot. No target database was modified.
- **WHY** The portable archive and Git restore tag preserve the application at a known revision. The local backup directory holds the dump, private configuration, restore instructions and the checksum manifest. The database export covers the application's public schema. Supabase-managed auth, storage and vault are outside that export.
- Status DONE for backup. GitHub push awaits the remote repository destination. No specification deviation.

#### 2026-11-28 — Private GitHub publication

- Added the checkout to GitHub Desktop and published the committed project to the signed-in account as the private `Kdubs` repository. Verified that Desktop configured `origin` and that the remote-tracking `main` points to the restore-point commit.
- The restore point and reference files remain in the private local backup directory. The two pre-existing workspace edits remain uncommitted and were saved in the patch.

### 2026-11-29T00:04:08-05:00 — Codex — Verify architecture with configured Spur GLM

- Status IN PROGRESS on main at 4d71098 after the verified restore point. Preserve the local editor and ignore-file edits.
- **WHAT** Recheck Foemi grouping and the current database, then exercise the existing semantic worker with the configured GLM model. Inspect queue eligibility before sending any catalogue facts.
- **HOW** Use existing grouped product and ingestion services, bounded model requests with no Firecrawl recollection, read-only schema and catalogue checks, and focused tests. Verify proposed memberships in dry-run before applying any.
- **WHY** The GLM connectivity test succeeded with the new timeout. The actual semantic contract and source gates need their own verification.

#### 2026-11-29 — Foemi and Spur follow-up verified

- Status PARTIAL, see DEV-015 for live structured acceptance and hosting. The Foemi grouped consumer result and semantic source eligibility corrections passed.
- **WHAT** Rechecked 75 visible products, 115 offers and ten retailers before and after the worker checks. Foemi's kit is one canonical product with 13 valid variants, 13 offers and 26 price observations. The original repeated cards were the former flat per-offer rendering. No product or variant memberships changed.
- **HOW** Source eligibility now gates each run's product and variant evidence. Held or superseded evidence stays in the audit. Previous-model provider failures can retry without reopening conflict reviews. Added `--stage` to bound a product or match check, and support for the provider's JSON-object response mode under the existing configuration. The approved processing run persisted 72 new product tasks and 110 match tasks. Its one attempted real product remained pending. A real match ran as a dry run and returned invalid or unsupported structured output. A separate synthetic comparison returned a validated same-variant result.
- **WHY** A short successful GLM response establishes connectivity. A real catalogue decision still requires valid structured output and matching evidence. The root AI configuration was retained. No data correction was needed for the Foemi kit. Alembic remained at 0009 with no drift and no migration ran. The Belize discovery command planned one query offline and used zero Firecrawl credits.
- **Verification** Ruff and 81 backend tests passed, including the isolated database migration fixtures and source-gate regression. The Foemi Chromium regression passed. FastAPI verified all seven country-filtered grouped payloads and returned real catalogue recommendations through the guide's deterministic fallback. See [test evidence](TEST_RESULTS.md).

### 2026-11-29T00:34:43-05:00 — Codex — Market intelligence completion

- Status IN PROGRESS on main at 5eb6a94. Preserve the existing uncommitted editor and ignore changes.
- **WHAT** Extend the existing business workspace with comparable price history, retailer assortment, released budget summaries, geographic evidence, export, richer reports and analyst answers.
- **HOW** Reuse the current market contracts, published catalogue queries, saved report authorization, and consented demand release service. Keep existing bilingual visual styling and add the required work views. Run backend, frontend and browser tests.
- **WHY** The base dashboard already has filtered demand releases and opportunities. The missing comparisons require normalized catalogue identity and actual dated observations. Privacy thresholds and prototype publication rules govern every view and export.

#### 2026-11-29 — Business evidence and dashboard views implemented

- **WHAT** Added published variant price history and comparisons, retailer assortment, median released budget bands, locality coverage, verified programme evidence, opportunity actions, report types and CSV export. Existing consent and release rules remain in force.
- **HOW** FastAPI derives every metric from typed, filtered evidence. Historical prices come from eligible offers and preserve currency, pack configuration and source references. The dashboard adds pricing, geography and AI analyst views in English and Spanish. CSV export shares the existing business session or saved-report recovery checks.
- **WHY** Retail price, local availability, mapped shops and consented demand have different evidence requirements. Separate fields and source gates let businesses investigate a possible gap while preserving those distinctions.

#### 2026-11-29 — Market intelligence verification

- Status DONE for the local fictional workflow and dashboard implementation. Live supply approval, verified programmes, live demand and a successful external AI selection remain open. See DEV-018.
- **WHAT** Verified the fictional pricing comparison, dated price history, map measures, country/category/date filtering, report recovery, private CSV export and consumer consent. The new demo uses a separate SQLite fixture. The live overview still excludes consumer prototype listings.
- **HOW** Used ten fictional consumer sessions and repeated the same consent submissions to confirm ten stored events. For the demonstration only, assigned those events to July 2025, verified the dashboard withheld the cohort before release, sealed the closed month, verified ten published requests and saved the resulting opportunity report. No live demand was created.
- **WHY** This preserves the evidence chain from consent through release, analysis and recovery. The verified local Supabase view reports separate OSM geography and retains existing commercial catalogue gates.
- **Tests** Ruff, 82 backend tests, frontend typechecks and builds, and three targeted Playwright tests passed. Pricing and map screens had no axe violations at phone and desktop sizes. Real Spur requests returned reviewed fallback answers with two sources. The stubbed provider test verified accepted and rejected evidence selection. Supabase remains at 0009 with no schema drift and no migration ran. [Detailed results](TEST_RESULTS.md)

### 2026-11-29T01:39:12-05:00 — Codex — Public app explainer

- Status IN PROGRESS on main at 6229c19.
- **WHAT** Explain the consumer app on the existing bilingual homepage.
- **HOW** Expand the existing “How it works” section with the practical search, comparison and access-plan steps plus a link to try the app. Use the existing navigation and design tokens.
- **WHY** Give visitors a short path from understanding the app to using it, with coverage described for the active catalogue mode. Verify both languages and phone and desktop layouts.

- Status DONE. Reused the existing home navigation anchor and added a direct app link after the three steps. Source and coverage wording now reflects the active website mode. Both Next.js builds passed. Chromium verified navigation, both language versions, the expected consumer app links and no horizontal overflow at 390 and 1360 px. Axe reported zero violations in the section and the Impeccable detector returned no findings. Specification deviations: None.

### 2026-11-29T01:48:35-05:00 — Codex — Live dashboard and assistant audit

- Status IN PROGRESS on main at b2e022d.
- **WHAT** Diagnose the assistant's delayed response and explain empty live demand and product readings. Audit the current public pages and market workspace.
- **HOW** Compare browser and API behavior in both modes, check Supabase publication counts, and make the reviewed answer independent of Spur timing. Preserve scope protections. Verify status messages, price-question direction and filtering.
- **WHY** The local live endpoint returned HTTP 200 with no released demand or approved product listings. Its mapped shops are a separate evidence layer. The assistant was waiting for optional model context before displaying a valid answer.

- Status DONE for diagnosis, remediation and local audit. The reviewed answer now arrives independently of optional AI. The live selection returns its evidence limitation promptly and bypasses Spur. Highest-price queries now use the highest eligible observed offer. No publication changes or database migration. Specification deviations: None. See the [site audit](SITE_AUDIT.md) and [test results](TEST_RESULTS.md).

### 2026-11-29T02:25:27-05:00 — Codex — Populate regional market research

- Status IN PROGRESS on main at 9662256. Preserve existing editor and ignore-file edits.
- **WHAT** Diagnose the seven country dashboards, collect approved external evidence and expose it independently of the existing supply and demand streams.
- **HOW** Use official downloadable statistics, review primary-source facts and reuse current publication controls. Stage dated research snapshots with units, links and limitations. Rehearse and verify schema changes, import transactionally, and test all seven countries and the analyst.
- **WHY** Supabase has 115 visible consumer prototype offers in six countries, zero approved business listings, 18 pending programme leads and zero released live demand rows. The business dashboard needs a separate source-attributed research stream, including when retailer or demand evidence is absent.

#### 2026-11-29T02:39:15-05:00 — Import and publication milestone

- **WHAT** Collected and verified 275 published observations and leads. Applied additive migration 0010 to the configured Supabase project.
- **HOW** Validated three JSON snapshots, applied them and replayed them with 239, 27 and 9 unchanged records. Checked revision, schema drift, index, row-level security and anon/authenticated grants. Retried an intermittent Supabase DNS resolution failure using the currently resolved pooler address without editing credentials.
- **WHY** Each country can now display attributed published research independently of the empty live offer and demand streams. Due to source conditions, bilateral trade and Belize district counts use an explicitly enabled noncommercial prototype flag. See DEV-019.

#### 2026-11-29 — Research dashboard and verification

- Status DONE for the researched country dashboard and Supabase import. PARTIAL against the broader evidence targets. See DEV-019 for current prices, business publication, geographic gaps and source limitations.
- **WHAT** Added the business API 1.10.0 research and citations fields, bilingual research and procurement views, a district chart and topic-aware sourced summaries. Verified and imported two further historical Costa Rican institutional price lines, bringing the total to 277. The reviewer replay added zero duplicates.
- **HOW** The authenticated overview queries country research separately from approved product observations and released demand. The assistant presents deterministic cited answers promptly and bounds optional provider selection. The live browser was tested on port 3000 with Supabase API 8306, and the isolated fictional browser on port 3202 with API 8421.
- **WHY** Published economic and procurement facts and unconfirmed distribution and supplier leads remain separate from claims about current prices, retail stock and consumer demand.
- **Tests** Ruff, 83 backend tests including PostgreSQL and SQLite migration coverage, typechecking, Next.js build, and four Playwright checks passed. Direct Spur responded in 14.1 seconds with a valid short research selection. The FastAPI path used the reviewed fallback, with the last deterministic response in 0.74 seconds. See [observed results](TEST_RESULTS.md) and [coverage](REGIONAL_MARKET_RESEARCH.md).

### 2026-11-29T03:22:02-05:00 — Codex — Hackathon demo readiness

- Status IN PROGRESS on main at 72341a5. Preserve existing editor and ignore-file changes.
- **WHAT** Verify and complete the consumer and business journeys, especially Spur inference and evidence visibility.
- **HOW** Probe the configured services and authorized data, exercise the existing frontends, make focused changes in the provider and market flows as evidence warrants, and record actual results and a rehearsal sequence. Run the backend suite, typechecking, relevant builds and browser checks.
- **WHY** The prior release had independent published research, but app-level Spur attempts fell back and business catalogue eligibility was limited. The readiness verdict requires live evidence from the running frontends.

#### 2026-11-29T03:30:02-05:00 — Audit and implementation milestone

- **WHAT** Reproduced the provider fallbacks and the short live date default. Supabase revision 0010 held 395 staged offers and 277 research records. All 115 eligible preview offers were consumer-only. The baseline APIs on 8303 and 8306 returned grounded results or cited research when Spur failed.
- **HOW** Added a bounded, source-linked guide step after retrieval, compact business AI prompts and response correlation. Date defaults now use the Costa Rica reporting calendar. The noncommercial workspace has a visible Research preview badge. Source permissions, supply limits and deterministic answers remain enforced.
- **WHY** Browser and provider evidence must be testable without weakening catalogue or demand boundaries. The changes are additive under API 1.11.0.

#### 2026-11-29T03:36:51-05:00 — Readiness verification and handoff

- Status PARTIAL. App demo ready with fallback. Strict live AI, public hosting and physical-phone checks remain blocked. See DEV-020 and DEV-001.
- **WHAT** Built and verified real consumer search, source-linked grouped offers, plan refresh, independent research in all seven business country views, a business report refresh, and a separate fictional demand and pricing scenario.
- **HOW** Ruff, 84 backend tests, workspace typecheck and builds, and seven browser tests with fallback allowed passed. Two strict real browser attempts still returned fallback. The direct configured Spur model completed both the minimal token and one evidence choice with the larger bounded budget. Correlation IDs and latency are in [readiness evidence](DEMO_READINESS.md). The [rehearsal script](DEMO_SCRIPT.md) separates live, reviewed and fictional evidence.
- **WHY** A real but intermittent provider response should not stall the primary workflows. Keep provider calls bounded. Rerun strict live AI only when provider inference stabilizes. Use authorized hosting projects and verify the two saved workflows on an off-network physical phone before claiming deployment.

### 2026-11-29T04:10:29-05:00 — Codex — Complete the fictional regional demonstration

- Status IN PROGRESS on main at fb838d1.
- **WHAT** Populate the fictional business workspace across seven countries and connect its analyst to the configured provider.
- **HOW** Extend the scoped market fixtures and existing views, preserve the original sourcing workflow and saved records, and verify country switching, AI grounding, report scope, and live isolation through API and browser checks.
- **WHY** The presentation should show what a populated dashboard can do with entirely fictional evidence while the separately running real workspace retains its actual coverage.

#### 2026-11-29T04:20:18-05:00 — Regional demo running and verified

- Status DONE. Specification deviations None.
- **WHAT** Added regional fictional demand, comparable retail and history, geography, economic and trade figures, community pickup, procurement and material quotes. Tested the analyst with the currently configured provider on the fictional API.
- **HOW** API 1.12.0 generates sample evidence only when `MARKET_REGIONAL_DEMO=true` in demo scope. Served the independent build on port 3202 with API 8421 using the existing demo SQLite database. Kept the original Costa Rica sourcing and pricing fixtures and their saved records.
- **WHY** Country switching, reports and the analyst can exercise the full presentation without adding sample records to the live workspace.
- **Verification** All 85 backend tests passed, including isolated PostgreSQL migration coverage. Workspace typecheck and dedicated Next.js build passed. Chromium verified the seven country overviews, section data, report recovery, Spanish at 390 px and accepted live pricing and research selections. Existing pricing, map and reporting browser tests passed after preserving the original pricing comparison as the default. [Observed results](TEST_RESULTS.md)

### 2026-11-29T04:26:45-05:00 — Codex — Refine market analyst answers

- Status IN PROGRESS on main at cf4f28a.
- **WHAT** Improve the market analyst takeaway, evidence citations and follow-up for the Panama fictional scenario and equivalent live questions.
- **HOW** Use the existing publishable aggregates and offer evidence for each question topic, add concise category evidence, and verify fallback and provider behavior.
- **WHY** The reviewed demand answer listed requests alongside stock observations that could not substantiate the demand figures.

#### 2026-11-29T04:31:56-05:00 — Analyst refinement verified

- Status DONE. Specification deviations None.
- **WHAT** The Panama demand answer leads with 522 of 1,530 sample requests for menstrual cups, notes 315 requests above budget and suggests comparing pack and delivery costs in David, where the cited category had 54 above-budget requests.
- **HOW** API 1.13.0 returns released category aggregates for demand answers and limits offer citations to relevant questions. The optional AI observation appears separately. Rebuilt the fictional site on 3202 and restarted its isolated API on 8421.
- **WHY** The same evidence and next action remain readable with the provider online or unavailable.
- **Verification** 86 backend tests, workspace typecheck, dedicated Next.js build, both existing analyst browser regressions and the Panama live and fallback browser checks passed. Axe reported no violations in the analyst at 390 and 1360 px. [Observed results](TEST_RESULTS.md)

### 2026-11-29T04:54:39-05:00 — Codex — Market analyst skill and provider usage

- Status IN PROGRESS on `main` at `7aeec09`. Preserve existing ignore and editor settings changes.
- **WHAT** Replace selection-only AI assistance with a model-written business answer, add a reusable analyst skill, and verify a real provider request and its reported usage.
- **HOW** Load `SKILL.md` in FastAPI, send selected question intent and released evidence through the existing provider adapter, validate the returned draft, and display provider-reported usage in the existing market UI. Exercise API tests, typecheck, build and test the running demo.
- **WHY** The prior implementation selected a reviewed observation. The user wants the provider to write the answer and wants evidence that the endpoint received a completion.
- Specification deviation DEV-021.

#### 2026-11-29T04:59:24-05:00 — Live API milestone

- **WHAT** Replaced the secondary evidence selector with a model-written explanation and next action. The initial Panama completion returned HTTP 200 and `assisted` in 6.22 seconds. The provider reported `gpt-6.1-sol`, 492 input tokens and 158 output tokens, for 650 total. FastAPI request ID `17beb4f4-9dbc-485e-949d-25d3f0fbf3b3`.
- **HOW** FastAPI loads the repo's analyst skill, sends classified intent and preapproved facts, expands valid fact keys, and reports upstream usage. The first direct application request used the configured provider from the isolated fictional API on 8421. Focused market tests passed 9 of 9.
- **WHY** The model can communicate the evidence in its own words. FastAPI continues to own the published figures, scope and reviewed fallback. Tightened the prompt to favor a concise takeaway after the first completion repeated more evidence than the question needed.

#### 2026-11-29T05:01:23-05:00 — Skill and fictional browser handoff

- Status DONE for the isolated demo. Specification deviation DEV-021.
- **WHAT** The application loads `backend/app/market/skills/ciclolocal-market-analyst/SKILL.md`. On the rebuilt fictional web workspace 3202 and restarted API 8421, Chromium verified a different model-written answer after the reviewed preview, with provider usage and the threshold-qualified category table visible.
- **HOW** The final browser request completed in 8.28 seconds. Upstream reported `gpt-6.1-sol` and 725 total tokens. Skill validation, Ruff, 86 backend tests, API schema generation, workspace typecheck, Next.js build and both targeted browser regressions passed. [Commands, counts and correlation IDs](TEST_RESULTS.md)
- **WHY** The skill makes the analyst's evidence and writing instructions editable. The usage line gives the demo a provider-reported signal for each completion. A reviewed preview remains available before or without an accepted draft.
- Refresh `http://localhost:3202/en/business/`, choose Panama, and ask “Which products are most requested?” in **AI analyst**. The separate research server on 3000 and provider billing dashboard were outside this run. No database migration was required.

### 2026-11-29T05:11:48-05:00 — Codex — Clarify unsupported market questions

- Status IN PROGRESS on `main` at `c3c4272`. Existing ignore and editor settings changes remain outside this task.
- **WHAT** Fix the screenshot case where an unrecognized question produced a demand answer and the old badge appeared. Keep valid questions on the existing live completion path.
- **HOW** Add a bilingual clarification response before evidence retrieval, clear answers on question edits, rebuild both local web previews and restart their APIs with existing settings. Verify unrecognized and valid questions through FastAPI and Chromium. Run Ruff, API and browser checks, typecheck and builds.
- **WHY** The earlier classifier defaulted to demand. A retained answer could appear underneath edited input. The local research preview on 3000 still serves the previous badge and runs against API 1.11.0. Fresh port 3202 requests already serve the current badge and API 1.14.0.
- Specification deviations None. This fixes routing within DEV-021 and adds a response state to the API contract.

#### 2026-11-29T05:14:40-05:00 — Routing and local preview milestone

- **WHAT** Added localized `needs_clarification` responses. The browser clears a previous answer on question edits and exposes example prompts after clarification. The analyst skill limits follow-up actions to aggregates and public evidence.
- **HOW** FastAPI recognizes explicit demand wording alongside the other market topics. Unrecognized inputs return before overview retrieval and provider use. Regenerated the client contract, rebuilt both website exports and restarted the local APIs on 8316 and 8421. Both report 1.15.0. The database and data mode for each preview stay the same.
- **WHY** Each answer belongs to the submitted question. A question the classifier cannot route should not acquire unrelated demand evidence or incur model usage.

#### 2026-11-29T05:15:56-05:00 — Clarification and live answer verified

- Status DONE. Specification deviations None.
- **WHAT** Both local dashboards show clarification for unrecognized questions and offer examples. A valid Panama demand question still displays a model-written answer and provider usage. The local handoff covers the refreshed builds and APIs.
- **HOW** Unmocked Chromium verified both dashboard ports. The unsupported case triggered no assisted request. The valid demo request used 885 provider-reported tokens in 10.37 seconds. Ruff, skill validation, 87 backend tests, typecheck, both builds and five browser regressions passed. [Commands and results](TEST_RESULTS.md)
- **WHY** The clarification avoids misleading conclusions and wasted provider calls. Clear-on-edit keeps a previous answer from appearing under a different question.
- Hard-refresh an existing local business tab to load the updated export. Public hosting was outside this verification.

### 2026-11-29T11:28:52-05:00 — Codex — Backup and integrate Kdubs-main archive

- Status IN PROGRESS on `main` at `ad416a0`. The local ignore-file and editor settings edits existed before this task.
- **WHAT** Verify a private repository restore point before integrating `Kdubs-main.zip` from the desktop.
- **HOW** Use the full local copy and portable Git bundle under the user's Windows LocalAppData CicloLocal backup directory. Robocopy verified 44,825 files with zero comparison differences. SHA-256 matched ten critical files, including local settings and the Git index. `git fsck` and `git bundle verify` passed. Twelve inaccessible generated pytest directories were excluded and documented in `RESTORE.txt`.
- **WHY** The pre-integration copy retains the current history and uncommitted work. The archive advertises `4d71098` as its base. Compare its source bytes against that known ancestor before applying incoming edits, then run checks appropriate to the changed files.

#### 2026-11-29T11:29:00-05:00 — Three-way comparison and integration boundaries

- The archive matches 202 base source files. Of 27 incoming changes, 18 overlap with newer local edits, four are edits to otherwise unchanged files, and five are additions. All 224 base paths are present. Excluded 50,796 packaged local files, dependencies, Git internals and build artifacts, including the archive environment file.
- **WHAT** Preserve the current API, analyst skill, clarification, reports and research. Integrate the retailer map, question-level area selection, area seller discovery and same-origin demo host.
- **HOW** Reconcile changed source with the common ancestor and update generated contracts from FastAPI. Use approved live branches and separately labeled fictional map records. Retain the existing lookup and ingestion gates and document the optional hosting workflow under DEV-022.
- **WHY** The archive's publication and Google location persistence changes would widen access and violate existing location-source rules.

#### 2026-11-29T11:45:03-05:00 — Integration and regression milestone

- **WHAT** Integrated map geometry and branch popups, named-area assistant scope, the area-discovery CLI, Place ID review, and the optional combined demo host. The official Eco Shop contact page confirmed the address, which stays in the preview manifest. The archive contains no database export of the extra branches described in its logs.
- **HOW** Reused reviewed branches and the local gazetteer, re-exported API 1.16.0 and bundled the pinned map library. Retained the existing classifier, provider usage and publication controls. The full backend suite passed 88 tests. The isolated market API returned a real, accepted Panama answer with 740 provider-reported tokens in 7.39 seconds. The discovery plan and disabled Google review made no external requests.
- **WHY** The merged features can use supported source evidence without a database schema change. The first browser passes uncovered country-only questions changing the dashboard scope and a Leaflet animation callback after navigation. Restricted automatic scope changes to named areas and made map framing immediate. The final browser run will verify both corrections.

#### 2026-11-29T11:48:05-05:00 — Backup and archive handoff

- Status DONE for local integration. See DEV-022 for the optional hosting helper and source decisions.
- **WHAT** Applied incoming source changes against base `4d71098` while retaining the local analyst and research work. The archive SHA-256 was `fe8a8f9834c9ad65a23ecbeebe1150ef7a425cc30c75380811851b60ff43a2ed`. The source archive remains at its original desktop path.
- **HOW** Verified the restore copy and Git bundle under `%LOCALAPPDATA%/CicloLocal/Backups/Kdubs-pre-integration-20261129-112255-copy`. See its `RESTORE.txt` and bundle checksum. The environment files, `.gitignore` and `.vscode/settings.json` still match the restore copy byte for byte. Ruff, 88 backend tests, workspace typecheck, three web builds, the Expo export, six browser tests and the combined loopback smoke passed. [Commands and limitations](TEST_RESULTS.md)
- **WHY** The existing ports remain available with the merged API. The map needs an eligible branch source to show a live point. The archive's reported extra branches had no accompanying import artifact and were not assumed present.
- The local dashboards are on 3202 and 3000. Use the documented optional host commands to rehearse the combined exports again. Public hosting, live Google review and hosted catalogue imports were outside this run.

### 2026-11-29T11:56:21-05:00 — Codex — Railway fictional demo and repository rename

- Status IN PROGRESS on `main` at `7304f90`. Preserve the two pre-existing local settings edits. The user requested a new Railway project, fictional demo data and the GitHub repository name `Ciclolocal`.
- **WHAT** Prepare Railway builds for API, website and the consumer app. Use a separate managed PostgreSQL demo database and rename the existing GitHub repository in place.
- **HOW** Verify the Railway CLI session and the GitHub repository owner's permissions, reuse the containerized API and static workspace exports, and apply migrations and fictional seed only to the new demo database. Verify build outputs and the exact hosted URLs after deployment.
- **WHY** Separate services preserve the independently hosted experiences. A new demo database keeps sample data and saved demo plans isolated. Railway account approval is pending. The GitHub connector can read the repository and lacks administrative permission.

#### 2026-11-29T11:57:00-05:00 — Hosted demo configuration

- **WHAT** Added Railway configuration for the demo API and the shared static frontend image. Railway authenticated account approval succeeded, and the `Ciclolocal` project was created. The GitHub connector reports read access without administration for the existing repository. Repository-owner GitHub authorization is pending.
- **HOW** Build from the monorepo root. The API checks demo scope before migration and fake-data seeding. Both frontend builds receive their own public API and app links, and expose a static `/health` endpoint. Use the project-specific PostgreSQL service through a Railway variable reference. No Supabase credential is part of these deployment variables.
- **WHY** The frontend builds remain independent and the hosted demo can preserve saved plans across deployments. See DEV-023 and the [Railway demo deployment instructions](../README.md#fictional-demo-on-railway).

#### Railway provisioning and GitHub rename

- **WHAT** Created the requested Railway project in the authorized workspace with private `Postgres` and `api`, `website`, and `consumer` services. Reserved a Railway HTTPS domain for each app service. GitHub renamed the existing repository to `mivvi6767/Ciclolocal` with its original repository ID, and local `origin` now uses the canonical URL.
- **HOW** Railway CLI used the owner's browser-authorized session. GitHub used the repository owner's authenticated authorization and verified the repository ID after the rename. The deployment files are being checked before uploading committed source.
- **WHY** Direct source uploads can deploy the current local release without publishing unrelated local commits or settings. The database service is dedicated to fictional application data.

#### Railway rollout and readiness recovery

- The initial uploads from `e2071c8` built all three images, and the PostgreSQL template started on private networking. Public `/ready` and recommendations returned 503 after the API started. Deployment metadata showed that Railway had skipped the legacy TOML-based pre-deploy settings for the new service.
- Current Railway supports these service settings through `serviceInstanceUpdate`. Inspect the live input type with `railway api describe ServiceInstanceUpdateInput`, then set the Dockerfile path, readiness probe and bounded, demo-only pre-deploy command. Validate the applied values on the service before retrying the same image source. [Railway configuration guidance](https://docs.railway.com/config-as-code)
- The user explicitly authorized the existing AI credential for this project's API service. It was configured through stdin as an API variable. No credential went into source or either frontend.

#### 2026-11-29T12:14:21-05:00 — Hosted fictional release verified

- Status DONE for the requested browser-verifiable Railway release and repository rename. See DEV-023. Physical-phone verification remains pending under DEV-001.
- **WHAT** The dedicated PostgreSQL service and all three app deployments reported `SUCCESS`. Railway logs confirmed the fictional seed after the guarded migration step. API 1.16.0 returned HTTP 200 readiness and populated fictional business evidence across all seven countries. GitHub confirmed `mivvi6767/Ciclolocal` and the local remote matches.
- **HOW** Updated private service settings through the Railway CLI GraphQL API, verified health paths and pre-deploy command, and reuploaded the reviewed `e2071c8` source with `railway up . --path-as-root --project PROJECT_ID --environment production --service SERVICE_ID --detach --json`. Chromium saved and recovered a consumer plan in a fresh mobile-size context, reopened a saved business report, and showed a real AI response with 763 tokens. Ruff and 88 backend tests passed. [Public endpoints and observed tests](TEST_RESULTS.md)
- **WHY** A working edge response alone could hide an unseeded database. The final run exercised actual database-backed workflows and preserved the user's separate live project.
- Use the [hosted demo script](DEMO_SCRIPT.md#hosted-fictional-demo) for rehearsal and the [Railway settings runbook](../README.md#fictional-demo-on-railway) for subsequent releases. The active API deployment is `ec0fc290-cde8-48d5-8ec1-3b2d5548313a`. This deployment used direct source uploads.

### 2026-11-29T12:24:39-05:00 — Codex — Custom domain and presentation app preview

- Status IN PROGRESS on `main` at `1157aba`. Preserve the existing ignore-file and editor edits.
- **WHAT** Attach `ciclolocal.xyz` to the Railway website and add a bilingual presentation page with the running consumer experience in a phone frame and two clearly labeled download placeholders.
- **HOW** Use the same deployed consumer export and existing fictional API. Add the preview routes and site navigation, then verify presentation layout, search, persistence and links in Chromium. Register only the website custom domain in Railway and add its exact origin to the API. Verify the domain after the DNS owner configures the required routing and ownership records.
- **WHY** The user wants to demonstrate the consumer experience from the website without publishing a native app. Separate hosted surfaces and existing demo storage support a working browser presentation. See DEV-024.

#### Domain setup and working preview milestone

- **WHAT** Registered `ciclolocal.xyz` on the Railway website, retrieved the apex routing and verification records, and sent them to the user for the registrar's DNS settings. Redeployed the API with the exact custom origin and verified a successful CORS preflight for it. Google Public DNS still returned status 3 during the initial check.
- **HOW** A shared app preview component powers `/en/app/` and `/app/`. The existing consumer build runs in an iframe and keeps its existing API and saved-plan controls. The site links to the preview. Both store buttons link to a clear in-page status. The user chose the phone with a short walkthrough layout.
- **WHY** The frame and walkthrough support a presentation without creating a second app flow or a native store listing. Local Chromium confirmed search and plan persistence inside the frame. The website build and Impeccable detector passed. Full layout and production checks are in progress.

#### 2026-11-29T12:38:59-05:00 — Preview deployed and verified

- Status DONE for the app preview and Railway-side domain setup. Custom domain activation remains BLOCKED on authoritative Porkbun records and Railway certificate validation. See DEV-024.
- **WHAT** Deployed committed preview source `d6f68c9` to Railway website deployment `fe56f328-d22a-4621-b7ec-d5a61146889a`, which reported `SUCCESS` after the `/health` check. Both public Railway preview routes rendered the existing fictional consumer app.
- **HOW** Uploaded a `git archive` of the commit from an ignored staging directory using `railway up . --path-as-root --project PROJECT_ID --environment production --service WEBSITE_SERVICE_ID --detach --json`. Both targeted Chromium tests passed locally and over Railway HTTPS. A separate iPhone 13-sized Chromium check opened the catalogue and product guide in the frame, found options within budget, saved a plan, and reopened it with its access key in a fresh context. See [test results](TEST_RESULTS.md). No physical phone was used.
- **WHY** The published website and standalone app can be rehearsed immediately using their Railway addresses. Once the registrar records are present, check `railway domain --service website --json status ciclolocal.xyz` and repeat the same route and browser checks on `https://ciclolocal.xyz`. DNS and certificate checks had not passed at handoff. [Exact setup steps](../README.md#custom-website-domain)
- Follow-up DNS checks with Google Public DNS and Porkbun's authoritative server confirmed the matching ownership TXT. The apex A/AAAA answers were still empty and Railway was validating ownership. The DNS owner received the remaining apex ALIAS instructions.

### 2026-11-29T13:02:20-05:00 — Codex — Soft pink frontend redesign

- Status IN PROGRESS. Started on `main` at `e1aa7ac`. Existing user edits add a local ignore rule and set the editor's Python environment-file preference. Both are safe configuration changes and will be preserved in the requested checkpoint.
- **WHAT** Verify a complete pre-redesign checkpoint, off-repository Git bundle and source archive, and baseline screenshots before changing frontend code. Then restyle the bilingual public site, consumer app, preview, business dashboard and partnerships page.
- **HOW** Create the requested backup branch, annotated tag and separate working branch. Use committed source for both backup files and exercise recovery from the bundle. Capture and test the original and pink frontends with isolated fictional local data. Centralize the rose and plum palette in the existing themes and retain controllers and shared API contracts.
- **WHY** The user requested a cohesive presentation identity with a recoverable starting point and an approval gate before any hosted release. Keep the public Railway demo and its database outside this redesign.
- Expected checks include frontend typecheck and export builds, backend regression, browser workflows, bilingual screenshots and responsive checks at 320, 375, 390, 768, 1024 and 1440 CSS pixels. Likely changes under `apps/web`, `apps/mobile`, `tests` and frontend documentation. Deviations from the application specification: None identified.

#### Restore point verified

- **WHAT** Captured the complete working frontend in `8444f0d1f59571cac85838082943a2a8a976e6ad` and created the requested backup branch and annotated tag. Redesign work will occur on `redesign/soft-pink`.
- **HOW** Ran `git bundle verify`, cloned the bundle independently, matched the commit hash, ran `git fsck --no-dangling` and compared all 103 archived source paths with the Git tree. Chromium captured 22 original desktop and narrow views, including the functional phone frame.
- **WHY** The original version is recoverable even if the redesign branch or local checkout is lost. Exact paths, hashes and recovery commands are in [FRONTEND_RESTORE_POINT.md](FRONTEND_RESTORE_POINT.md).

#### Frontend treatment and first integration run

- **WHAT** Added the shared rose and plum treatment, a working phone in the landing hero, responsive site navigation, a four-tab consumer dock, source disclosure in the guide, grouped business navigation and meaningful missing-metric disclosure. Kept product grouping and report calculations in their existing layers.
- **HOW** Used the existing web stylesheet and mobile token module. DM Sans and Playfair Display are self-hosted under their Open Font Licenses. The same-origin build runs on port 3213 and uses a new local fictional SQLite fixture. The public website preview, consumer app and API readiness URLs each returned HTTP 200.
- **WHY** Visual and UX changes stay in the frontends. The palette from the brief supplied the design reference. No pitch-deck file accompanied it. The local fixture supports safe regression and inquiry tests.
- Baseline Chromium run against the original regional preview returned 15 passed and 4 failed. The stale sourcing selectors assumed an always-open form, the market test expected an older regional fixture and the original preview had AI enabled for a no-key guide test. Both redesigned exports built and all 88 backend regression tests passed. The initial redesigned run returned 14 passed and 5 selector/URL assertion failures. The current tests follow the localized navigation and compare resolved URLs so the same-origin setup is covered.

#### 2026-11-29T13:24:26-05:00 — Local delivery verified

- Status DONE for the local review and verified restore point. The public Railway release is subject to the user's visual approval. Deviations from the application specification: None.
- **WHAT** Finished the bilingual landing, framed preview, consumer navigation and discovery, guide and partner form presentation, and market dashboard. The user confirmed the side-by-side mission and working phone. The reviewer scored all three requested fixes resolved. Calendar month spacing preserves gaps, dashboard navigation wraps at narrow widths, and the analyst input has associated, readable example text.
- **HOW** Used the isolated same-origin preview on port 3213. Both frontend exports and workspace typechecks passed. Ran the 19-test browser suite and all 88 backend regressions. Chromium also verified 52 visual/layout checks, a real model-written market response with 723 provider-reported tokens, and persistence of a synthetic inquiry on a separate loopback live-scope fixture. The inquiry endpoint returned its existing 503 for fictional scope. See [actual test results](TEST_RESULTS.md).
- **WHY** These checks exercise the existing data and AI boundaries without deploying code or changing either hosted database. The local screen comparison is `build/soft-pink/visual-review.html` with 22 before and 22 after images. The [local setup and deployment gate](../README.md#local-soft-pink-frontend-review) and [rollback commands](FRONTEND_RESTORE_POINT.md) are ready for handoff.
- Frontend and browser changes are in commit `337de3e`. Verified frontend-only rollback from this commit in a separate worktree and checked the source archive's CRC. Verified that all 44 captures were also copied beside the bundle. The redesigned app and site are available for local visual approval from port 3213.

### 2026-11-29T13:35:02-05:00 — Codex — Clarify catalogue browsing

- Status IN PROGRESS on `redesign/soft-pink` at `cfd7310`. The working tree was clean.
- **WHAT** Make the consumer catalogue's browsing purpose explicit in the tab label, page heading, and filter copy in both languages.
- **HOW** Edit the Expo catalogue and dock copy, update the existing browser checks and UI guide, rebuild the local Expo preview, and exercise the catalogue and its handoff to recommendations.
- **WHY** The two screens serve different jobs. The catalogue supports browsing and comparing offers. Home provides recommendations based on the consumer's preferences. Deviations from the application specification: None.
- Status DONE. The English dock now says **Browse** and the Spanish dock says **Catálogo**. `CatalogueView` uses browse and comparison copy with catalogue-specific filter labels. The local consumer export at port 3213 includes the update. The mobile typecheck, export, two workflow tests, and narrow bilingual keyboard and accessibility checks passed. [Verification](TEST_RESULTS.md)

### 2026-11-29T13:40:34-05:00 — Codex — Publish the approved pink frontend

- Status IN PROGRESS on `redesign/soft-pink` at `df32b7f`. The user approved the design visually and explicitly requested redeployment and a GitHub push. The working tree was clean.
- **WHAT** Publish the approved source to GitHub and update the existing Railway fictional `website` and `consumer` services.
- **HOW** Check Git ancestry, the outgoing commits and the current Railway targets. Fast-forward the default branch, upload a clean archive of the approved commit, then verify the public bilingual preview, catalogue browsing, a saved plan and the service health endpoints. Keep the frontend restore point available.
- **WHY** The user's approval lifts the frontend release gate. Separate demo services support a frontend-only rollout. Deviations from the application specification: None.

#### Push and source upload

- GitHub accepted the fast-forward `git push --porcelain origin df32b7f:refs/heads/main`. Checked the outgoing history for credential and generated-file patterns before pushing.
- Used `git archive` of release commit `df32b7f` for both `railway up . --path-as-root --project PROJECT_ID --environment production --service SERVICE --detach --json` uploads. The consumer deployment is `9f2593d3-89d1-4b0b-843b-d963918818d4` and the website deployment is `5cb88238-9955-46db-9c0a-ecd80f092d31`. The custom domain and both original static health endpoints returned 200 before upload.

#### 2026-11-29T13:43:37-05:00 — Public release verified

- Status DONE. Both Railway frontend deployments reported `SUCCESS`. The custom site and both Railway frontend health routes returned HTTP 200. The existing API deployment returned 200 at `/ready`.
- **WHAT** GitHub `main` contains the approved redesign. `https://ciclolocal.xyz` serves the pink interfaces and updated Browse tab in the fictional demo.
- **HOW** Hosted Chromium checked the new theme, embedded English and Spanish browsing, fictional market data, search, save and reload, and recovery in a fresh phone-size browser session. Updated the demo script and public handoff links to use the working custom domain. [Observed checks](TEST_RESULTS.md)
- **WHY** A successful deployment record alone does not verify the cross-origin consumer iframe or saved-plan workflow. The existing backend and tagged rollback point support safe frontend recovery. [Restore point](FRONTEND_RESTORE_POINT.md)
