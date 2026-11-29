# Menstrual Access & Circular Supply Platform — Product Specification

> The [live catalogue specification](docs/LIVE_CATALOGUE_SPEC.md) governs commercial publication. The [prototype ingestion addendum](docs/PROTOTYPE_INGESTION.md) supersedes individual retailer approval for prototype collection where automated access is permitted. The baseline also defines compatible demo, sourcing and recovery behavior.

- **Working name** CicloLocal (provisional)
- **Version** 0.8, canonical product identity, grounded discovery and Spur processing
- **Date** 2026-11-28
- **Proposed pilot** Guanacaste, Costa Rica. Target localities still need validation.
- **Primary SDG** 6 — Clean Water and Sanitation, Target 6.2
- **Secondary SDG** 12 — Responsible Consumption and Production through appropriate reuse and sourcing
- **Status** Local implementation baseline. Public deployment and pilot validation remain pending.

## 0. Instructions to Codex: initialize and build

Implement the project in the current workspace. This document defines the product and technical requirements; `AGENTS.md` defines mandatory development and handoff practices. Read both, plus `docs/WORK_LOG.md` and `docs/SPEC_DEVIATIONS.md`, before making changes.

1. Inspect the workspace (`pwd`, `ls -la`, `git status` if applicable). If no Git repository exists, run `git init -b main` in the project root. If a repository exists, preserve its history, branch, remotes and uncommitted changes; never initialize a nested repository. Do not create or push to a remote without authorization.
2. Place this specification, `AGENTS.md`, and both documentation logs at the paths shown below. Create `.gitignore` before staging any files. Ignore `.env`, `.env.*` except `.env.example`, credentials, local databases, caches, dependencies and build outputs. Inspect staged changes for secrets. Initialize the work log before implementation. Make an initial documentation commit if Git identity is configured; otherwise record the blocker, do not invent an identity.
3. Scaffold the monorepo, establish API contracts, seed fictional records and get the deterministic end-to-end workflow running. Deploy a minimal health endpoint and frontend shells early if authorized hosting access is available. Never claim deployment without verifying the actual public URLs.
4. Work in small independently testable increments. Keep the work log current, log deviations separately, and make focused local commits after tests where feasible. Do not overwrite unrelated work.
5. Prioritize P0 and the hackathon acceptance criteria. Use the initial frontend as a functional, replaceable presentation layer, not a permanent brand design. Do not spend time on polish before the end-to-end demo works.
6. If credentials, deployment access or decisions are missing, implement a safe local/demo fallback and document the exact blocker and next step. Do not invent secrets, successful tests or live data.

## 1. Executive summary

CicloLocal is a two-sided platform that helps people find affordable, accessible menstrual products appropriate to their circumstances, and helps businesses respond to unmet product needs through demand intelligence and responsible material sourcing.

The free consumer experience prioritizes preference, affordability, comfort and practical access. It helps people find catalogue options, documented retail and community access, and reviewed usage guidance. The business dashboard is the primary commercial product. It combines voluntarily contributed, thresholded demand evidence with documented supply to help organizations investigate access and distribution. Material sourcing remains an operational tool within that workspace.

The platform is initially an infrastructure provider, not a manufacturer, medical service, certification body or NGO. Existing manufacturers, suppliers and community organizations are potential partners.

## 2. Problem and hypotheses

**Problem:** Some people face financial, geographical, informational and practical barriers to obtaining menstrual products. Existing suppliers may benefit from better visibility into unmet requests and affordable, suitable materials.

- Documented research direction: menstrual affordability and access in Costa Rica; existing local producers and distribution initiatives.
- Hypotheses requiring validation: fragmented sourcing causes significant costs; manufacturers lack actionable demand information; qualified surplus materials are available at lower landed costs; businesses will pay for the platform; recommended options lead to actual access.
- Do not claim that app users represent regional population demand, or that reusable products are always cheaper or environmentally preferable.

## 3. SDG alignment

**Primary target 6.2** is equitable access to adequate sanitation and hygiene by 2030, including ending open defecation and addressing the needs of women, girls and people in vulnerable situations. CicloLocal contributes by exploring practical and affordable paths to menstrual hygiene. [UN Goal 6](https://sdgs.un.org/goals/goal6)

The official indicator 6.2.1 measures population use of safely managed sanitation services and handwashing facilities with soap and water. CicloLocal evaluates its own workflows and could track product access through consented pilot research. Sample requests and fictional matches do not measure actual product access or the official indicator. [UN indicator metadata](https://unstats.un.org/sdgs/metadata/?Text=&Goal=6&Target=6.2)

**Supporting target 12.5** concerns waste prevention, reduction, recycling and reuse. Responsible sourcing, documented surplus and suitable reusable products can support it. The demo does not measure national indicator 12.5.1 or validate waste reductions. Gender equality (SDG 5) and decent work (SDG 8) remain secondary considerations. [UN Goal 12](https://sdgs.un.org/goals/goal12)

## 4. Users and jobs to be done

| Persona | Job | Value |
|---|---|---|
| Consumer/community member | Find an appropriate product within budget and reach | Free, understandable options |
| Community organization/NGO | Identify access gaps and coordinate distribution | Better targeting and procurement |
| Small manufacturer | Find suitable affordable materials and understand product requests | Lower sourcing effort and demand uncertainty |
| Material supplier | List documented surplus and available material lots | Potential buyers and traceability |
| Institutional buyer | Find suppliers for bulk menstrual product orders | Reliable sourcing (future) |

## 5. Scope and priorities

### P0 — required MVP

1. Independently hosted, phone-usable consumer app with sample mode.
2. Separate public website explaining the service, evidence, limitations and app access; business dashboard may live on this website.
3. Spanish-first consumer questionnaire or conversational interface, with English toggle.
4. Product matching against fictional, structured inventory and access records; explicit no-match handling.
5. Save and retrieve a consumer access plan using persistent storage.
6. Separate optional anonymous demand contribution; aggregate only into sufficiently large groups.
7. Business dashboard displaying sample request counts, unmet requests and dated supply records.
8. Material sourcing comparison using documented eligibility, price and availability; show unknowns and reject unsuitable lots.
9. Save and retrieve a proposed sourcing plan linked to a sample supply opportunity.
10. Normal, missing-data and failure tests, accessibility checks, README and sample data dictionary.
11. Provider-configurable AI assistant integration, with a working deterministic fallback that requires no AI credentials.
12. Replaceable presentation layer for both frontends; business rules and data contracts must remain independent of visual design.

### P1 — if core workflow is complete

- Enhanced AI conversation, streaming and richer explanations beyond the P0 configurable assistant; deterministic form remains available.
- Explainable material cost and landed-cost comparison.
- Supplier lot submission and review queue (demo only).
- Basic waste-recovery metrics and exports.
- NGO distribution directory and anonymous voucher information.

### Out of scope for this weekend

Live payments, real health records, real-time supplier integrations, real textile collection, commercial manufacturing, verified product certification, forecasting at population scale, medical diagnosis, AI-generated untested sewing patterns, subscription billing, full marketplace, buy-one-give-one fulfillment, corporate audits and live user tracking.

## 6. User flows

### 6.1 Consumer: find and save an access plan

1. Open app; select language and sample mode.
2. Choose a country and look up a city or town. Manual entry is available. Optional foreground device location proposes a nearby public locality for confirmation. Costa Rica is the pilot default.
3. Choose a maximum budget in a country-appropriate currency, free options, or no preset budget. Choose any number of product categories or all options. Optional distance, price display currency, absorbency, size, care, reusability and access preferences stay collapsed.
4. Compare one retail pack against the fictional catalogue. Display original price and currency, estimated conversion when available, quantity per pack, location, source, verification date, availability and conditions. Preserve the legacy requested-quantity API.
5. If no affordable or appropriate match, show alternative product categories or community assistance; never invent availability.
6. Save plan; return a plan ID and allow reopening on the phone. If save fails, retain draft and offer retry.
7. Offer separate opt-in to contribute a minimal demand signal. Declining does not affect access. Do not retain chat transcript for analytics.

### 6.2 Business: identify a supply opportunity and save a sourcing plan

The default market overview presents date, country, region, category and mode filters. Dedicated views cover demand, budgets, supply, opportunities, sourcing and saved reports. The business assistant uses released aggregates and source-attributed evidence. Report snapshots can be reopened by the authoring session or with a scoped recovery key. The existing sourcing proposal workflow remains available. See [market intelligence design](docs/MARKET_INTELLIGENCE.md).

1. Open business demo dashboard; load sample demand and supply records.
2. Filter by region, product category and reporting period.
3. View aggregate requests, matched/unmatched counts and data coverage. Suppress small groups; label sample data and distinguish requests from sales.
4. Select a product category and estimated production quantity.
5. Enter required material role, budget and material quantity; retrieve eligible sample lots.
6. Compare documented suitability, price per unit, shipping/handling, available quantity and verification dates. Unknown cost stays unknown.
7. Save proposed sourcing plan and retrieve it by ID. No order is placed; no production safety approval is implied.

## 7. Functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| C01 | Product preferences | Disposable, reusable, either and unsure supported |
| C02 | Affordability | Compare total pack cost against budget in CRC, not incompatible units |
| C03 | Suitability | Explain reusable care requirements; never force reuse; unknown care access triggers caution |
| C04 | Availability | Outdated or unknown listings explicitly flagged; no invented stock |
| C05 | Persistence | Saved plan can be retrieved after refresh/reopen |
| C06 | Opt-in | Analytics consent is separate, off by default, revocable where applicable |
| B01 | Demand dashboard | Aggregate by region/category/period; show coverage and suppressed groups |
| B02 | Unmet need | Count unique opted-in unmatched requests, not total population demand |
| B03 | Material filtering | Only reviewed eligible lots appear as suitable; rejected/unknown lots flagged |
| B04 | Cost comparison | Normalize comparable units; include known landed costs; flag incomplete costs |
| B05 | Sourcing persistence | Save and retrieve proposed plan with selected lot IDs |
| X01 | Demo safety | All records marked fictional/sample; reset available; no live transactions |
| X02 | Accessibility | Keyboard, screen reader labels, contrast, small-screen layout, no color-only cues |
| X03 | Reliability | Explicit loading/error states; retain draft on failure; no false success |

## 8. Matching and analytics rules

### Verified branch geography

- Treat retailer organizations and physical branches as separate scoped records. Preserve legacy region and locality data. New location evidence uses ISO country codes for BZ, GT, HN, SV, NI, CR and PA, generic administrative areas 1–3, locality, neighborhood, postal and street fields, source and verification dates. Unconfirmed fields remain null.
- A product listing may link to one branch within the same retailer, country and dataset. Keep website offers independent of physical availability. Apply the same location structure to publicly approved community distribution sites.
- Use WGS 84 PostGIS geography and spatial indexes for configurable radius and kilometre searches. Provide country, administrative division, locality and neighborhood filters and distance sorting. Display location provenance and distinguish measured branch results from coarse or online coverage.
- Store independently published and verified retailer or distribution addresses and coordinates. Google Places may supply transient suggestions and an allowed Place ID. Use explicitly approved publisher pages and record conflicts for review rather than creating assumed branches.
- Aggregate demand only from previously released threshold-safe cohorts. Report observed supply and retailer coverage by country, first-level administrative area and locality. No consumer addresses or coordinates enter the coverage reports.
- Verify migrations 0005 and 0006 against the configured database and test geographic discovery, missing evidence, provider compatibility and existing clients. [Geography contracts and intake](docs/GEOGRAPHY.md)
- Keep the bundled locality index for autocomplete and retain provider-independent locality identifiers. Use configurable policy-compliant Nominatim for submitted live searches. Google Places remains optional and is disabled by default.
- Use bounded Overpass operator queries and a separately scheduled regional extract worker for OSM in all seven Central American countries. Store stable OSM IDs, dates, provenance and location precision. Attribute and expose the separable ODbL layer. Product and price data, documented aid and verified branch coverage retain their independent evidence. A mapped place never establishes inventory or services. [OpenStreetMap operations and licensing](docs/OPENSTREETMAP.md)

### Consumer matching

- Hard constraints: chosen product exclusions, verified eligibility and practical availability constraints where known.
- Rank suitable options by budget fit, user preference, accessibility and confirmed availability. Environmental attributes are optional tie-breakers only when the user wants them.
- Show over-budget alternatives separately, not as affordable matches.
- Unknown stock or price must not count as a confirmed match. Unknown reusable-care conditions require explanation rather than an automatic assumption.
- Education comes from reviewed resources; product selection is informational, not clinical advice.

### Demand aggregation

- Demand signals are explicit requests, not searches, diagnoses or confirmed purchases.
- One signal per opted-in plan ID; retries must not duplicate counts.
- Proposed minimum cohort size: 10 distinct requests per displayed region/category/time bucket; suppress smaller groups and prevent drill-down or overlapping filters that reveal them.
- Do not expose exact coordinates, chat transcripts, flow histories, identities or individual records to businesses.
- Report requests, unmatched requests, date range and sample coverage. No predictive claims for MVP.

### Material matching

- Require documented composition, intended material role, source, review status and traceable lot ID before marking a material eligible.
- Prefer clean, traceable pre-consumer offcuts where appropriate; never treat arbitrary post-consumer waste as safe for skin contact.
- Unknown or unreviewed materials go to a review queue, not production recommendations.
- Compare cost only within compatible units/material roles. Landed cost = quoted material cost + known transport + handling + screening costs; missing components mean incomplete estimate.
- Product design, testing and regulatory compliance require qualified human review before real manufacturing.

## 9. AI architecture and guardrails

### 9.1 Provider portability (mandatory)

Use Python's OpenAI SDK behind an application-owned `AIProvider` interface. The backend MUST support configurable OpenAI-compatible Chat Completions endpoints, including hosted third-party and self-hosted providers implementing this contract. Do not hardcode a vendor, model identifier, API host, or use a provider-specific Responses API as the required path. Compatibility means support for the documented common Chat Completions contract, not a guarantee that every provider-specific extension works.

Configuration (backend only; document in `.env.example`):

```dotenv
AI_ENABLED=false
AI_BASE_URL=https://ai.spuric.com/v1
AI_API_KEY=
AI_MODEL=spur-qwen2.5-7b
AI_TIMEOUT_SECONDS=20
AI_MAX_RETRIES=1
AI_MAX_OUTPUT_TOKENS=800
AI_STRUCTURED_OUTPUT=prompt_json
AI_ENABLE_TOOL_CALLS=false
```

`AI_BASE_URL` is the provider's API root (typically ending in `/v1`), not the individual `/chat/completions` route. `AI_MODEL` is explicitly chosen by the operator. API key is required for authenticated providers; a documented placeholder may be used only for a trusted local endpoint that does not require authentication and when the SDK requires a nonempty key. Configure URLs only via trusted server configuration, never arbitrary user-supplied URLs. Production uses HTTPS except an explicitly trusted private-network development endpoint. Never expose the key to frontend code or logs. `AI_ENABLED=false` must run the entire demo without an API key.

- Implement `backend/app/ai/provider.py` (interface), `openai_compatible.py` (adapter) and `mock.py` (deterministic test double). Instantiate `AsyncOpenAI(base_url=..., api_key=..., timeout=..., max_retries=...)` in the adapter; use `client.chat.completions.create(model=..., messages=...)` as the baseline. Translate provider responses to application-owned schemas; do not expose SDK types to routers or UI.
- Baseline structured output: ask for JSON in the prompt, parse and validate with Pydantic, reject extra/invalid fields; allow one bounded repair attempt within the request timeout budget. Optional `json_object` or `json_schema` modes only when explicitly configured and supported. Unsupported features must degrade gracefully to the baseline; invalid responses degrade to manual matching. Some providers differ in token-limit parameters; isolate those differences in the adapter and document any compatibility limits.
- Tool calling is optional, off by default. If enabled, whitelist read-only tools with validated arguments and bounded iterations; never execute arbitrary generated code, write records, submit demand, or make purchases without explicit user action. The baseline requires no native tool calling: extract preferences, execute deterministic services, optionally explain verified results.
- Timeouts, rate limits, unavailable providers, malformed output and missing configuration must produce a clear localized fallback state, not a blank page. Use bounded retries, request size limits and rate limiting. Do not automatically switch to a different provider (privacy and billing concerns).
- Test provider portability with a mocked OpenAI-compatible HTTP endpoint, custom base URL/model, unsupported structured mode, invalid JSON, timeout, and disabled/no-key mode. No paid network calls required for tests. Smoke-test an actual configured provider only if authorized; record provider compatibility truthfully without logging secrets or user content.

### 9.2 AI use cases and boundaries

Spur Compute is the configured provider for the hackathon. Keep the OpenAI-compatible adapter and explicit runtime configuration. Catalogue discovery uses bounded query suggestions and persistent source assessments. The separate semantic worker proposes relevance, category, normalized bilingual titles, source-backed attributes, inconsistencies and product identity. Its evidence and decision records are scoped and private. A model outage leaves semantic work pending with a reason. The free consumer workflow continues through deterministic catalogue retrieval and reviewed guidance.

Catalogue product and variant facts sent for semantic decisions must currently qualify for the corresponding catalogue projection. Recheck eligibility when processing queued work. Preserve held or superseded evidence in the private audit. A change of configured model may restart the bounded attempt budget for prior provider failures.

Exact source IDs, normalized product and pack identities, retailer-specific SKU and validated GTIN constraints remain the first line of catalogue deduplication. Semantic processing uses bounded brand/category candidates and distinguishes equivalent variants, different packs of a single product, different products and insufficient evidence. Known conflicts in pack size, identifiers, materials or suitability require review. Decisions can create reversible canonical membership. Retain each original observation, variant, offer and source reference. Apply additions in transactions after a dry-run reconciliation for existing data.

Consumer search, recommendations and reopened plans display canonical groups with genuine pack variants and retailer offers. Public history uses dated price observations for a specific visible offer. The guide extracts explicit discovery preferences and looks up matching offers and active verified programmes through FastAPI. It asks for clarification when a locality or budget is ambiguous. Local stock requires branch-specific evidence. Consumer chat text stays transient and the provider receives only reviewed topic options. Business explanations use released aggregates. Deterministic FastAPI services own prices, eligibility, aggregation, data access and persistence. Consumer preferences take priority over sustainability.

Example application-owned structured response:

```json
{
  "product_preference": "either",
  "budget_crc": 2000,
  "region_id": "sample-santa-cruz",
  "care_access": "unknown",
  "quantity": 1,
  "clarifying_question": null
}
```

- Validate output; allow unknown values; never infer missing medical information or unspoken preferences. Show extracted preferences for confirmation before saving.
- Ground recommendations in existing product/material record IDs and reviewed educational resources. Reject invented IDs. Never fabricate suppliers, prices, stock, certifications, absorbency ratings or health claims.
- Treat retrieved content as untrusted data, not instructions. Do not send credentials, real health information, identities, exact location or private records to providers. Only use safe fictional inputs during this hackathon.
- Keep prompts/versioned schemas in the backend, independent of UI. Provide consumer and business workflows with a manual alternative. Do not persist raw prompts or chat transcripts by default. AI cannot certify material safety or diagnose health conditions.

## 10. Technical architecture and deployment

### 10.1 Chosen stack

| Layer | Implementation |
|---|---|
| Consumer app | React Native, Expo, TypeScript; independently hosted phone-accessible application |
| Public website / business dashboard | Next.js, TypeScript; separate deployment |
| Backend (required) | FastAPI, Python, Pydantic, Uvicorn; modular monolith |
| Persistence | Supabase-managed PostgreSQL, SQLAlchemy 2.x, Alembic migrations |
| Access control | FastAPI enforced roles and scoped demo plan tokens; Supabase Auth if needed for business accounts |
| AI | OpenAI-compatible provider adapter (section 9), provider selected by configuration |
| Styling | Replaceable design tokens and UI primitives; Tailwind on web, NativeWind or RN styles on mobile |
| Tests | Pytest, HTTPX/FastAPI test client, frontend typechecks and component/flow tests |
| Hosting (provisional) | Railway backend, Supabase DB, Vercel website, Expo web hosting + Android EAS build if feasible |
| Version control | Git monorepo; local commits, GitHub remote only when authorized |

Pin compatible dependencies via lockfiles or exact resolved versions. Avoid unnecessary microservices, agent frameworks, vector databases and queues. Add pgvector only if a tested retrieval requirement justifies it. The choice of hosting is provisional; document any change in the deviation log. No account, billing or native distribution is assumed to exist.

```mermaid
flowchart LR
  A[Expo consumer app] --> API[FastAPI REST API]
  B[Next.js public site and business dashboard] --> API
  API --> M[Deterministic services]
  M --> D[(PostgreSQL)]
  API --> L[AI provider adapter]
  L --> P[Configured OpenAI-compatible endpoint]
  M --> G[Privacy-filtered aggregates]
  G --> API
```

### 10.2 Repository layout

```text
ciclolocal/
├── spec.md
├── AGENTS.md
├── README.md
├── .gitignore
├── .env.example
├── docs/
│   ├── WORK_LOG.md
│   ├── SPEC_DEVIATIONS.md
│   ├── API.md
│   ├── DATA_DICTIONARY.md
│   └── TEST_RESULTS.md
├── apps/
│   ├── mobile/
│   │   ├── app/                  # thin routes
│   │   └── src/{features,domain,api,ui,theme,i18n}/
│   └── web/
│       ├── app/                  # thin routes
│       └── src/{features,domain,api,ui,theme,i18n}/
├── packages/
│   └── api-client/               # shared typed API contract/client if useful
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── models/
│   │   ├── services/
│   │   └── ai/
│   ├── alembic/
│   ├── tests/
│   ├── Dockerfile
│   └── requirements.txt
└── data/seed/                    # versioned fictional fixtures
```

Create directories as needed, not empty architecture for its own sake. Provide exact install, seed, migration, test, run and deploy instructions in README. Use generated OpenAPI types or a single documented API contract; avoid independently drifting frontend interfaces.

### 10.3 API contract

Prefix business endpoints with `/api/v1`. Version contract changes and update docs and clients together. FastAPI `/docs` and `/openapi.json` support development.

| Method | Route | Purpose |
|---|---|---|
| GET | /health | Process health check |
| GET | /ready | Database readiness (no secret detail) |
| GET | /api/v1/products | Search sample listings |
| POST | /api/v1/chat | Validated AI preference extraction or explanation |
| POST | /api/v1/guide | Reviewed guidance and source-attributed catalogue and community discovery |
| GET | /api/v1/listings/{listing_id}/price-history | Dated price observations for a visible offer |
| POST | /api/v1/recommendations | Deterministic product matching |
| POST | /api/v1/plans | Persist consumer plan; return opaque ID |
| GET | /api/v1/plans/{id} | Retrieve authorized saved plan |
| POST | /api/v1/demand | Record explicitly opted-in signal, idempotently |
| DELETE | /api/v1/demand/{id} | Withdraw authorized contribution |
| GET | /api/v1/analytics/demand | Suppressed aggregates only |
| GET | /api/v1/materials | Search material records |
| GET | /api/v1/suppliers | Search sample suppliers |
| POST | /api/v1/sourcing | Compare eligible material lots |
| POST | /api/v1/production-plans | Persist proposed sourcing plan |
| GET | /api/v1/production-plans/{id} | Retrieve authorized sourcing plan |

Return structured errors with a machine-readable code and localized message. Enforce role-based access, server-side validation, ownership and unguessable scoped plan tokens; IDs alone are not authorization. Never expose raw demand records. Persist plan data in PostgreSQL, not only browser state; do not store raw AI conversations. Public demo users may use fictional profiles and scoped demo sessions. Keep business analytics read-only for demo accounts except scoped sourcing plans. Restrict CORS to configured origins; do not allow unrestricted credentialed requests.

### 10.4 Deployment requirements

- Backend: containerized FastAPI, bind `0.0.0.0` and hosting `$PORT`; use `DATABASE_URL` from secret configuration. Run migrations as an explicit deployment step and seed fictional data idempotently. Use a managed DB connection suitable for the runtime. Do not recreate/reset shared DB on startup. Provide health/readiness checks.
- Web: independently deployed Next.js public site with business dashboard and app link; configure public API URL at build/runtime as appropriate. Mobile: deploy independently hosted Expo web application with functional phone workflows, and provide Android EAS APK if feasible. Confirm organizer acceptance of the phone deployment method; a responsive landing page alone does not qualify.
- Distinct public HTTPS URLs for mobile app, website and API. No dependence on local server, developer laptop, LAN IP or Expo development tunnel at judging. Verify in a fresh browser on a phone off the development network; save and retrieve results after reload.
- Backend secrets: `DATABASE_URL`, `AI_API_KEY`, optional auth credentials; nonsecret settings: `AI_BASE_URL`, `AI_MODEL`, `AI_ENABLED`, `ALLOWED_ORIGINS`, `DEMO_MODE=true`, `APP_ENV`. Frontend public settings contain API origin and only public auth configuration if required. Never bundle a database connection string, service-role key or AI key in mobile/web.
- Provide `.env.example` with placeholders, documented deployment commands and exact tested URLs. Use safe startup validation and friendly fallback if optional AI is not configured. If deployment credentials are unavailable, record what remains blocked, not a fabricated URL.
- Deployment costs, service limits and account availability must be checked by the team; no paid services are assumed. Deploy an early vertical slice before expanding scope.

## 11. Data model and dictionary

### Published market evidence

The business dashboard presents published research, eligible retail observations and released consenting consumer demand independently. Published research stores a documented geography, reference period, source and link, verification date, units and currency where applicable, a verification state and relevant limitations. Unknown fields remain nullable. Supplier and programme leads carry confirmation requirements. Population, sanitation and trade statistics are contextual indicators. Individual demand data remains private.

The live workspace loads all eligible source-attributed evidence for the selected country. Retail and demand filters continue to apply to their respective streams. The economics and trade, procurement, material sourcing and opportunities views expose source-level coverage gaps. A configured AI assistant may select reviewed evidence and must provide a deterministic answer and citations when assistance is unavailable. Noncommercial source material is available only in an explicitly configured prototype. [Regional coverage, evidence and importer](docs/REGIONAL_MARKET_RESEARCH.md)

All records are fictional. IDs remain strings; timestamps ISO 8601; local timezone America/Costa_Rica; currency CRC; prices nonnegative. `null` means unknown, never zero or false. Records include `is_sample=true` and source/verification date where applicable.

| Entity.field | Type / unit | Required | Meaning / missing behavior |
|---|---|---|---|
| Region.id, name | string | yes | Coarse geographic label |
| Product.id, name | string | yes | Catalogue identity |
| Product.category | enum | yes | disposable_pad, reusable_pad, other |
| Product.absorbency | enum/null | no | light, moderate, heavy, unknown; preference descriptor, not clinical claim |
| Listing.id, product_id, region_id | string | yes | Listing and references |
| Listing.price_crc | integer/null | no | Pack price; unknown excludes confirmed affordability |
| Listing.pack_quantity | integer/null | no | Units per pack; unknown prevents unit comparison |
| Listing.stock_units | integer/null | no | Unknown not zero; stale stock not current |
| Listing.access_type | enum | yes | retail, subsidized, donated |
| Listing.verified_at | timestamp/null | no | Missing means unverified |
| Plan.id | string | yes | Opaque ID |
| Plan.preferences | JSON | yes | Minimal sample preferences; nullable budget/care fields |
| Plan.result | JSON | yes | Matching snapshot and reasons |
| Plan.created_at | timestamp | yes | Save date |
| DemandSignal.id, plan_id | string | yes | Unique, idempotent source reference; internal only |
| DemandSignal.region_id, category | string/enum | yes | Coarse demand bucket |
| DemandSignal.quantity | integer/null | no | Requested units if known; otherwise count requests only |
| DemandSignal.matched | boolean/null | no | Unknown excluded from match-rate denominator |
| DemandSignal.consent_at | timestamp | yes | Explicit opt-in timestamp |
| MaterialLot.id, supplier_id | string | yes | Traceable sample lot |
| MaterialLot.composition, role | string/null | no | Missing prevents eligibility |
| MaterialLot.origin | enum | yes | new, pre_consumer_surplus, recycled, unknown |
| MaterialLot.review_status | enum | yes | eligible, pending, rejected |
| MaterialLot.quantity, unit | number/string or null | no | e.g. kg or m²; missing prevents quantity match |
| MaterialLot.unit_price_crc | number/null | no | Unknown prevents complete cost estimate |
| MaterialLot.verified_at | timestamp/null | no | Missing means unverified |
| SourcingPlan.id, lot_ids | string / string[] | yes | Selected sample lots |
| SourcingPlan.estimated_cost_crc | number/null | no | Null if incomplete estimate |

Sample source: team-generated fictional fixtures, not actual stock, suppliers or community requests. Retain original IDs and link suspected duplicates for review instead of deleting originals. Proposed staleness threshold: 30 days for sample inventory and material availability; configurable and not a real-world verification standard.

## 12. UX / screens

**Consumer app:** language → location, budget and product interests → ranked options → access plan → saved plans. The guide is optional, as is the separate consent prompt. Advanced travel distance defaults to a configurable 25 km from a resolved settlement center. Understand it as a straight-line estimate. Keep manual fallback and low-bandwidth text-first access.

**Website:** mission, evidence and SDG target, how it works, app launch link, limitations, demo mode and business dashboard.

**Business dashboard:** overview → regional demand table → opportunity detail → material comparison → saved sourcing plans. Clearly label simulated data; display accessible tables alongside any charts.

Design: respectful, neutral menstrual care language; Spanish-first; readable contrast; no shame or sustainability pressure; no mandatory login for basic information. Sample plan retrieval may use an anonymous scoped token.

### 12.1 Replaceable frontend design (mandatory architecture)

The initial design is a provisional, functional shell. Do not embed a permanent brand identity or tightly couple layout to product logic. A later designer or agent must be able to replace the visual design without rewriting FastAPI, database schemas, AI integration, API client, feature state or core workflows.

- Separate `domain/` (types and pure helpers), `api/` (transport/DTO mapping), `features/` (controllers, hooks, validation and workflow state), `ui/` (presentational components) and `theme/` (semantic tokens). Thin routes compose views and feature controllers; keep core business rules on the server. Do not put network calls or product matching rules inside buttons/cards/visual primitives.
- Use centralized semantic tokens for colors, typography, spacing, radii, elevation, breakpoints and motion. Web can use CSS variables + Tailwind semantic aliases; mobile can use an RN theme object/NativeWind aliases. Do not hardcode brand colors or typography throughout feature modules. Keep logos, illustrations and icons in replaceable asset/component modules. Keep translations outside components.
- Define reusable accessible primitives: Button, Input, Select, Card, Badge, Dialog/Sheet, LoadingState, ErrorState, EmptyState and chart/table wrappers. Feature-specific views receive data and callbacks through typed props. Responsive layout is replaceable; keep semantic navigation and accessibility independent of style.
- Keep fixture data, API integration, validation and authorization separate from mock UI. Do not use hardcoded sample values in presentation components; load from fixtures/API. Include loading, empty, error, unknown, success and offline/retry states in all core views.
- Write a short `docs/UI_GUIDE.md` explaining where to change theme, fonts, assets, component variants and layouts. No need for a large design system or Storybook for the hackathon.
- Acceptance: demonstrate changing a theme token and swapping at least one presentational component/layout without modifying backend/API contracts or feature controllers; rerun typechecks and core workflow tests. Future design replacement must preserve functionality and accessibility, not necessarily the original visual structure.

## 13. Privacy, ethics and safety

- Do not retain real personal, health, precise location or payment data in the hackathon demo. Type-ahead name queries are transient. The optional device action sends a rounded position only to suggest a public locality. It requires foreground permission and never writes coordinates to plans, analytics or logs. Country and public locality identifiers can be kept in a plan.
- Use separate optional consent for analytics; minimize collection, provide deletion instructions and define retention before pilot.
- No sale of personal menstrual data, no targeted health advertising, no individual manufacturer access.
- No diagnosis, treatment or guaranteed product suitability. Provide reviewed education and refer health concerns to qualified local care.
- No claims that recovered materials are safe without qualified review and product testing. Do not collect used menstrual products for reuse.
- Preserve user choice, including disposable options; never condition aid on analytics consent or reusable product adoption.
- Prior to pilot, review Costa Rican privacy, product, labor, procurement and consumer-protection requirements with qualified local advisers.

## 14. Business model

Free consumer access, paid operational value for commercial/institutional customers (B2B2C).

| Revenue stream | Customer | Priority |
|---|---|---|
| Material sourcing and demand dashboard subscription | Manufacturers/distributors | Primary hypothesis |
| Procurement coordination or transaction fees | Institutional buyers/suppliers | Secondary hypothesis |
| Surplus material traceability/reporting | Textile businesses | Future hypothesis |
| Sponsored access and bulk distribution contracts | Corporations/NGOs/institutions | Future hypothesis |

Illustrative scenario from discussion: 40 paying businesses × USD 49/month = USD 1,960 monthly subscription revenue; USD 20,000 monthly marketplace volume × 5% = USD 1,000 monthly transaction revenue; combined USD 2,960/month or USD 35,520 annualized gross platform revenue, before expenses. Not a forecast, traction, local price validation or profit. Marketplace volume is not platform revenue. Avoid charging for both sides of the same transaction without transparent pricing.

Validate buyer willingness to pay, measurable sourcing savings, recurring demand, acquisition costs, retention, platform operating costs, logistics and partner incentives. Protect the free consumer service regardless of commercial participation. Do not assume waste-recovery savings until screening and transport costs are included.

## 15. Success metrics

| Metric | Definition |
|---|---|
| Affordable match rate | Plans with at least one confirmed suitable in-budget option / eligible plans |
| Unmatched request rate | Unmatched opted-in requests / requests with known match status |
| Plan completion | Successfully saved plans / started plans |
| Sourcing cost difference | Comparable eligible landed-cost baseline minus selected estimate |
| Material recovery | kg of documented surplus actually diverted and used (pilot only) |
| Disposable displacement | Estimated or measured avoided units, with explicit baseline and assumptions (pilot only) |
| Business value | Sourcing time/cost saved and paying partner retention (pilot only) |

Demo measures workflow correctness, not achieved social or environmental impact. Reusable product impacts depend on use, lifespan and washing; avoid double-counting recovered textiles and displaced products.

## 16. Testing and acceptance

| Test | Input / action | Expected outcome |
|---|---|---|
| Normal consumer | Sample budget, category, region | Ranked suitable options; saved plan retrieved after reload |
| Missing data | Unknown price/stock/care access | Explicit unknown; no falsely affordable or confirmed result |
| Failure | Simulated save/network error | Draft retained, retry offered, no success message |
| Preference | Disposable only | No reusable-only recommendation |
| No match | Budget below all verified options | Honest no-match, optional community alternatives |
| Privacy | Decline analytics | Plan still saved; no demand signal |
| Small cohort | Fewer than 10 sample requests | Suppressed aggregate |
| Duplicate | Retry same demand contribution | Count once |
| Material safety | Unreviewed/rejected lot | Not recommended for manufacturing |
| Stale listing | Verification date exceeds threshold | Flag as outdated |
| AI failure | Invalid response / unavailable API | Deterministic fallback |
| Provider portability | Custom mock base URL/model; no native tools | Adapter uses configured endpoint; validates results |
| AI disabled | No API key, AI_ENABLED=false | Entire core workflow works |
| UI replacement | Change theme and replace one view | Core workflow and API contracts unchanged |
| Business persistence | Select eligible lots and save | Retrieve sourcing plan after reload |
| Accessibility | Phone, keyboard, screen reader, contrast | Core task usable with clear labels/focus |
| Deployment | Fresh phone browser, off team network | Both deployed URLs work independently |

Record actual observed results and evidence separately; none of these tests have been executed by this specification.

## 17. Hackathon delivery plan

1. Initialize/preserve Git, establish agent logs, scaffold architecture and freeze core schema; seed fictional fixtures; build consumer matching and save/retrieve first.
2. Deploy consumer app and public site early; verify independent phone access.
3. Add optional demand signals and privacy-filtered dashboard; seed sufficient synthetic cohorts.
4. Build material comparison and sourcing-plan persistence.
5. Add configurable OpenAI-compatible AI interface after deterministic workflows work; verify fallback and provider mock tests.
6. Run required tests, document limitations, finalize evidence and pitch.

### Demo script

A sample user in Santa Cruz cannot find an affordable preferred product. The app shows the access gap and saves a plan. The user optionally contributes a synthetic request. A business dashboard shows the request only as part of a sufficiently large cohort, then compares eligible sample lots and saves a sourcing proposal. Explain the potential contribution to menstrual hygiene access under Target 6.2 and the secondary waste-reduction benefit. Manufacturing and delivery remain outside the demo.

### Submission checklist

- [ ] One team ID, project title, primary SDG 6 / Target 6.2, locality and community.
- [ ] Research table: official target/indicator, dated local evidence, affected people's views, current approaches, documented gap; separate assumptions.
- [ ] Live mobile app URL and separate public website URL, demo access instructions.
- [ ] Repository and exact version, README, sample fixtures and data dictionary.
- [ ] Normal, missing-data and failure test logs; accessibility checks.
- [ ] Sources, licenses, contributor roles, reused work and AI-use credits.
- [ ] Known limitations, privacy boundaries, fallback captioned demo or text, final submission timestamp.

## 18. Open decisions and validation

- Confirm brand name, pilot locality and hosting accounts with team; FastAPI and configurable OpenAI-compatible AI are required. Initial frontend visual design remains provisional.
- Validate local product access barriers and sourcing challenges with published evidence and ethical partner consultations; no interviews are claimed here.
- Determine whether NGOs, manufacturers or institutional buyers are the strongest first paying segment.
- Obtain actual material quotes, qualification requirements, transport costs and customer feedback.
- Verify whether aggregation can produce useful signals without excluding small or underrepresented communities; complement app data with partner-led evidence.
- Decide pilot data governance, retention, human review, accessibility and support responsibilities before launch.

## 19. Reference starting points

- KDubHacks — https://kdubhacks.com/
- Uploaded *Hackathon — SDG Business Build Guide — Reference*, pp. 1–5, 10, 16–18 (requirements, target, testing and judging).
- United Nations Goal 6 (primary) — https://sdgs.un.org/goals/goal6
- United Nations Goal 12 (supporting) — https://sdgs.un.org/goals/goal12
- UN indicator metadata — https://unstats.un.org/sdgs/metadata/
- UNICEF menstrual hygiene products — https://www.unicef.org/supply/menstrual-hygiene-products
- UNICEF reusable pad technical specifications — https://www.unicef.org/supply/documents/technical-specifications-reusable-menstrual-pads
- Costa Rica INEC — https://inec.cr/

This spec reflects the team's latest concept and proposed implementation choices, not a new independent verification of the research sources. The final evidence submission must include checked citations, dates, methods and limitations.

## 20. Agent continuity and definition of done

Follow `AGENTS.md` on every task. All agents must record what they are doing, how they are doing it, decisions, test results, remaining work and handoff instructions in `docs/WORK_LOG.md`. Every deviation from this specification belongs in `docs/SPEC_DEVIATIONS.md` with rationale, impact and status. Do not silently update the spec to conceal a deviation. Work is complete only when implementation, tests, docs, actual limitations and local Git state are accurately reported.
