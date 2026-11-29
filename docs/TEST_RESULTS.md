# Observed test results

Date: 2026-11-27, Toronto. Environment: Windows, Node.js 22.23.5, Python 3.13.18, PostgreSQL 17.12, Chromium via Playwright. Local test AI was disabled except for mock cases.

## Checks run

| Check | Command or method | Observed result |
| --- | --- | --- |
| PostgreSQL migration | From backend, `python -m alembic upgrade head`, then `python -m alembic check` | Applied revision 0001 and reported no new upgrade operations. |
| Fictional fixture seed | From backend, `python -m app.seed` twice | Both runs succeeded. Unit test confirmed record counts stay constant on repeated seeding. |
| API liveness and readiness | GET http://localhost:8000/health and GET http://localhost:8000/ready | HTTP 200 and the expected status bodies. |
| Backend | From backend, `python -m pytest -q` | 10 passed. FastAPI emitted Starlette's HTTPX TestClient deprecation warning. |
| Backend lint and format | From backend, `python -m ruff check app alembic tests` and `python -m ruff format --check app alembic tests` | Checks passed. 30 files already formatted. |
| TypeScript | `npm run typecheck` | Both frontend workspaces passed. |
| Production exports | `npm run build` | Expo web in `apps/mobile/dist`, Next.js home and business site in `apps/web/out`. |
| Browser acceptance | Serve both output directories separately and run `npm run test:e2e` with the PostgreSQL API running | 5 passed. |
| Impeccable detector | `impeccable detect --json apps/web/src/theme/globals.css apps/web/src/ui apps/mobile/src/ui` | No findings. |
| UI replacement | Adjusted the mobile pale-surface token and replaced the inline listing facts with a responsive facts layout | Frontend typechecks, builds and workflow tests passed with API schemas and feature controllers unchanged for this UI change. |

## Coverage

- Matching covers pack totals, disposable preference, reusable care, delivery constraints, stale inventory, unknown prices and stock, and an honest no-match. The browser test simulated a failed save, confirmed the draft was retained, and completed the retry.
- An iPhone-sized browser context saved and reopened a consumer plan after reload, then recovered it with ID and access key in a fresh context. It deferred consent, opted in, and withdrew using the recovered plan. The tests also checked the English toggle and the no-key manual fallback.
- API tests cover plan key scoping, role enforcement, idempotent saves and demand retries, synthetic subgroup suppression, sealed releases and contribution deletion. The configured AI test used a custom loopback Chat Completions endpoint and model. Unsupported response mode, malformed output, disabled mode and timeout were exercised without an external AI account.
- The business browser flow filtered a sample report, compared lots, rejected unreviewed examples, showed unknown landed cost, and saved and reopened a proposal after reload and in a fresh context. API tests checked unit conversions, incomplete costs and multi-lot totals.
- Chromium checked accessible names, keyboard focus, overflow and axe WCAG A/AA rules at 390 and 1440 CSS pixels for the supplied routes. Browser screenshots were generated locally in ignored test output. A dedicated screen reader session was outside this verification.

## Deployment verification pending

The checks used independent loopback URLs for the website, consumer app and API. Public HTTPS URLs, an off-network physical phone check, an Android distribution build and a live hosted AI provider are pending. The setup and verification sequence is in [README](../README.md).

## Release rehearsal

- On 2026-11-27, reran `npm run test:e2e` against the live local PostgreSQL API and both production exports. All 5 tests passed again, including the ₡300 no-match flow, sourcing comparison and saved-plan recovery.
- A FastAPI TestClient run used `Settings(app_env="production", allowed_origins="https://mobile.ciclolocal.test,https://web.ciclolocal.test", ai_enabled=False)` against local PostgreSQL. Liveness and readiness passed, both HTTPS origins passed POST preflights, a loopback HTTP origin was rejected and the API returned `Cache-Control: no-store`. The `.test` names were test inputs to the origin allowlist.

## Homepage language switch

- `npm run build` and `npm run typecheck` passed for both frontends. The Next.js export includes `/`, `/en/` and `/negocios/`.
- `npm run test:e2e` passed all 6 tests. The new case covers both homepage languages, document language, app launch, and language retention after refresh. Both homepage languages passed Chromium keyboard, overflow, and axe checks at 390 and 1440 CSS pixels.
- A separate Chromium check confirmed that the English consumer app links back to the English homepage. Impeccable reported zero findings on changed UI files.

## Catalogue 1.0 verification

Observed 2026-11-27 to 2026-11-28 in Toronto, on the existing Windows and PostgreSQL 17.12 demo environment. API contract version 1.1.0.

| Expected behavior | Observed result |
| --- | --- |
| Upgrade the existing database and preserve IDs and plans | Revision 0002 applied to the local PostgreSQL database. The migration test starts at 0001 with legacy JSON and a saved plan, then verifies legacy IDs, unchanged stored snapshot and a successful retry under the original idempotency key. |
| Reproducible seed and operator import | A clean isolated PostgreSQL database upgraded, seeded twice, and retained 40 observations. The template CLI dry-run added zero rows. First apply added one observation and replay returned the same batch ID with one duplicate and zero additional rows. |
| Preserve unknowns and reject invalid inputs | Tests cover missing price, pack and date, CRC locale ambiguity, unsupported currency and country, invalid GTIN/timestamp/stock and atomic rejection. An undated row stays undated and uses stable identity. |
| Compare applicable offers and preserve history | A ₡1,560 20-pack is ₡78 per pad and two packs for 25 pads cost ₡3,120. Tests cover separate variants, grouped sorting, cursor validation, appended prices and corrections, promo expiry, separate stock freshness, unknown delivery charges and donation conditions. Saved plans retain their original observations and report stale snapshots. |
| Block unpublished and research data | Tests cover a pending source, rejected public source, cross-scope foreign keys, a synthetic research record with publication status forced on in a test database, unsupported scope parameters, and unavailable direct/history/export routes. |
| AI-independent consumer and business flows | The original disabled and mocked AI tests passed. Chromium completed the regular and no-match flows, simulated save failure and retry, restored a plan in a fresh browser context, compared like-unit catalogue offers and opened a category-specific plan. |
| Accessible layouts | Catalogue filters and result cards passed a phone-width axe/overflow check. The existing keyboard and axe cases passed at 390 and 1440 CSS pixels. The catalogue was also visually checked at both widths. Impeccable detector reported zero findings. |

Commands run from `backend`: `python -m alembic upgrade head`, `python -m app.seed`, `python -m alembic check`, `python -m pytest -q` (27 passed), `ruff check app alembic tests`, and `ruff format --check app alembic tests`. The isolated PostgreSQL CLI run used the documented template commands with `--dry-run`, `--apply`, then `--apply` again. Generated shared OpenAPI types with `python -m app.export_schema ../packages/api-client/openapi.json` and root `npm run api:types`. Root `npm run typecheck`, `npm run build` and `npm run test:e2e` passed (7 browser tests). Starlette still emits the HTTPX TestClient deprecation warning.

The live local product API returned 40 fictional listings and 38 distinct variants. Public HTTPS and off-network physical-phone verification remain pending under DEV-001. Browser phone emulation was verified. The test data and imported observations were fictional. Catalogue source review is recorded in [CATALOGUE_SOURCES.md](CATALOGUE_SOURCES.md).

## Regional discovery and product guide

Observed November 28, 2026 in Toronto. Local PostgreSQL demo and API contract 1.2.0.

| Check | Observed result |
| --- | --- |
| Localities and travel radius | Verified public search results in all seven Central American countries, accent-insensitive and duplicate names, unverified names, three demo areas within 30 km of Santa Cruz, and the clear empty state for Guatemala City. Radius requests lacking a locality return 422. |
| Pack cost and currencies | Confirmed regional catalogue filtering, USD to CRC conversion with source date, specific category matching, one-pack totals and the existing legacy requested-quantity flow. |
| Plans and demand | Verified canonical locality IDs in saved plans, equivalent idempotent retries, browser recovery in a fresh context, and consent limited to exact pilot anchors. Legacy snapshot and idempotency tests pass. |
| Product guide | Tested typed Spanish and English questions, cleaning and use follow-ups, limited washing, health referral, local reset and source links. A mock provider received only classifications and guide choices. Invalid model output returned the reviewed no-key answer. |
| Browser and visual checks | Phone-emulated guide and catalogue passed axe. Search and the existing site and business screens passed keyboard, overflow and axe at 390 and 1440 CSS pixels. Visually inspected the search and chat on phone and desktop viewports. Impeccable reported zero source findings for the mobile UI. |

Commands run from `backend`: `python -m pytest -q` (39 passed), `ruff check app tests`, `ruff format --check app tests`, `python -m alembic check` (no upgrade operations) and `python -m app.export_schema ../packages/api-client/openapi.json`. From the root, `npm run api:types`, `npm run typecheck`, `npm run build` and `npm run test:e2e` (9 passed). The existing Starlette HTTPX TestClient deprecation warning remains.

Provider-assisted behavior was tested with a mock. The local preview uses reviewed guidance without credentials. Native device builds and public deployment were outside this local verification. Catalogue inventory remains fictional and limited to the Guanacaste pilot.

## Business dashboard in English

- On November 28, 2026, `npm run typecheck`, `npm run build -w @ciclolocal/web` and all 10 tests in `npm run test:e2e` passed. The static export served both dashboard routes with HTTP 200. Impeccable reported zero UI source findings.
- Chromium verified both language links, English report and error labels, an English `Accept-Language` request, lot comparison and proposal saving. The same proposal reopened after reload and after switching back to Spanish. The English dashboard passed keyboard, overflow and axe checks at 390 and 1440 CSS pixels and was visually inspected at both widths.
- The first run hit Playwright's strict locator error because the Next.js route announcer also has an alert role. Scoped the check to the dashboard, then reran the full suite.

## Consumer discovery redesign and SDG 6.2

Observed November 28, 2026 in Toronto. FastAPI contract 1.3.0 and the existing local PostgreSQL database.

| Check | Observed result |
| --- | --- |
| Location and distance | All seven countries are available. Verified typing and keyboard selection, country scoping and reset, configurable distance controls with the default 25 km selected, permitted browser position with rounding and explicit confirmation, denied geolocation, and manual locality entry with unavailable distance. |
| Budget and product interests | Verified currency options and amount reset, independent price display and original CRC price, multi-category selection, free-only results, no-budget preferences and missing-rate fallback. |
| Compatibility and privacy | Legacy plans reopen and retain idempotent retries. Multi-category retries canonicalize their category order and consent creates one broad cohort row. The reverse response returns only public locality fields. No database migration was required. |
| Website and accessibility | Checked the bilingual homepage and dashboard, official primary and secondary goal links, phone and desktop overflow, keyboard interaction, and axe at 390 and 1440 CSS pixels. Also checked the open autocomplete with axe at both widths. Visually reviewed the three-question flow and verified the display changes. Impeccable returned zero UI source findings. |

From `backend`, `python -m pytest -q` passed 43 tests. `ruff check app tests`, `ruff format --check app tests` and `python -m alembic check` passed. The existing Starlette HTTPX TestClient deprecation warning remains. Regenerated the shared contract with `python -m app.export_schema ../packages/api-client/openapi.json` and `npm run api:types`. Root `npm run typecheck`, `npm run build` and `npm run test:e2e` passed (12 browser tests). Expo exported an Android JavaScript bundle to a temporary directory with `npx expo export --platform android --output-dir <temporary-directory>`.

Earlier runs surfaced a 422 for repeated categories, missing browser checkbox ARIA states and an English price assertion that expected only the colón symbol. Those cases passed after the fixes. Browser geolocation was exercised with emulated coordinates. Physical-device permission testing and public deployment remain pending under DEV-001. The app uses the local gazetteer and dated exchange reference.

## Market intelligence and consumer consent

Observed November 28, 2026. Local PostgreSQL was upgraded to revision 0003 and seeded with fictional market scenarios. API readiness and the local dashboard both responded successfully.

| Check | Observed result |
| --- | --- |
| Consent and privacy | Standard and guide flows use the same recommendation and consent endpoints. Declined and unsaved discovery generate no signal. Equivalent plans share a receipt. Ten distinct test sessions appeared after closing and sealing an isolated month. Small cells and a 9/1 outcome partition stayed hidden. Withdrawal and retention pruning preserved the sealed result. |
| Evidence and data modes | The demo overview returned 410 fictional requests and 40 sample product listings in the default Costa Rica scope. Country, region, category and month filters used released cells. The unconfigured live view stayed empty. An isolated approved-input fixture verified mode separation, stale-stock masking and rejection of fictional records in live mode. |
| Reports and assistant | Browser tests saved and reopened a market analysis after refresh, preserved bilingual sourcing and recovered a legacy proposal. Backend tests verified owner-only listing, a report-specific key and no foreign-session access. Reviewed answers worked without a provider. A mock accepted an allowed answer ID and rejected an invented ID. |
| UI | Both language routes passed Chromium keyboard, overflow and axe checks at 390 and 1440 CSS pixels. The 390-pixel check exercised the collapsible filters. Visually inspected overview and opportunity views. Impeccable returned zero source findings. |

From `backend`, `python -m alembic upgrade head`, `python -m app.seed`, `python -m alembic check`, `ruff check app tests alembic`, `ruff format --check app tests alembic` and `python -m pytest -q --tb=short` passed (48 tests). From the root, `npm run api:types`, `npm run typecheck`, `npm run build` and `npm run test:e2e` passed (14 tests). An earlier strict response error on report summaries was corrected by projecting away the full snapshot. The existing Starlette test client deprecation warning remains.

No Google Places credentials, approved real supply observations, live consumer pilot or public hosting were available. The tests used fictional records and isolated input fixtures. [Live data and release policy](MARKET_INTELLIGENCE.md)

## Live catalogue revision 0004 and API 1.5.0 (2026-11-28)

| Check | Observed result |
| --- | --- |
| Configured Supabase preflight | HTTPS project and secret Data API key present. No PostgreSQL DSN available. Read-only Data API probes for the two application resources returned 404. Hosted revision, roles and counts are unverified. |
| Managed PostgreSQL and SQLite migration | The full chain was tested with a legacy listing and plan. Upgrade from 0003 and repeat head succeeded. Alembic check reported no new operations. The stored plan and idempotent legacy retry were preserved. PostgreSQL isolated live and demo preview schemas both recorded 0004. |
| PostgreSQL access checks | RLS was enabled on sampled catalogue, saved-plan, demand and partnership tables. Rehearsal roles anon, authenticated and service_role had no SELECT privilege on those tables. The server's SQL role could serve the API. |
| Readiness and scope | Both isolated APIs returned 200 from /ready. Demo returned 40 fictional listings. Live returned zero listings. The local registry seeded 15 pending leads across seven countries and zero approved sources. |
| Collector | Offline plan returned no eligible sources, zero pages and zero estimated credits. An apply invocation with ingestion disabled exited 1 and reported disabled. Mocked cases covered paid-call limits, 429/Retry-After, duplicate and changed observations, redirect rejection, overlap and audit. No retailer pages were fetched and no real records were imported. |
| Backend | Ruff passed. Pytest passed 61 cases, including isolated PostgreSQL and SQLite, with one existing TestClient deprecation warning. |
| Frontends | API schema and TypeScript regenerated, both workspaces passed type checking, and Next.js and Expo web exported. Playwright passed 16 tests across local demo and live previews. Local live checks exercised empty coverage, the keyboard-operated budget slider, private plan recovery, community lookup and submitting a synthetic inquiry. |
| Accessibility | Axe and layout checks at 390 px and 1440 px passed where exercised by the browser suite. The partnership page and consumer app were visually inspected at phone width, and the partnership page at desktop width. Impeccable detector reported zero findings for the inspected changes. |
| Provider and deployment verification | Real Firecrawl and Places calls, Railway cron, Supabase apply, public HTTPS URLs, native execution, and an off-network phone check remain pending. |

Reproduction commands, from the repository root and then backend as indicated. Set CICLOLOCAL_MIGRATION_TEST_URL to an isolated local PostgreSQL test connection to include the PostgreSQL case.

~~~sh
cd backend
python -m ruff check app alembic tests
python -m pytest -q
python -m alembic upgrade 0003:0004 --sql
python -m alembic upgrade head
python -m alembic current
python -m alembic check
python -m app.export_schema ../packages/api-client/openapi.json
cd ..
npm run api:types
npm run typecheck
npm run build
npm run test:e2e
~~~

Set PLAYWRIGHT_WEB_URL and PLAYWRIGHT_MOBILE_URL for demo previews and PLAYWRIGHT_LIVE_WEB_URL and PLAYWRIGHT_LIVE_MOBILE_URL for the isolated live browser suite. Use the configured web and app ports in [the handoff](HANDOFF.md) or substitute local equivalents. Do not run the synthetic partnership test against a public service.

### Supabase follow-up (2026-11-28)

The repository's Python virtual environment ran Alembic 1.18.4 from PowerShell. A matching Supabase PostgreSQL 17 session connection authenticated after correcting the password's template delimiters and encoding in the ignored local DSN. PostgreSQL reported zero public tables before upgrade. Alembic upgraded revisions 0001 through 0004. The current revision was `0004 (head)`, the repeated upgrade succeeded, and `alembic check` detected no new operations. Verified all 18 managed tables and RLS plus role read restrictions for listings, plans, demand and inquiries. Those four tables each had zero rows. A local live-scope TestClient against Supabase received 200 from `/ready`, `/api/v1/products`, and `/api/v1/community-resources`. It returned zero approved listings and programs. No retailer collection, demo seeding or public API deployment was performed.

Ruff and all 61 backend tests passed using a local PostgreSQL migration fixture. The legacy migration fixture now runs with `LOCATION_PROVIDER=google`.

### Verified branch geography (November 28, 2026)

- Configured Supabase: authenticated to the existing PostgreSQL 17 project through the session pooler. The initial application revision was 0004. PostGIS 3.3.7 was available and initially absent. Applied 0005 and observed PostGIS 3.3.7 installed in the extensions schema. Current revision is 0005 (head), the repeated upgrade succeeded and Alembic check reported no drift.
- Database preservation: retailer, product listing, program, saved plan and demand counts stayed zero. The existing source registry count stayed one. Verified all geographic columns, the scoped listing and distribution foreign keys, coordinate and country constraints, unique branch identifiers, both GiST indexes, and RLS plus denied Data API reads on the location tables.
- Actual spatial verification: read-only EXPLAIN confirmed both geography GiST indexes can serve radius queries. The hosted PostGIS calculation for a small test displacement returned 0.221224 km and an in-radius result. The retailer, product and community radius endpoints returned 200 in live scope against the hosted database with zero published results.
- Automated verification: Ruff and 65 pytest cases passed, including SQLite and isolated PostgreSQL legacy migration rehearsal, scoped keys, missing and invalid coordinates, spatial ordering, branch import, Google matching, mixed Firecrawl branch and product ingestion, and threshold-safe market rollups. Places and Firecrawl tests used mocked calls. No external observations were imported.
- Client verification: generated OpenAPI and TypeScript 1.6 outputs, passed both workspace type checks and Expo and Next.js builds, and ran 17 Playwright cases with isolated local demo and live-mode schemas. The geography case checked branch distance at 390 px and administrative coverage in the website at 1440 px. Impeccable reported zero mechanical findings. Browser and visual tests ran locally.
- Reproduce: from backend run the repository virtual-environment Python with `-m ruff check app alembic tests`, `-m pytest -q`, `-m alembic current` and `-m alembic check`. Set CICLOLOCAL_MIGRATION_TEST_URL to an isolated local PostgreSQL installation to include the PostgreSQL migration case. From root run `npm run api:types`, `npm run typecheck`, `npm run build` and `npm run test:e2e`. For the browser branch test set PLAYWRIGHT_GEO_FIXTURE=1 only on isolated local services populated with the synthetic branch fixture described by the test.

The three live-mode browser checks passed again after the final display adjustments. A final read-only hosted check verified the complete requested retailer column set, both identifier uniqueness constraints per location type, and zero approved live sources. Both hosted location tables were empty.

### OpenStreetMap, November 28, 2026

- Applied Alembic 0006 to the configured Supabase project using the existing session connection. `alembic current` reported `0006 (head)`. Repeated `alembic upgrade head` and `alembic check` found no pending operations. PostGIS 3.3.7 and the branch geography GiST index were verified. EXPLAIN used that index for a 3 km radius. The locality cache had RLS and denied the anon Data API role.
- Seven Geofabrik country extracts passed their advertised checksums. The source snapshot is 2026-11-27T21:21:21Z. The final importer also downloaded and parsed Belize from the canonical dated redirect in a dry-run. Reapplying Belize and Guatemala retained one row per scoped OSM identity.

| Country | Pharmacies | Supermarkets | Convenience stores | Community | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| BZ | 79 | 274 | 1,131 | 42 | 1,526 |
| GT | 1,047 | 556 | 1,780 | 171 | 3,554 |
| HN | 424 | 348 | 520 | 131 | 1,423 |
| SV | 684 | 351 | 813 | 175 | 2,023 |
| NI | 1,130 | 286 | 1,892 | 224 | 3,532 |
| CR | 714 | 1,322 | 2,416 | 1,066 | 5,518 |
| PA | 447 | 656 | 2,064 | 107 | 3,274 |
| Total | 4,525 | 3,793 | 10,616 | 1,916 | 20,850 |

- Actual Nominatim submission for Liberia, Costa Rica, returned the canonical locality 3623076 with OpenStreetMap attribution. The repeat returned the cached match. The PostGIS API found 69 mapped places within 3 km, sorted by distance from 0.046 to 2.684 km. The community-only filter found five. The Belize GeoJSON response contained 1,526 attributed ODbL points. The Google endpoint returned disabled. Hosted products, listings, price and stock observations, community programmes, distribution sites and demand counts remained at zero.
- A read-only bounded Overpass check within 0.3 km of 9.9325, -84.0800 returned six pharmacies, one supermarket and six convenience stores using the published VK Maps instance. The default instance returned HTTP 502 and Private.coffee timed out. No separate Overpass import was applied.
- Ruff, 69 backend tests, workspace TypeScript checks and Expo web and Next.js production exports passed. Backend tests use SQLite and an isolated local PostgreSQL migration fixture. Playwright Chromium verified the hosted-data preview at 390 px in English and 1,280 px in Spanish, including the recommendation and map results, with a submitted catalogue lookup also checked in English. The English website returned HTTP 200. Hosted cron activation requires hosting access.

### Prototype Firecrawl ingestion, November 28, 2026

- Executed Alembic `0006 → 0007` on the configured Supabase connection. `alembic current` reported `0007 (head)` and `alembic check` detected no pending operations. The prototype queue enables RLS and denies the anon Data API role. The 20,850 mapped OpenStreetMap places remain active.
- Ran `python -m app.ingestion.run --job all --max-queries 9 --max-pages 6 --max-credits 30`. Nine searches completed and were audited across all seven countries. Collection stopped on an HTTPX response lifetime error. Corrected the shared origin preflight and resumed from the existing queue with `--job collect --max-pages 6 --max-credits 12`.
- Ran targeted recovery with `--job discover --country CR --max-queries 2 --max-credits 4` and `--job collect --country CR --max-pages 2 --max-credits 4`. Across the four runs, Firecrawl reported 26 credits, with 30 reserved. No additional paid requests were made after reaching the configured reservation cap.

| Metric | Observed result |
| --- | --- |
| Firecrawl discovery queries | 11 across all seven countries |
| Retailer leads | 4 candidate domains, including 2 identified Costa Rican stores |
| Assistance leads | 4 indexed results in Belize and Guatemala |
| Countries with retained leads | Belize, Guatemala, Costa Rica |
| Eligible sources | 3 passed collection access checks |
| Sources held before scraping | 4: 2 inaccessible policy homepages, 1 unavailable terms page, 1 terms restriction |
| Queued lead left for a future run | 1 Costa Rican retailer page |
| Firecrawl pages scraped | 4, including 2 product pages and 2 unverified assistance pages |
| Validated and imported | 2 Foemi products for Costa Rica, 16 variant listings, 16 price observations and 16 online orderability observations |
| Assistance programmes validated | 0 |

- Verified the actual preview API returned 16 listings with source, price, review status, no branch stock, and 14 orderable and two unavailable-to-order variants. Recommendations returned all 16 as verify-first. The product guide returned a real imported example for a menstrual-disc question in its built-in guidance mode. The current workspace has no configured remote AI provider or verified Spur integration. A production-mode API connected to the same Supabase database exposed zero prototype rows.
- Verified the English 390 px browser layout with an actual catalogue and guide example, and the Spanish 1,280 px layout with the imported listings, source controls and online orderability. Ruff, 72 backend tests with local SQLite and PostgreSQL migration fixtures, workspace TypeScript checks, and Expo/Next.js builds passed. No production publication or hosted cron activation occurred.

### 2026-11-28 — Canonical catalogue and Spur acceptance

| Check | Actual result |
| --- | --- |
| Foemi audit | Two products, 16 variants and 16 listings before and after. The kit retained 13 variants. The disc retained three. The products and offer identities required zero record merges. |
| Supabase migration | Rehearsed SQLite and PostgreSQL upgrades. Applied 0008 in Supabase, then verified the revision, RLS, anonymous SELECT denial and no schema drift. |
| Firecrawl price recheck | One Foemi page fetched. Thirteen additional price observations. Zero new listings and zero updated online availability observations. One reported credit and two reserved. |
| Honduras discovery and collection | Two queries returned two candidate pages. One source policy homepage was unavailable. One scraped page lacked a structured menstrual product. Zero additional verified products. Five reported credits and six reserved. |
| Costa Rican materials discovery | One funded query staged one private material-source lead. Two reported and two reserved credits. Source facts, verification and publication remain pending. |
| Honduras community discovery | A funded search and scrape staged one assistance lead as unverified. Zero active programmes qualified. Three reported and four reserved credits. |
| Spur provider | Authenticated GET /v1/models returned 200 with 22 model IDs. The unauthenticated comparison returned 401. Completion requests timed out across six advertised models, including the configured spur-qwen2.5-7b. No successful remote structured assessment. The worker recorded pending provider work. |
| Semantic constraints | Fixtures exercised a cross-language equivalent pair, a different pack, a forced pack conflict, conservative review, a dry-run rollback, idempotent reprocessing and persistence of the original records. |
| FastAPI live prototype | Legacy catalogue returned 16 flat offers. Grouped limit-one paging returned complete groups of 13 and three variants. Per-offer histories contained 29 observations. The consumer guide retrieved the real grouped kit with a CRC budget while reporting AI unavailable. |
| OpenStreetMap | PostGIS search within 5 km of Liberia returned five attributed mapped pharmacies in distance order. The nearest was 0.33 km away. The guided budget and radius returned an online kit with unconfirmed local stock. |
| Market and privacy | The live overview returned no released demand cohort and a minimum threshold of ten. The live assistant returned a reviewed answer. Local regression tests verified suppression, consent, isolation and saved plan/report compatibility. |

From `backend`, ran `python -m alembic current`, `python -m alembic upgrade head`, `python -m alembic check`, `python -m ruff check app alembic tests` and `python -m pytest -q`. The backend suite passed 76 tests including both isolated migration fixtures. The existing Starlette TestClient and SQLite adapter warnings remain. Root API type generation, workspace typecheck, Expo web export and Next.js production build succeeded. [Reconciliation evidence](FOEMI_RECONCILIATION.md)

The final Playwright runs passed 18 checks across the demo, isolated live fixture and Supabase-backed prototype. They covered grouped bilingual cards at 390 and 1440 px, all 13 Foemi pack options, multiple offers, dated price history, source and currency details, saved records, consent, geographic coverage, partnership inquiry, and accessibility. Set `PLAYWRIGHT_PROTOTYPE_MOBILE_URL=http://localhost:8081/` for the Foemi suite. The isolated branch fixture uses `PLAYWRIGHT_GEO_RETAILER_NAME="Example Stores"`. Browser runs used Chromium with phone viewport emulation. Physical-device and public-hosting tests remain pending.

### 2026-11-28 — Local bulk population

- Executed `python -m app.ingestion.populate` with per-run caps of six, eight and two. With 18 credits already reserved in the local day, the three runs reserved the remaining 12 and consumed nine provider credits. The account balance changed from 984 to 975. The offline plan subsequently reported a zero local budget and 53 untried regional queries.
- The first two passes surfaced missing ProductGroup extraction and a duplicate availability observation conflict. The final pass imported the Cíclica Premium cup with six variants and explicit CRC prices and orderability. Supabase returned three preview products, 22 variants, 22 offers, 35 prices and 22 availability observations. The two retailers are Foemi and Cíclica and all recorded offers are in Costa Rica. The three searches produced zero newly accepted retailer or assistance leads, and no assistance programmes or aliases were added. Seventeen semantic decisions remain pending after provider timeouts.
- Supabase Alembic current is 0008 and `alembic check` found no drift. The actual grouped FastAPI response contained three products with 13, six and three variants. Chromium at 390 px showed Cíclica once, exposed six pack choices and opened the offer details with the publisher link.
- Ruff and all 79 backend tests passed, including SQLite and PostgreSQL migration rehearsal. New coverage exercises regional planning, tracking URL cleanup, multi-product category JSON-LD, same-origin and robots checks, and variant availability persistence.

### 2026-11-28 — Direct reviewed manifest import

- Supabase reached Alembic 0009. Alembic comparison found no drift, with no new tables. Dry-run validation rolled back the first batch. The final manifest includes 77 priced offers and six programme references from 16 sources. Replaying it added zero prices and one independently documented location.
- After applying the source holds, direct SQL counted 59 visible products, 94 variants, 99 offers, 112 historical prices and ten retailers. Checked each of seven country responses from FastAPI. Customers can access offers in six countries. The held records are outside the user-facing catalogue.
- Chromium at 390 px selected Nicaragua, retrieved the reviewed products and verified one card with its publisher offer link. Ruff and the full 79-test backend suite passed with the local SQLite and PostgreSQL migration fixtures. Zero Firecrawl credits and zero Spur calls were used.

### 2026-11-28 — External research archive

- Ran the [documented import commands](RESEARCH_IMPORT.md) against Supabase. The final dry run rolled back. The first apply added 16 offers and 12 pending community leads. The replay added zero offers, prices, programmes or audit batches. SQL confirmed 188 audit rows in one batch, 16 undated archive prices and 12 new pending unverified programmes.
- `python -m alembic current` returned `0009 (head)`. `python -m alembic check` found no new operations. No migration ran.
- `python -m ruff check app/catalogue/import_research.py tests/test_research_import.py` passed. `python -m pytest -q` with the isolated SQLite and PostgreSQL fixtures passed 80 tests with three existing library deprecation warnings. The new regression checks the archive checksum, rollback, private review, undated prices and replay.
- FastAPI port 8303 returned 75 distinct product groups and 115 distinct offers across seven country-filtered requests. The Merula offer's undated price was visible in history and excluded by a confirmed budget ceiling. The held Walmart offers and private Belize community leads were absent from the consumer responses.
- Chromium at 390 px and 1440 px displayed one Merula card in the Guatemala consumer catalogue. The phone-width details showed 450 GTQ, an unverified price date and the retailer source action without horizontal overflow.

### 2026-11-29 — Foemi and Spur follow-up

- Authenticated Spur model discovery listed `spur-glm-5-3`. The 50-second connectivity check returned `GLM_OK` in 24 seconds. The semantic worker's current prompt-JSON setting yielded no accepted result for one real product and one real pair in bounded dry runs. With JSON-object mode and a 1,800-token output cap, a synthetic cross-language comparison produced an evidence-validated `same_variant` in 36.9 seconds. The bounded real match dry run required review and the applied real product attempt remained pending. No catalogue memberships were applied.
- The local worker ran in `DATASET_SCOPE=live` with `--scope preview --stage match --max-calls 1 --dry-run` and `--stage product --max-calls 1`. The applied call persisted 72 new product tasks and 110 match tasks, with 75 product, 110 match and 14 source tasks pending afterwards. Supabase reports 75 visible products, 115 offers and ten retailers before and after. `alembic current` returned `0009 (head)` and `alembic check` found no new operations.
- Ruff and `python -m pytest -q` passed with 81 tests and three library deprecation warnings under the isolated SQLite and PostgreSQL migration fixtures. The regression exercises native JSON selection, retry under a new model and protection of previously queued held evidence.
- `PLAYWRIGHT_PROTOTYPE_MOBILE_URL=http://localhost:8081/` with `npm run test:e2e -- tests/prototype-grouping.spec.ts` passed. FastAPI checked grouped results for every country. The guide returned six grouped real recommendations with `search_status=grounded` and `ai_status=provider_unavailable`. This was a successful deterministic fallback.
- `python -m app.ingestion.run --job discover --country BZ --max-queries 1 --max-credits 2 --dry-run` planned one discovery query and estimated zero credits. This check did not call Firecrawl or run a Railway job.

### 2026-11-29 — Market intelligence

- Ruff and all 82 backend tests passed with the isolated SQLite and PostgreSQL migration fixtures. Assertions cover same-variant retail comparison, historical prices, report recovery and CSV authorization, thresholded exports, verified assistance and public-only locality markers. Supabase returned Alembic 0009 with no schema drift.
- Workspace typechecking and Next.js builds passed. Playwright passed three targeted checks for the phone consumer flow, dashboard filtering and report persistence, and price comparison, geographic coverage and downloadable CSV. Axe reported zero violations for pricing and geography at 390 px and 1360 px.
- The isolated demo API received ten consent workflows with repeated submissions. It returned ten unique receipts. A controlled test assigned the events to a closed month, verified the cohort was unavailable before release, then saw ten released requests and saved the resulting opportunity report. No live demand was written.
- The live dashboard used the Supabase API on port 8306 and returned an authenticated overview with no fictional cohort. The test reported 4,452 separately attributed mapped Costa Rica retailer places.
- Three bounded requests through the analyst route used the configured Spur GLM adapter and eligible fictional aggregates. All returned the reviewed fallback with two source references. One answered the price question with CRC 1,560 per pack of 20, and one reported 100 recorded barriers for the selected fictional Santa Cruz cohort. The deterministic test provider exercised the assisted path. A successful autonomous Spur selection was not observed in these smoke tests.

### 2026-11-29 — Market assistant and site audit

- Ruff, 82 backend tests and workspace type checks passed. Live and fictional Next.js static builds passed. The initial live answer took 51.02 seconds. The updated route returned the live empty-evidence response in 1.21 seconds, with no provider call for that selection.
- Three targeted Playwright cases passed with one worker. The reviewed answer appeared before a deliberately delayed enrichment request completed. A live Chromium check showed the data limitation in 889 ms. The Spanish and English home and business pages and English partnership page had zero automated axe violations, page errors and horizontal overflow across the tested phone and desktop configurations. [Site audit](SITE_AUDIT.md)

### 2026-11-29 — Published regional market research

- Ran `python -m alembic upgrade head`, `python -m alembic current` and `python -m alembic check` against the configured Supabase database. The target moved from 0009 to `0010 (head)` with no drift. An intermittent DNS failure required a retry using the resolved pooler address. SQL verified the primary key and country-kind index, enabled row-level security and denied direct reads for `anon` and `authenticated`.
- Ran `python -m app.market.import_research SNAPSHOT --dry-run` and `--apply` on each of the four reviewed snapshots. Initial inserts were 239, 27, 9 and 2. Adding the optional supplier-focus field normalized metadata on 239 rows during development. Final replays changed zero records. FastAPI returned all 277 scoped records and both Costa Rica order lines, with 8–10 distinct national series per country. No Firecrawl calls or live demand publishing ran.
- Ruff passed with `python -m ruff check app alembic tests`. After the first run picked up the operator's ingestion setting, ran `python -m pytest -q` with `INGESTION_ENABLED=false` and the isolated PostgreSQL migration test URL. All 83 passed with three existing deprecation warnings. The suite checked country isolation, programme citations, protected noncommercial data, independent published supply and deterministic and assisted replies.
- `npm run api:types`, `npm run typecheck` and `npm run build -w @ciclolocal/web` passed. The Impeccable detector found no issues in the researched views. Earlier parallel browser runs stalled while loading JavaScript on the local static servers. After restarting both static servers and setting `--workers=1`, `npm run test:e2e -- --workers=1 tests/market-research-live.spec.ts tests/market-intelligence.spec.ts` passed all four tests. Chromium exercised country switches, national and district figures, trade, procurement, sourcing, programmes, empty retail and demand, cited analyst output, the Spanish workspace and the fictional comparison and report. Axe reported zero violations in the research panels at 390 and 1360 px.
- An authenticated direct Spur GLM completion selected a valid ID from a short prompt containing published Belize evidence in 14.1 seconds. Bounded calls through the production-shaped FastAPI analyst returned reviewed answers after unsuccessful enrichment attempts in about 30, 31 and 51 seconds. Final `assist: false` returned a cited answer in 0.74 seconds. The mock-provider test verifies the bounded selection and keeps private text outside the provider request.

### 2026-11-29 — Demo readiness regression

- Baseline tests under the original temporary directory hit Windows ACL errors. Re-ran with a new workspace test directory and migration fixture. Final `python -m ruff check app tests` passed. `python -m pytest -q --basetemp build/pytest-readiness-final3 -p no:cacheprovider --tb=short` passed all 84 with three dependency deprecation warnings. The run used `INGESTION_ENABLED=false` and the isolated PostgreSQL test URL. The demand fixture asserts nine suppressed sessions, ten released after closure, complementary outcome suppression, duplicate protection and export privacy.
- `npm run api:types`, `npm run typecheck` and `npm run build` passed for the Expo web and Next.js release exports. Checked 23 built HTML/JS files against the configured AI key in memory and found zero matches.
- With `PLAYWRIGHT_READINESS_MOBILE=http://localhost:8085/`, `PLAYWRIGHT_READINESS_WEB=http://localhost:3000/`, `PLAYWRIGHT_MARKET_LIVE_URL=http://localhost:3000/`, `PLAYWRIGHT_MARKET_DEMO_URL=http://localhost:3202/` and `PLAYWRIGHT_PROTOTYPE_MOBILE_URL=http://localhost:8085/`, ran `npm run test:e2e -- --workers=1 tests/demo-readiness.spec.ts tests/market-research-live.spec.ts tests/market-intelligence.spec.ts tests/prototype-grouping.spec.ts`. All seven passed with fallback allowed. The run covered 77 country-tab combinations, plan and report refresh, Spanish missing data, evidence gaps, Foemi variants and fictional prices and reports. The Cíclica Premium Cup grouped into six variants on the actual API.
- Re-ran the two strict live tests after the token-budget change with `PLAYWRIGHT_READINESS_REQUIRE_AI=true`. Both failed the provider acceptance assertion. Consumer returned `provider_unavailable` in 18.95 s, business returned `unavailable` in 17.43 s. Regular search and reviewed research were visible in those same browser runs. Direct Spur successful inference and model compatibility results are recorded in the [readiness matrix](DEMO_READINESS.md).
- Read-only Supabase checks confirmed revision 0010, 395 staged listings, 115 consumer-eligible offers, 280 held or ineligible offers, 277 published research records, zero eligible business offers and zero demand releases. There was no collection or migration. Public HTTPS deployment and real phone access remain unverified.

### 2026-11-29 — Seven-country fictional presentation

- The demo API on 8421 returned 14 sample research rows per country, at least 12 retail listings with comparable history, and populated demand and opportunities. Requests on the same service for Belize in live mode returned no synthetic supply or research. The separate Supabase-backed API on 8316 returned HTTP 200 on readiness.
- Chromium on port 3202 switched through all seven countries and verified the regional tabs, fictional report reopening after refresh and Spanish layout at 390 px. The existing `tests/market-intelligence.spec.ts` suite passed both checks against port 3202.
- With the configured qweapi.com provider, the fictional Belize pricing question returned `assisted` in 2.46 s with four fictional offer citations. An initial fictional research question returned the reviewed fallback. After tightening the ID prompt and parsing common wrappers, the browser research question returned `assisted` in 9.80 s with four fictional research citations. Request IDs were `3c19eff0-0259-4976-be33-fbabe4c0957e` and `f240b48a-508e-4a50-90af-53332438d7ae`.
- `python -m ruff check app tests` passed. With the isolated migration service and `INGESTION_ENABLED=false`, `python -m pytest -q --basetemp build/pytest-fictional-final -p no:cacheprovider --tb=short` passed all 85. `npm run typecheck` and the dedicated Next.js build passed. The Impeccable detector returned no findings on the changed views.

### 2026-11-29 — Market analyst demand evidence and next action

- `python -m ruff check app tests` passed. With the isolated migration service and `INGESTION_ENABLED=false`, `python -m pytest -q --basetemp build/pytest-market-answers -p no:cacheprovider --tb=short` passed all 86. Workspace typecheck and the dedicated Next.js build passed.
- Chromium verified the Panama fallback directly from the overview and the live answer from AI analyst. Both displayed the same leading category, budget count, next step and request table. Demand answers omitted unrelated offer rows. The configured provider returned an accepted selection in 3.26 s (request `f5c70e9e-f962-4415-ab9a-0cbf84bb76a1`).
- `PLAYWRIGHT_MARKET_DEMO_URL=http://localhost:3202/` with `npm run test:e2e -- --workers=1 --output build/analyst-regression tests/market-intelligence.spec.ts` passed both tests. Chromium verified no horizontal overflow and zero analyst axe violations at 390 and 1360 px. The Impeccable detector returned no findings.

### 2026-11-29 — Model-written market analyst and token usage

- Skill Creator `quick_validate.py backend/app/market/skills/ciclolocal-market-analyst` and `.venv/Scripts/python.exe -m ruff check backend` passed. The YAML dependency was installed into an ignored local build directory for validation. No project dependency changed.
- From `backend`, with `INGESTION_ENABLED=false` and `CICLOLOCAL_MIGRATION_TEST_URL=postgresql+psycopg://rehearsal@127.0.0.1:55433/postgres`, `..\.venv\Scripts\python.exe -m pytest -q --basetemp build/pytest-skill-final -p no:cacheprovider` passed all 86 checks. Market tests verified authored drafts, grounded counts, the no-call preview, rejected invented references and direct numbers, and usage retained when a provider draft is rejected.
- OpenAPI export, `npm run api:types`, workspace `npm run typecheck` and the isolated Next.js build passed. With `PLAYWRIGHT_MARKET_DEMO_URL=http://localhost:3202/`, `npm run test:e2e -- --workers=1 --output build/analyst-skill-browser tests/market-intelligence.spec.ts` passed both tests.
- An unmocked Chromium request on the English fictional dashboard 3202 used Panama and asked which products were most requested. API 8421 returned a completion in 8.28 seconds. The reviewed preview had no usage. The accepted answer was different from the preview, named the leading category and showed its released count of 522 sample requests. Chromium verified **AI-written answer**, the usage line and the supporting table. No page errors were observed.
- The configured model request used `gpt-5.4`. The provider response identified `gpt-6.1-sol` and reported 490 input tokens, 235 output tokens and 725 total. Provider completion ID `resp_01d94c47d26e4c31016b0bf7d412fc87d2a7053e9bee98c2d9`. FastAPI request ID `5b3818f2-8bc4-4f78-8b6c-b830678ed90e`. The earlier direct API check reported 650 tokens. Provider account billing and the separate live research site on 3000 were outside this verification.

### 2026-11-29 — Market question clarification

- Ruff, the skill validator, OpenAPI and TypeScript generation, and workspace typecheck passed. Both local website exports built with `npm run build -w @ciclolocal/web` using their documented API and mode settings. Both APIs returned version 1.15.0.
- From `backend`, with `INGESTION_ENABLED=false` and `CICLOLOCAL_MIGRATION_TEST_URL=postgresql+psycopg://rehearsal@127.0.0.1:55433/postgres`, `..\.venv\Scripts\python.exe -m pytest -q --basetemp build/pytest-market-clarification -p no:cacheprovider` passed all 87 tests. The new regression checked both assist modes, English and Spanish, empty evidence and zero provider calls.
- With `PLAYWRIGHT_MARKET_DEMO_URL=http://localhost:3202/` and `PLAYWRIGHT_MARKET_LIVE_URL=http://localhost:3000/`, `npm run test:e2e -- --workers=1 --output build/market-clarification-browser tests/market-intelligence.spec.ts tests/market-research-live.spec.ts` passed all five tests. An additional unmocked Chromium run reproduced the screenshot input on both ports and confirmed clarification, zero assisted requests and no evidence table. Editing a valid question cleared the prior answer.
- A valid Panama demand question made one real provider call from port 3202. The browser showed **AI-written answer** and 885 provider-reported total tokens, including 510 input and 375 output. The provider reported `gpt-6.1-sol` in 10.37 seconds. FastAPI request ID `f8a7a2b9-5b95-46e7-8581-0bdd9c1ecbc5`. Provider completion ID `resp_09c01318d630d405016b0bfb3ab42087d18b3b7d9ce62ad234`.

### 2026-11-29 — Kdubs-main archive integration

- `.venv/Scripts/python.exe -m ruff check backend scripts`, `npm run api:types`, workspace typecheck, all three Next.js builds and the same-origin Expo export passed. Git working-tree whitespace checks passed. Bash was unavailable in this Windows workspace, so the optional tunnel wrapper was reviewed from source. No public tunnel was opened.
- From `backend`, with `INGESTION_ENABLED=false` and `CICLOLOCAL_MIGRATION_TEST_URL=postgresql+psycopg://rehearsal@127.0.0.1:55433/postgres`, `..\.venv\Scripts\python.exe -m pytest -q --basetemp build/pytest-archive-final -p no:cacheprovider` passed all 88 tests. Tests cover named-area filtering, exact independently sourced branch points, one point per fictional branch and confidential community geography boundaries.
- With `PLAYWRIGHT_MARKET_DEMO_URL=http://localhost:3202/` and `PLAYWRIGHT_MARKET_LIVE_URL=http://localhost:3000/`, `npm run test:e2e -- --workers=1 --output build/market-archive-final tests/market-intelligence.spec.ts tests/market-research-live.spec.ts` passed six tests. The local same-origin host also passed a 390 px Chromium check for the app link, both static exports, `/api/v1/products`, `/ready`, the geographic asset and legacy redirects. The dedicated map checks used controlled basemap requests and tested marker popups and navigation.
- The fictional API on 8421 accepted a real Panama response from `gpt-6.1-sol` in 7.39 seconds and reported 740 tokens. The combined host follows the same API contract with AI disabled by default.
- Parsed and checked all 68 pages in the preview manifest. Offline area discovery returned three queries and zero remote calls. The Place ID command returned `disabled` without making a lookup. The source register and Supabase catalogue were not imported or migrated during this integration.

### 2026-11-29 — Public fictional Railway release

- Railway CLI 5.77.0 deployed committed source at `e2071c8`. The first images started without a recognized pre-deploy configuration. The public API returned 503 at `/ready`. Applied service settings through the `serviceInstanceUpdate` API and retried the uploads. The corrected API, website, consumer and PostgreSQL deployments reported `SUCCESS`. API deploy logs confirmed `Fictional fixtures seeded.` The guarded pre-deploy command runs `python -m alembic upgrade head` before `python -m app.seed` against the dedicated PostgreSQL service.
- `/ready` and both static `/health` endpoints returned HTTP 200 over HTTPS. `/openapi.json` reported 1.16.0. All seven market overview requests returned populated fictional demand, supply and research. The public Costa Rica catalogue returned sample offers. [API readiness](https://api-production-4a7457ae.up.railway.app/ready)
- Chromium in a fresh iPhone 13 viewport requested disposable options for Santa Cruz under CRC 5,000, saved a fictional plan, reloaded and recovered it in a second fresh context. A separate desktop Chromium run saved the Panama overview and reopened it after refresh. The public sites reached the API from their configured HTTPS origins. [Consumer app](https://consumer-production-e0e5f20b.up.railway.app/?lang=en) · [Business dashboard](https://website-production-ab196316.up.railway.app/en/business/)
- The hosted analyst clarified an unrecognized question. A valid Panama demand question returned HTTP 200, `assisted`, model `gpt-6.1-sol` and 763 provider-reported tokens in 7.43 seconds. The browser displayed the AI-written answer and usage. Physical phone verification remains pending under DEV-001.
- From `backend`, `..\.venv\Scripts\python.exe -m ruff check app tests` and `..\.venv\Scripts\python.exe -m pytest -q --basetemp build/pytest-railway-release -p no:cacheprovider` passed. The test environment used `INGESTION_ENABLED=false` and the isolated local PostgreSQL migration fixture at `127.0.0.1:55433`. All 88 tests passed.

### 2026-11-29 — Bilingual phone presentation

- `npm run typecheck -w @ciclolocal/web` and `npm run build -w @ciclolocal/web` passed. The local build used `CICLOLOCAL_BUILD_REGIONAL_DEMO=true`, `NEXT_PUBLIC_API_URL=http://127.0.0.1:8421`, `NEXT_PUBLIC_MOBILE_URL=http://localhost:8283`, and `NEXT_PUBLIC_MARKET_MODE=demo`. Both new static preview routes built.
- `npm run test:e2e -- --workers=1 tests/browser.spec.ts --grep 'interactive app preview|phone preview searches'` passed both tests with `PLAYWRIGHT_WEB_URL=http://localhost:3202/` and `PLAYWRIGHT_MOBILE_URL=http://localhost:8283/`. The same two tests passed over HTTPS with those variables set to the [Railway website](https://website-production-ab196316.up.railway.app/) and [Railway consumer app](https://consumer-production-e0e5f20b.up.railway.app/). These checks covered language navigation, store placeholder targets, a recommendations response of 200, and save and reload inside the iframe.
- Reviewed the English desktop (1360 × 900) and Spanish narrow (390 × 844) layouts. Both fit the viewport width. Axe WCAG 2.0/2.1 A and AA scans reported zero violations at those sizes. A separate hosted Chromium run with the iPhone 13 profile verified catalogue and guide navigation, in-budget Santa Cruz results, and recovery with an access key in a fresh context. Physical device testing and a new AI completion were outside this check.
- Railway website deployment `fe56f328-d22a-4621-b7ec-d5a61146889a` reported `SUCCESS`. API deployment `f585260f-6ba8-4d66-954d-443f40f20641` returned 200 to a CORS preflight for `https://ciclolocal.xyz` with the matching allow-origin header. Porkbun published the matching verification TXT, but public DNS provided no apex A or AAAA records and Railway still reported ownership validation in progress. The custom URL was not reachable over HTTPS.

### 2026-11-29 — Soft pink frontend

- Before editing the frontend, verified the bundle by cloning it at the original checkpoint, checked the ZIP against all 103 selected Git tree paths and captured the original UI at 390 and 1440 px. The original browser run reported 15 passed and 4 failed on the regional preview. Failures involved older sourcing selectors, regional fixture expectations and an AI-enabled server used for a no-key guide test. [Restore point](FRONTEND_RESTORE_POINT.md)
- `npm run typecheck`, `npm run build -w @ciclolocal/web`, and `npm run build -w @ciclolocal/mobile -- --output-dir build/public-demo-mobile` passed. Built with the same-origin settings documented in the [README](../README.md#optional-same-origin-fictional-preview). The local preview and the original Railway website, consumer and readiness endpoints all returned HTTP 200.
- With `PLAYWRIGHT_WEB_URL=http://127.0.0.1:3213/site/`, `PLAYWRIGHT_MARKET_DEMO_URL=http://127.0.0.1:3213/site/` and `PLAYWRIGHT_MOBILE_URL=http://127.0.0.1:3213/`, `npm run test:e2e -- --workers=2 --output build/playwright-pink-final tests/browser.spec.ts tests/market-intelligence.spec.ts` passed all 19 tests. These covered bilingual navigation, the working phone frame, product filters and comparisons, access-plan recovery and consent, guide fallback, demo-mode isolation, market pricing and maps, sourcing and saved records, CSV export and WCAG-tagged axe checks at 390 and 1440 px.
- Chromium performed 52 additional visual/layout checks. The Spanish route and consumer matrix used 320, 375, 390, 768, 1024 and 1440 px. None had horizontal page overflow. Compare the original and redesigned English captures in `build/soft-pink/visual-review.html`. Impeccable's detector returned `[]` in the initial finish pass. The subsequent verdict confirmed all three named fixes.
- The existing partnership guard returned 503 in fictional scope. On port 3214, a loopback test instance used live scope with the same isolated SQLite fixture, received a synthetic inquiry from the browser with HTTP 201, and persisted the test row. Its scope was local-only. No inquiry was sent to a hosted database.
- On port 3215 with the existing configured provider enabled for a local fictional process, one Panama market question returned HTTP 200, `assisted`, and 723 provider-reported tokens. Chromium displayed **AI-written answer**. The review preview on 3213 uses the no-key fallback. Native hardware was outside this browser redesign check.
- From `backend`, with `INGESTION_ENABLED=false` and the local PostgreSQL migration fixture `CICLOLOCAL_MIGRATION_TEST_URL=postgresql+psycopg://rehearsal@127.0.0.1:55433/postgres`, `..\.venv\Scripts\python.exe -m pytest -q --basetemp build/pytest-pink-regression -p no:cacheprovider` passed all 88 checks. The suite emitted three existing library deprecation warnings.

### 2026-11-29 — Catalogue browsing labels

- `npm run typecheck -w @ciclolocal/mobile` and `npm run build -w @ciclolocal/mobile -- --output-dir build/public-demo-mobile` passed using the existing same-origin demo settings.
- `npm run test:e2e -- --workers=1 --output build/playwright-browse-copy tests/browser.spec.ts --grep 'phone catalogue|phone preview searches'` passed both tests against port 3213. The catalogue test compared pack variants and started a personalized search from an offer. The framed app test saved and reopened a plan after reload.
- Chromium verified the localized dock label, keyboard activation, selected state and heading at 320 px in English and 390 px in Spanish. Neither view overflowed horizontally and both WCAG-tagged axe checks returned zero violations. Impeccable detector returned `[]`.

### 2026-11-29 — Published pink frontend

- GitHub accepted `git push --porcelain origin df32b7f:refs/heads/main`. Railway uploaded the same committed snapshot for the consumer and website. Deployments `9f2593d3-89d1-4b0b-843b-d963918818d4` and `5cb88238-9955-46db-9c0a-ecd80f092d31` both reported `SUCCESS`. The API remained on `f585260f-6ba8-4d66-954d-443f40f20641`.
- HTTPS checks returned 200 for `https://ciclolocal.xyz/health`, both Railway frontend health routes, and the existing API readiness route.
- Public Chromium verified the pink theme, working homepage iframe, **Browse** and **Catálogo** in the two locales, and fictional competitive pricing in the business dashboard. In an iPhone 13-sized context at `/en/app/`, the Santa Cruz search for disposable pads under CRC 5,000 returned in-budget results. The browser saved and reloaded the plan, then opened it with its access key in a fresh context. A physical phone and fresh provider inference were outside this rollout check.
