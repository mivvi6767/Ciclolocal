# Specification deviations

The original baseline was `spec.md` v0.2. Approved revisions and deviations are recorded below. Add uniquely numbered entries before implementation where possible, link them from `WORK_LOG.md`, and retain their history.

## Entry template

### DEV-001 — Short descriptive title

- Date/time and agent:
- Status: PROPOSED / TEMPORARY / APPROVED / REJECTED / RESOLVED
- Spec version and section / requirement ID:
- Spec requirement (expected behavior):
- Actual or proposed behavior:
- Why deviation is needed:
- Alternatives considered:
- Impact (functionality, architecture, privacy, accessibility, cost, deployment, schedule):
- Approval status and reference (do not invent approval):
- Mitigation / verification / rollback plan:
- Affected files and tests:
- Associated commit if available:
- Follow-up owner/action and resolution:

### DEV-001 — Public deployment pending authorized accounts

- Date/time and agent: 2026-11-27T23:19:00-05:00, Codex.
- Status: TEMPORARY.
- Spec: v0.2 sections 5, 10.4, 16 and 17. Separate public HTTPS origins, early deployment and off-network physical phone verification.
- Actual: FastAPI backed by local PostgreSQL, with the independent Next.js and Expo web production builds served on loopback. No hosting or deployment credentials were supplied. Android APK remains optional and unbuilt.
- Alternatives considered: Deploy using established hosting accounts if authorized. Substituting a different stack or unauthenticated external hosting would change the delivery and ownership model.
- Impact and mitigation: Local runs verify the product workflows. Public and off-network checks are pending. Deployment steps and environment boundaries are in README.
- Approval: The spec authorizes a local fallback when credentials are unavailable. No public release was authorized or attempted.
- Verification / rollback: Build and test locally, then apply migrations, seed and verify three authorized HTTPS origins on a fresh physical phone. The local backing DB remains isolated.
- Files / tests: README.md, backend/Dockerfile, Expo and Next.js export configuration, docs/TEST_RESULTS.md. Commit reference in work log or handoff.
- Follow-up: Team supplies authorized hosting and confirms acceptance of the phone delivery method before publication.
- Catalogue addendum follow-up (2026-11-28): Revision 0002 and API v1.1.0 were verified locally. The catalogue release still awaits hosted PostgreSQL and API/Expo/website access, public URL checks, and the physical-phone reload test. See [catalogue verification](TEST_RESULTS.md#catalogue-10-verification).

### DEV-002 — Close reporting months before releasing contributed requests

- Date/time and agent: 2026-11-27T23:06:00-05:00, Codex.
- Status: TEMPORARY demo policy pending pilot governance.
- Spec: v0.2 sections 6.2, 8 and 17. Show sample demand and illustrate an opt-in signal as part of a sufficiently large cohort without revealing individuals.
- Actual: The demo immediately shows fictional baseline counts. New opt-ins are eligible for a one-time fixed monthly release after closure and only in a group of at least 10 contributions. They do not immediately change baseline counts.
- Reason / alternatives: A real-time count update could expose one newly contributed result by comparison with the previous count. Fixed disjoint cohorts and a closed release avoid that change. The privacy boundary takes priority over live demonstration timing.
- Impact and mitigation: The live demo shows the separated consent and reporting workflows. The automated suite verifies the closed-month path with 10 fictional requests. Withdrawals remove the underlying signal, and a prior aggregate remains fixed.
- Approval: No separate policy approval recorded. Conservative, reversible demo reporting policy.
- Verification / rollback: Workflow tests cover opt-in, idempotent retry, thresholding, publication and revocation. Change publication only with a replacement that preserves privacy.
- Files / tests: backend/app/services/demand.py, backend/app/publish_demand.py, backend/tests/test_workflows.py, README.md. Commit reference in work log or handoff.
- Follow-up: Team validates reporting and retention rules before a real pilot.

### DEV-003 — Regional discovery, budget selection and educational chat

- Date/time and agent: 2026-11-28T00:14:54-05:00, Codex.
- Status: APPROVED by the user’s current request for consumer app changes.
- Spec: root v0.2 sections 5, 6.1, 9.2 and 12, and catalogue addendum 1.0 sections 4, 8–10. The original form centered on coarse sample regions, CRC, a requested quantity and reuse preference. The original demo chat used prewritten fictional examples.
- Change: Add a Central American locality and optional straight-line travel radius, choice of budget currency, specific product categories, one-pack comparison and a free-typed educational guide. Inventory remains fictional and concentrated in Guanacaste. Catalogue ingestion remains CRC-only.
- Reason and alternative: The user asked for broader discovery and guidance. A wider search area uses a local public gazetteer and existing sample offers instead of expanding inventory or adding an account-dependent geocoder. The guide uses sourced answers and optional provider selection of reviewed content.
- Privacy and verification: Keep chat messages transient and exclude them from the provider input. Store only public locality IDs and radius in access preferences. Send only existing sample region IDs into opted-in demand records. Preserve legacy quantity-based API matching and idempotency. Verify both paths in backend and browser tests.
- Affected files: discovery schemas and service, consumer preferences and catalogue view, guide service and view, public reference snapshots, tests, API and data dictionary. Commit reference in handoff.

### DEV-004 — Make SDG 6 Target 6.2 primary

- Date/time and agent: 2026-11-28T01:00:03-05:00, Codex. Status: APPROVED by the user's Consumer UX Improvements and SDG Correction request.
- Spec: v0.2 title, sections 3 and 17 and references, and catalogue addendum section 2. Previously the primary target was SDG 12 Target 12.5.
- Change and reason: Menstrual hygiene access is the product's main objective, so SDG 6 Target 6.2 is primary. SDG 12 Target 12.5 remains a secondary environmental benefit.
- Alternative: Keeping SDG 12 primary would emphasize material recovery over access. Public copy and research documents will distinguish demo and project-level measures from official indicator 6.2.1, which covers sanitation services and handwashing facilities.
- Verification and affected files: Root and catalogue specs, product and evidence documentation, README, website, Expo app and tests. Confirm the primary and secondary language in English and Spanish. Historical records retain their original context.

### DEV-005 — Three-question consumer discovery

- Date/time and agent: 2026-11-28T01:00:03-05:00, Codex. Status: APPROVED by the same user request.
- Spec: v0.2 sections 5, 6.1 and 12 and catalogue addendum sections 8–10. Extends the earlier regional discovery change in DEV-003.
- Change and reason: Make pilot country choice, local autocomplete, budget and product interests easier to use. Add opt-in location matching, country-based currency defaults, free-only and open budgets, multiple product categories and a configurable default distance.
- Alternative and impact: Keep the existing gazetteer and optional permission path instead of requiring an external geocoder. Manual locality text and device coordinates stay out of saved plans and reports. Multi-category requests use the existing broad aggregate cohort. Prices and offers remain fictional.
- Verification and affected files: Expo product discovery and catalogue UI, shared client, FastAPI contracts/services and related documentation and tests. Check legacy fields and persisted records as well as the newer workflow.

### DEV-006 — Market intelligence and privacy-protected releases

- Date/time and agent: 2026-11-28T03:46:28-05:00, Codex. Status: APPROVED by the user's market intelligence redesign brief.
- Spec: v0.3 sections 5, 6, 8, 10 and 12. Replace the sourcing-first dashboard with filtered, evidence-based market intelligence. Preserve the prior voluntary consent and sourcing paths.
- Implementation: Use identical consent rules for both discovery paths, a closed-month cohort release, and suppressed outcome and budget partitions. Publish only totals derived from the same eligible cells. Keep fictional baseline and released events identifiable, and preserve anonymous proposal recovery. The analytics assistant uses permitted aggregates and reviewed guidance.
- Verification: Exercise thresholding, retry and withdrawal, filter differences, mode isolation, saved report ownership and the local end-to-end flow. Affected implementation is under backend analytics, Expo discovery, and Next.js business features.

### DEV-007 — Live data source access and geographic visualization

- Date/time and agent: 2026-11-28T03:46:28-05:00, Codex. Status: TEMPORARY.
- Spec: Market intelligence brief sections 5, 9, 15 and 19. Live observations and retailer discovery require approved inputs. The prior catalogue source review records no retailer with approved reusable data. No configured Google Places source or authorized live demand deployment is available.
- Implementation: Provide isolated live reporting for appropriately reviewed supply evidence and released aggregate inputs, with explicit missing-data states when absent. The demo keeps fictional sources. Use accessible coarse geography breakdowns with no external map dependency.
- Verification and follow-up: Test using isolated controlled fixtures. Confirm permissions and credentials, source scope and freshness before publishing live data. A real-data consumer pilot, public deployment and any map integration require their own verification.

### DEV-008 — Integrate the live-catalogue specification

- Date/time and agent: 2026-11-28T13:37:00-05:00, Codex. Status: APPROVED by the request to implement the attached November 28 specification.
- Spec: Previous root baseline and catalogue addendum reserved live publication for future approval. The new brief requires approved live catalogue publication, optional Google Places, and continued fictional judging support.
- Change and reason: Use the existing catalogue and API with a server-selected public dataset. Retain past requirements and historical records. Only authorized and attributed evidence enters live scope.
- Alternative and impact: A separate product stack would duplicate matching and storage and break continuity. Keep the demo selectable by operator configuration and verify both modes, provenance and locale behavior.
- Affected files: Root and archived specs, catalogue, backend configuration and routes, web/mobile apps and deployment documentation. Commit reference in handoff.

### DEV-009 — Hosted migration and external-source prerequisites

- Date/time and agent: 2026-11-28T13:37:00-05:00, Codex. Status: TEMPORARY.
- Spec: New brief sections 3, 5–7, 9 and 15 require a verified existing Supabase migration and bounded approved-source operations.
- Observed state: Project HTTPS URL and API key are present. PostgreSQL DSN, Firecrawl and Google Places credentials, approved active retailer scope and Railway scheduling access were unavailable in preflight. The configured Supabase REST API does not provide a verified PostgreSQL DDL connection.
- Alternative and impact: Rehearse migrations and scoped ingestion locally, leave candidate feeds pending, and publish verified empty states until operator access is established. No public import or Supabase upgrade can be claimed.
- Verification and mitigation: Document the exact connection, approval, dry-run and cron steps. Validate request contracts with mocks and require genuine source permission before network ingestion. Affected files include migration/runbook, source registry, environment sample and test results.

- Follow-up on 2026-11-28: The hosted PostgreSQL prerequisite was resolved. Revision 0004 was applied and verified on the configured Supabase project. A Google Places key is configured, with real provider calls and public deployment unverified. Firecrawl access, source approval and Railway scheduling remain pending.

### DEV-010 — Conservative first-source and Places behavior

- Date/time and agent: 2026-11-28T14:15:00-05:00, Codex. Status: TEMPORARY.
- Spec: Sections 6, 9.1, 9.2 and 11 describe bounded source discovery with extraction fallbacks, Places search and sourcing. The implementation uses exact operator-reviewed URLs, deterministic JSON-LD and approved CSV fallback. Google suggestions supplement the gazetteer and can select a canonical locality only when independently matched. The native budget uses accessible step controls. The delivered browser app has a continuous slider. The existing sourcing and plan retrieval remain available in demo; live has no reviewed supplier materials.
- Reason and alternative: No approved retailer schema or Google account could be verified. Automated Map or Markdown/AI extraction and unmatched Google-place persistence require source-specific validation and licensing. A separate reviewed live supplier inventory is required for material recommendations.
- Impact and mitigation: Some product pages and locations may require manual review or country-level discovery. A missing verified match does not create local coordinates or prices. Users can choose an exact numeric budget on both platforms. Marketplace claims and source coverage remain limited.
- Verification and follow-up: Mock collector and Google clients, test manual and missing-coverage workflows, and confirm each provider against an approved, capped account before using it. Affected files include ingestion modules, discovery and marketplace UI, API docs and operations. No new external provider was activated.

### DEV-011 — Adopt verified branch geography

- Date/time and agent: 2026-11-28T15:05:58-05:00, Codex. Status: APPROVED by the user's geographical-precision request.
- Spec: Extend the November 28 live catalogue and marketing baseline beyond country and legacy region fields. Keep existing tables and scope boundaries.
- Approach: Model branches and public distribution locations as scoped children. Reuse the current listing and program tables. Keep legacy regions available and backfill only explicitly recorded branch references. Use PostGIS where installed, with an equivalent SQL distance filter for local platforms without it.
- Impact and verification: Compare legacy rows, validate branch ownership, check spatial query accuracy and hosted indexes, and confirm that released demand partitions retain their threshold protections. Keep exact coordinates independent of Google Places. Affected code includes catalogue, discovery, market analytics and migrations.
- Operational choices: The revision runs with a database connection to detect the extension namespace and conditionally backfill existing branch references. Local environments without PostGIS use a spherical distance, while PostGIS uses its spheroidal distance. Exact branch and distribution completeness depends on approved publisher evidence. The Firecrawl branch extractor uses explicitly approved structured directory pages. Provider behavior was exercised with test fixtures.

### DEV-012 — Adopt an OpenStreetMap geography layer and Google opt-in

- Date/time and agent: 2026-11-28T16:34:45-05:00, Codex. Status: APPROVED by the user's OpenStreetMap request.
- Spec: Supplement the existing provider-independent architecture with submitted Nominatim searching, bundled autocomplete, capped Overpass discovery and downloadable country extracts. Google Places is disabled by default.
- Approach: Keep ODbL geographic observations attributable, exportable and isolated from independent retailer/price evidence. A mapped community organization has no implied product or service availability. Public Nominatim use requires deliberate operator configuration. Overpass is an operator tool for bounded checks and is not the consumer API's per-request backend.
- Impact and verification: Tested source attribution, namespace and identity boundaries, stale records, country clipping and real provider lookups. The configured Supabase project is on 0006 with all seven country imports. The monthly geography definition is committed as Railway config. The hosting credentials and service linkage needed to activate it are unavailable in this workspace. A verified manual import keeps the geographic layer usable. See [test evidence](TEST_RESULTS.md) and [operations](OPENSTREETMAP.md).

### DEV-013 — Prototype discovery and collection

- Agent: Codex. Status: APPROVED by the hackathon prototype request.
- Spec: Supersede per-retailer manual approval for prototype ingestion. Preserve commercial review and publication requirements.
- Approach: Discover candidate pages through bounded Firecrawl Search. Check public crawl policy, access and published restrictions before collection. Store prototype evidence in a separate preview scope. Reuse the existing Firecrawl scrape and structured catalogue normalization for accepted pages. Discovery leads and NGO findings retain unconfirmed status.
- Affected files: Root spec, live catalogue and prototype runbooks, Firecrawl worker, catalogue models and queries, API and consumer clients, tests and migration 0007.
- Verification and fallback: Exercise denied and eligible policy paths, source and dataset isolation, budgets, data provenance, live discovery and actual hosted imports. Defer ambiguous records and report unavailable providers or access rather than claiming collection or eligibility.

- Operational result: 0007 is applied and the prototype collected real Costa Rican products. The bounded run reached its configured daily reservation cap. It discovered leads from Belize and Guatemala without validating an assistance programme. The verified source registry and production projections remain separate.
- Implementation limits: The collector uses Search and single-page Scrape because each request needs an exact path policy check. It holds unsupported product or programme metadata, blocked sites and ambiguous access signals. The supplied environment provides no verified Spur integration or Railway linkage. Deterministic bilingual queries, built-in product guidance and checked-in job definitions cover the local prototype. See [the runbook](PROTOTYPE_INGESTION.md) and [the live results](TEST_RESULTS.md).

### DEV-014 — Canonical consumer results and required semantic processing

- Agent: Codex. Status: APPROVED by the master architecture alignment request.
- Spec: Supersedes the optional future semantic processing in the prior catalogue approach. The consumer uses canonical product results with nested variants, offers and dated price history. Scheduled Spur decisions are evidence-bound and auditable.
- Approach: Preserve compatibility for existing flat consumers and saved snapshots. Group the actual linked products and variants for new consumers. Record candidate evidence, validated AI decisions and conflict checks. Reconcile through scope-bound reversible links and no destructive row deletion.
- Scope and verification: Verify the Foemi count before and after, keep actual Firecrawl observations, confirm live provider behavior with a bounded smoke where credentials permit, and document explicit degraded behavior and any unavailable P0–P2 operation.

### DEV-015 — Provider and evidence gaps for architecture alignment

- Date and agent: 2026-11-28, Codex. Status: TEMPORARY. Hosted execution and remote semantic acceptance remain pending.
- Requirement and outcome: Successful structured Spur inference, additional verified country offers, active assistance records, scheduled Railway jobs and verified material-supplier facts. The Spur model registry authenticated, and bounded completion calls timed out across the advertised models tried. The catalogue worker retains pending production evidence for later preview assessment. Semantic link, conflict and downgrade behavior were exercised with a test provider.
- Impact and mitigation: The guide and business assistant use controlled queries and reviewed explanations during the outage. The release contains a private material-lead search and independently verified consumer and business read paths. Actual assistance and material supplier publication require eligible facts. Product images depend on reusable source assets. Generated translations remain proposals in the private decision log. Prototype acquisition retains exact-page checks before Scrape.
- Activation: Confirm a structured completion from the configured worker environment, run an audited dry-run and advance pending work. Activate checked-in schedules after linking the authorized Railway project. Verify additional source coverage and programmes before claiming pilot coverage. Retain deterministic search, private review, scope controls and reversible product links. See [test results](TEST_RESULTS.md) and [handoff](HANDOFF.md).
- Follow-up on November 29, 2026 by Codex. The operator's configured GLM key passed a model-list and short completion smoke, and JSON-object mode passed a synthetic semantic comparison. A real catalogue comparison still required review and no product identities were merged. The local worker now rechecks source eligibility and applies its structured schema before saving decisions. Railway scheduling, active assistance publication and material supplier verification remain open. Verification uses bounded stage-specific worker runs with the ability to roll back dry runs. [Worker runbook](PROTOTYPE_INGESTION.md#spur-semantic-processing)

### DEV-016 — Bulk population coverage and extraction

- Date and agent 2026-11-28, Codex. Status TEMPORARY for real coverage and provider availability.
- Requested scope includes about 600 real offers, seven-country representation and assistance programmes. The existing 30-credit daily ceiling had 12 credits available before execution. The operator used those reservations and added one Costa Rican product with six offers. Wider coverage and qualifying NGO records remain open.
- The prior Guatemala audit lacked individual rejected URLs. Current search logs classify functional query links separately and normalize known tracking parameters. A public Walmart category page could be found, while the bounded site preflight hit its response-size limit. Further retailer work should focus on eligible sources.
- The worker uses separately checked Search and Scrape calls, with multi-offer extraction for verified catalogue markup. Search-with-scrape, broad Map, and Batch Scrape were deferred because each path needs authorization checks and the tested budget favored individual calls. Spur completions timed out. Evidence that cannot be validated stays held. The semantic queue and reversible link model remain available.
- Affected files include `app.ingestion.populate`, `prototype.py` and `prototype_facts.py`. Verify queue progression and actual API counts in future bounded runs. The existing scheduled job definitions and approved production publication are preserved. [Runbook](PROTOTYPE_INGESTION.md)

### DEV-017 — Reviewed regional collection for the hackathon

- Date and agent 2026-11-28, Codex. Status APPROVED for the direct collection approach in the current user request.
- Reuse the public source checks and existing preview schema. Reviewed factual manifests can enter through the catalogue writer independently of the automated discovery and semantic queues. The requested collection pass skips Spur. Keep the scheduled jobs and commercial publication workflow available.
- Prioritize independently attributable category pages. Hold sources with access or reuse restrictions and entries lacking price or country evidence. Record accepted URLs, observation dates, provenance, counts, credits and remaining gaps.
- Final outcome PARTIAL against the requested counts. The visible preview has 59 products and 99 offers in six countries. Belize sources lacked reliable qualifying prices with suitable permissions. After the first import, a deeper review identified posting restrictions for seven storefronts. Holds exclude those 280 offers from the API and final manifest while retaining private history.
- Code uses the existing transaction-safe writer and new schema revision 0009 solely to permit reviewed preview sources. The operator used direct evidence with zero Firecrawl credits and zero Spur calls. Programme references remain pending for independent verification. [Source audit](CATALOGUE_SOURCES.md)

### DEV-018 — Market intelligence evidence and demo scope

- Date and agent November 29, 2026, Codex. Status TEMPORARY for live evidence and mixed demo publication.
- The market intelligence brief requests median budget and comparison of real prototype offers with fictional demand where permitted. The system stores and releases budget bands for privacy and has no commercial publishing approval for the prototype catalogue.
- Show the median released band by currency. Use the separate fictional demand and supply scenario for the complete demonstration. Published business scopes and evidence checks control both the dashboard and export. The available live view can therefore be sparse.
- A privacy-approved release design and source-specific publication review are required before presenting a different measure or mixed demo. Verify via the scoped overview, export and sealed-cohort tests. The change can be reverted without rewriting source or demand records. [Market evidence](MARKET_INTELLIGENCE.md)

### DEV-019 — Regional research coverage and publication limits

- Date and agent November 29, 2026, Codex. Status TEMPORARY. Affects the regional market research brief sections 2–4, 7 and 9. Expected coverage includes country and regional statistics, verified wholesale and material prices, institutional procurement and eligible business catalogue observations.
- The initial import supplies national indicators and a reviewed accessibility finding in all seven countries. Belize has the first district series. Trade covers six countries via EU-reported bilateral observations. Supplier records are leads. Procurement includes a tender and two historical institutional purchase lines. Current wholesale and material prices, eligible live offers and verified active referrals remain unavailable. Existing restricted consumer preview offers remain excluded from the live workspace.
- UN Comtrade redistribution conditions precluded importing it. Eurostat partner data is restricted to a flagged noncommercial prototype. National poverty definitions and reference periods differ. Existing seller prices cannot establish wholesale terms and product pages cannot establish stock or sourcing eligibility. The analyst returned deterministic citations during live API verification. The direct Spur check returned a valid selection, and the FastAPI enhancement attempts used fallback.
- Continue reviewing permissioned retailer evidence, comparable local procurement and subnational data. Verify imports via the country-scoped API and coverage report. Keep restricted retail records held, or disable noncommercial display by removing the flag. No approval is implied for commercial reuse. Affected files include the market contracts and UI, migration 0010 and `data/market`. [Coverage and verification](REGIONAL_MARKET_RESEARCH.md)

### DEV-020 — Live demo verification and bounded enrichment

- Date and agent 2026-11-29T03:36:51-05:00, Codex. Status TEMPORARY. Affects demo readiness phases 2–6, API contract 1.11.0 and spec section 9.
- Expected two accepted live Spur completions in the actual frontend workflows. Direct authenticated inference succeeded, but the evidence requests were inconsistent and the strict browser runs returned reviewed fallback. Provider retries were removed from the interactive selection paths, and input and output remain bounded. Consumer offer selection uses only the eligible offer's category and which checks remain, with source text, money, health information and user input excluded from prompts.
- The local research preview uses the existing opt-in flag. Commercial live mode keeps publication gates and the fictional scenario remains a separate origin and dataset. No retailer permissions were amended. The broader public and physical-device checks remain pending under DEV-001.
- Alternatives tested include a same-account model alias and a larger bounded token budget after a length-limited response. The direct larger-budget call succeeded. The live browser gate remains open. The user approved a provider-preserving fallback when the live completion fails. Approval for any other provider is pending.
- Verify and roll forward by rerunning the strict browser check when both prompts complete reliably. The no-key fallback remains available. Affected files include guide and market services, the OpenAI-compatible adapter, both frontends and the demo readiness tests. [Actual evidence and correlation IDs](DEMO_READINESS.md)

### DEV-021 — Model-written market analyst response

- 2026-11-29T04:54:39-05:00, Codex. APPROVED by the user's request for a market analyst skill and an actual AI answer. Affects the evidence-selection behavior in spec section 11 and the market assistant response contract.
- Replace the selection-only step with one bounded completion using an application skill and a validated evidence reference format. Expose optional provider-reported usage. The alternative was keeping selection-only enhancement, which did not meet the user's requested interaction.
- The model has greater control over wording. FastAPI keeps the question text local, releases only eligible facts, validates citations and numerical substitutions, and provides the existing reviewed fallback if the completion fails. The demo retains its fictional label.
- Verify via provider and market tests and a real local browser request. Disable AI or revert the assistant and adapter changes to restore reviewed-only or selection-only behavior. Affected areas include `backend/app/market`, `backend/app/ai`, the market view and generated API contract. See the work log for verification and commit handoff.

### DEV-022 — Safeguards for the incoming map and demo host

- 2026-11-29T11:29:00-05:00, Codex. TEMPORARY for the archive's optional demo hosting helper. The root spec's production hosting and public device verification remain under DEV-001.
- `Kdubs-main.zip` adds a same-origin tunnel, turns on staged consumer offers for business users and stores Google Places lookup results as first-party branch evidence. The integration keeps the tunnel optional and fictional, preserves business publication gates, and limits Google lookups to transient review suggestions. Import independent branch evidence through the existing audited writer. The supplied preview location retains independently sourced address evidence where verified. Live pins require eligible branch coordinates and never inherit a retailer-wide offer's position. Demo pins are labeled fictional and illustrative.
- Copying the archive's switches as written would widen publication and violate geography provenance. Omitting the map and hosting support altogether would discard useful changes. Verify the merged paths on isolated fixtures, eligibility regressions and local host routes. Roll back the archive integration commit to remove the new host and map features. The import does not grant a production exception, publish a tunnel or write a live database.

### DEV-023 — Independent fictional services on Railway

- 2026-11-29T11:57:00-05:00, Codex. APPROVED by the user's request for a new Railway project and fictional demo. Affects the provisional provider choices in spec section 10. The frontend exports are served by separate Railway services with their own HTTPS domains. The app continues to use a persistent, independently scoped PostgreSQL database and a separate API.
- Use the repository's existing Next.js and Expo exports with one Caddy image definition. A demo-only API deployment checks scope before migration and seed. This avoids provisioning additional hosting accounts and keeps the existing Supabase project outside the fictional deployment.
- The alternative is the documented Vercel and Expo hosting setup. The new Railway config files are specific to the demo and can be removed without moving the live database. Verify service health, fictional request data and persisted plans from the published origins, then complete the outstanding physical-phone check under DEV-001.

### DEV-024 — Browser presentation of the consumer app

- 2026-11-29T12:24:39-05:00, Codex. APPROVED by the user for the presentation. Spec sections 5 and 10 describe independently hosted phone access and an optional native package. The standalone browser app remains the working consumer surface. The website's App links open an embedded bilingual demo with an option to open the full browser app. Store controls show a placeholder status.
- Embed the Expo web app through its configured URL to preserve the existing data and feature controllers. A second implementation would increase the risk of mismatched search, saved plans and consent. Browser storage is scoped to the embedded app origin and can be partitioned by the browser. The underlying access key recovery remains available.
- Verify search, saving and recovery inside the framed app on the deployed website, plus layout and accessibility on phone-sized and desktop screens. Revert the app preview routes and site links to restore direct navigation. No native package or app-store listing is part of this delivery.
- Implemented in `d6f68c9`. See `apps/web/src/ui/AppPreview.tsx`, `apps/web/src/theme/app-preview.css` and the two localized routes. The [hosted Chromium checks](TEST_RESULTS.md) verified in-frame search and saved-plan recovery.
