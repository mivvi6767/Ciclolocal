# CicloLocal API v1 · contract 1.16.0

## Canonical grouping and guided search

- `GET /api/v1/products?group_by_product=true` pages canonical products, with the representative in `listings` and complete matching `variants[].offers` in `products`. The representative follows the selected sort. Default paging retains one entry per offer in `listings` and groups the current page in `products`. Grouped and flat cursors are mode-specific.
- `POST /api/v1/recommendations` and reopened plan snapshots add `products`. Each canonical product appears in its highest-priority result section. Per-offer reasons and conditions remain in `options`. Existing flat priority arrays remain compatible. Each listing also exposes `canonical_variant_id` alongside the original variant and offer identifiers.
- `GET /api/v1/listings/{listing_id}/price-history?limit=20` returns at most 40 original-scope price observations in reverse date order, with currency, amount, price type and correction flag. The visibility rules for the current offer apply to history. The preview and commercial catalogue are separate.
- `POST /api/v1/guide` accepts optional `access_area` and `budget_input`. It returns `search_status`, `ai_status`, grouped `recommendations` and eligible `community_programs` for recognized search intent. Missing or ambiguous location and budget inputs receive clarification states. Existing reviewed cards and prototype examples remain available. The guided lookup shares the standard catalogue matcher and verified community directory.


FastAPI exposes [the versioned OpenAPI document](../packages/api-client/openapi.json). [The shared API client](../packages/api-client/src/index.ts) reads generated TypeScript types. Use `Accept-Language: es` or `en` for localized API errors. The operator configures the dataset. The demo preserves the 1.4 workflows. Live provides reviewed catalogue, community and market evidence, private plans and partnership inquiries.

## Endpoints

Contract 1.8 adds an opt-in consumer prototype projection. `is_prototype` identifies a preview response or listing. Listing evidence can expose `requires_review`, `commercial_reuse_status` and dated `published_online_availability` plus `published_online_orderable` where a publisher supplies a separate purchase-availability flag. The guide accepts optional `country` and returns catalogue examples from the preview dataset. The community response adds unconfirmed `suggested_programs`. The existing public dataset scope values and commercial routes are preserved. [Prototype scope and provenance](PROTOTYPE_INGESTION.md)

Contract 1.7 adds submitted locality resolution and an independently licensed OpenStreetMap geographic layer. It preserves the existing product, price and branch fields. [OpenStreetMap operations](OPENSTREETMAP.md)

Contract 1.6 adds scoped branch links, geographic filters, distance in kilometres, approved distribution sites and coarse geographic coverage. For new requests and nullable fields, see [geography](GEOGRAPHY.md).

| Method and path | Body / query | Authorization | Result |
| --- | --- | --- | --- |
| GET /health | — | public | Liveness |
| GET /ready | — | public | Database, schema and fixture readiness |
| POST /api/v1/demo/session | role | public in demo mode | Legacy scoped demo session key |
| POST /api/v1/sessions | role | public | Session for the server's dataset scope |
| GET /api/v1/products | Catalogue, country, locality and budget filters below | public | Projected listings, scope and next cursor |
| POST /api/v1/localities/search | country, query | public | Up to eight named public localities |
| POST /api/v1/localities/submit | country, query | public | Canonical locality, status, provider and optional OSM attribution |
| POST /api/v1/localities/reverse | country, latitude, longitude | public | Approximate public locality or null |
| POST /api/v1/localities/google | country, query, session_token | public, live with configured provider | Transient Google suggestions or disabled/unavailable status |
| POST /api/v1/localities/google/resolve | country, id, session_token | public, live with configured provider | Confirmed independently matched public locality or null |
| POST /api/v1/retailer-locations/search | Country, optional area, center, radius and limit | public | Documented branches and separate OSM mapped places, distance-sorted when measured |
| GET /api/v1/retailer-locations/osm-export | country | public in live mode | Active ODbL map layer as GeoJSON |
| POST /api/v1/retailers/nearby | country, locality_id, radius_km | public, live with configured provider | Transient Google Maps store suggestions with unknown stock |
| GET /api/v1/community-resources | country, locality_id | public | Approved, active and recently verified programs for the area |
| POST /api/v1/partnership-inquiries | name, organization, email, country, partner_type, message, consent | public in live mode | Receipt only |
| POST /api/v1/chat | message | public in demo mode | Legacy fictional prompt extraction or manual fallback |
| POST /api/v1/guide | message, optional product_context | public | Localized guide cards, product context and mode |
| POST /api/v1/recommendations | preferences | public | Confirmed, over-budget, verify-first and community groups |
| POST /api/v1/plans | client_request_id, preferences | consumer session | Saved snapshot and plan key |
| GET /api/v1/plans/{plan_id} | — | consumer plan key | Saved snapshot and optional consent receipt ID |
| POST /api/v1/demand | plan_id, consent=true | demo consumer plan key | Idempotent contribution receipt |
| DELETE /api/v1/demand/{signal_id} | — | associated consumer plan key | 204 |
| GET /api/v1/analytics/demand | period in YYYY-MM | business session | Region/category groups for one fixed month |
| GET /api/v1/analytics/overview | mode, country, region, category, start and end month | business session | Released market metrics, source evidence and opportunities |
| POST /api/v1/analytics/assistant | filters and question | business session | Reviewed evidence answer and next step |
| POST /api/v1/reports | client_request_id, filters, purpose and optional opportunity_id | business session | Server-computed report and scoped recovery key |
| GET /api/v1/reports | — | authoring business session | Recent report summaries |
| GET /api/v1/reports/{report_id} | — | authoring business session or report key | Saved snapshot |
| GET /api/v1/materials | optional material role | business session | Dated fictional lot records |
| GET /api/v1/suppliers | optional region_id | business session | Fictional suppliers |
| POST /api/v1/sourcing | opportunity, material_role, quantity, unit, budget_crc | business session | Eligible, verify-first and excluded lots |
| POST /api/v1/production-plans | sourcing inputs, client_request_id, lot_ids | business session | Saved proposal and proposal key |
| GET /api/v1/production-plans/{plan_id} | — | proposal key | Saved proposal |

Catalogue, recommendation, session and saved-plan responses carry `dataset_scope` and `is_sample`. The live catalogue has no fictional regions. `country_code`, `locality_id` and `coverage_scope` identify geographic evidence. `price_amount`, `unit_price_amount` and fees are decimal strings paired with original `currency`. Options add `total_amount` and `pack_subtotal_amount`. The old CRC fields still work for whole original CRC. `menstrual_kit` is an additive category. Live budget matching compares same-currency totals. An unknown fee or unverified tax prevents a confirmed payable total. Online/chain records cannot confirm branch stock. No live demonstration fallback is used.

A header uses `Authorization: Bearer <key>`. Only the creation response contains a plan key. Authorization scopes consumer plans, proposals, demo roles and demand receipts. Keep successful responses containing keys private. The server records key hashes and uses the submitted owner session key to derive the same scoped plan key on an idempotent creation retry. Reuse the same `client_request_id` for the same body after an uncertain save. Changed inputs require a new ID.

Error shape is `{"error":{"code":"invalid_input","message":"Revisa los datos ingresados."}}`. Common codes include `unauthorized` (401), `forbidden` (403), `not_found` (404), `conflict` (409), `too_large` (413), `invalid_input` (422) and `unavailable` (503). Invalid plan keys and missing plans share a 404. Writes are limited to 16 KiB request bodies. The two AI endpoints share an in-process allowance for 30 provider-assisted requests per minute. At the limit they return their ordinary no-key responses. Configure edge rate limiting before broadly exposing write routes.

The API only serves sample routes when `DEMO_MODE=true`. Browser origins use an exact allowlist. Cross-origin requests never use cookies. Plan responses use `Cache-Control: no-store`.

## Catalogue extension

Version 1.1.0 implements the [catalogue addendum](CATALOGUE_SPEC.md) on the existing route prefix. All original listing keys and category values remain. Added category values are `tampon`, `menstrual_cup` and `period_underwear`. Added demo region is `sample-tamarindo`. `region_id` can be null for an unknown or online coverage area. Existing listing IDs and legacy `product_id` values survive migration. The additive `canonical_product_id` identifies the normalized product across offers.

- `q` accepts up to 100 characters and matches accent-insensitive words across the product names, category, brand, variant label and retailer. Filters combine with AND. `max_price_crc` filters for a current dated pack price up to the limit. It excludes unknown or noncurrent prices and does not estimate a delivered total. `availability` describes the last stock observation.
- Sort values are `id` (default), `price_asc`, `price_desc`, `unit_price_asc` and `newest`. Unit-price sorting groups by category and unit kind. Price sorts place current priced items ahead of unavailable price values in their group. Listing ID breaks ties. `limit` is 1–100 with a default of 100. Send `next_cursor` as the next page's `cursor` with the same filters and sort. Unknown filters, invalid cursors and mismatched filter cursors return 422. Cursors apply to the current ordered data.
- `price_crc` and `verified_at` project the selected price observation and its timestamp, and `pack_quantity` comes from the variant. Additive fields include `variant_id`, `brand`, `retailer_name`, `variant_label`, `reusable`, `unit_kind`, `unit_price_crc`, `availability`, `stock_observation_status`, `price_observed_at`, `availability_observed_at`, `price_status`, `observation_id`, `price_type`, `promotion_expires_at`, `conditions`, `pickup_available`, `pickup_notes`, `source_label`, `source_url`, tax inclusion and delivery or mandatory fees. Decimal unit prices serialize as strings and are rounded only for display.
- Price statuses are `current`, `stale`, `unverified`, `unknown`, `conditional` and `expired`. Price and stock age are evaluated independently using `STALE_DAYS`. Expired promos do not replace an available nonexpired observation. When an expired offer is the sole observation, it is shown with the expired status. Registered corrections supersede their linked record for the current projection and retain both observations internally.
- Recommendations accept optional `category`. Existing category-less `disposable` and `reusable` preferences keep their original pad matching. With an explicit category, the same preferences restrict reusability. Pack subtotal and payable total are separate. Taxes, mandatory fees and any required delivery fee must be known for a confirmed budget match. Location, stock, freshness, conditions and reusable care must also qualify. Unknowns stay in the verification group.
- Saved plans preserve the observation ID, price, dates and conditions in their snapshots. Reads add `snapshot_stale` when a previously confirmed result or the whole plan is outdated. Old plans remain readable. Existing plan-creation idempotency keys keep their original meaning when no explicit category was selected.
- The dashboard adds global `catalogue_coverage` for sample listing count, observed prices and current prices. Demand stays independently scoped and suppressed. Catalogue coverage is separate from evidence of demand.

The server selects demo scope and approved fictional sources. There is no public import route or research scope parameter. Import and source operations are documented in [README](../README.md). Item-level history and export are deferred to P1.

## Regional discovery and education in 1.2.0

- POST `/localities/search` accepts `country` (BZ, GT, HN, SV, NI, CR or PA) and a name `query` up to 100 characters. It returns an array of public `id`, `name`, `division` and `country` values. Search ignores accents and accepts a comma followed by a province or department. The gazetteer covers public named settlements. [Reference data](../data/reference/README.md)
- Recommendations and plan creation accept `access_area` with `country`, one of optional `locality_id` or `query`, and optional whole-number `radius_km` of 1–500 when a locality is specified. Existing clients may continue sending `region_id`. Regional coverage reports `resolved`, `country`, `ambiguous` or `unverified`, the resolved locality, sample regions and an optional exact pilot anchor. An empty set of sample regions means that nobody recorded fictional offers in the requested area. A country-only Costa Rica search covers the pilot. Without a radius, a named locality matches its own demo region. Radius comparison uses straight-line distances between settlement centers.
- The catalogue also accepts `country`, `locality_id` and `radius_km` and returns `coverage`. Use the locality POST for name lookup, then send the public ID to the catalogue GET. Recommendation and catalogue responses expose `budget_estimate` when a budget in the newer format was supplied. A catalogue `budget_amount` and `budget_currency` pair filters by priced packs. Recommendation `budget_input` takes a decimal `amount` with up to two decimal places and a `currency` of BZD, GTQ, HNL, USD, NIO, CRC, PAB, MXN, CAD or EUR. Legacy CRC-only budgets remain valid. Non-CRC conversions use a dated reference snapshot and return decimal CRC amounts plus the source date and URL. Listing and payable prices are in CRC.
- A recommendation `cost_basis: "one_pack"` compares one retail pack including known required charges. It cannot be combined with `quantity`. Legacy requested-quantity comparisons are preserved. The catalogue, recommendations and demand contract add `menstrual_disc` and `pantyliner`. Variants may use `disc` and `liner` unit kinds.
- Saved plans replace a successfully resolved name query with its public locality ID and retain the resulting coverage and budget snapshot. An unverified or ambiguous locality must be resolved before saving. In 1.4, consent uses the exact pilot anchor or a known coarse administrative division. Quantity is null for one-pack comparisons.
- POST `/guide` accepts a question up to 600 characters and an optional category as `product_context`. It returns one or more `cards`, each with `title`, `body` and a `source` with title and URL. The returned context can be sent with a follow-up. `mode` is `guidance` without provider selection or `assisted` after a validated provider selection. Questions are handled transiently. A provider, if configured, sees only fixed topic and product values and reviewed guide IDs and titles. Localized guidance remains available when a provider is disabled, unavailable or returns invalid output.

## Decision boundaries

Pack affordability uses one retail pack in the current app or the whole number of packs required for a legacy quantity request. A current listing, known relevant constraints and a budget are necessary for a confirmed match. Reusable results require an explicit answer about care access. Missing or stale availability, unknown price, and unknown delivery or preference fit remain visible with reasons.

Material comparison uses compatible weight or area units. Estimates include the requested amount and recorded freight, handling and screening charges. Proposals with multiple selected lots split the requested quantity across the lots, with fixed charges per lot. An incomplete estimate remains `null`. A sourcing opportunity must reference a reported cohort.

Demand periods use Costa Rica calendar months. The API returns exact disjoint region/category buckets and supports a single period parameter. The browser filters returned rows without computing totals. Sample baselines and sealed releases are fixed snapshots. Groups below 10 requests are represented by suppressed placeholders with null counts. Reports carry no receipt IDs, plan IDs, raw requests or transcripts.

## Consumer discovery in 1.3.0

- POST `/localities/reverse` uses the bundled gazetteer. It returns only names, a locality ID and country for the nearest named place in the country within 15 km, or null. The client rounds a position and waits for the user to confirm the locality. Locality IDs remain canonical across providers.
- POST `/localities/submit` accepts an explicitly submitted public locality name. The configured Nominatim adapter returns an attributed canonical locality when independently matched. Local resolution is available with the geocoder disabled or unavailable. Recommendations can include `coverage.location_provider=osm` after a submitted lookup. The autocomplete endpoint uses the local index.
- Branch search additionally projects `mapped_places` and `osm_attribution`. Set optional `mapped_kind` to filter map results by category. A mapped place carries an OSM object type and ID, country, category, optional address/locality, coordinates, precision, source and dates. When measured, distance is in kilometres. Map results have no stock or verified services. Independently documented branches remain in `branches`. The live-only GeoJSON export provides the complete active OSM layer per country under ODbL 1.0.
- `coverage.distance_available` tells consumers whether locality coordinates are available. The client supplies its configurable default radius of 25 km for locality searches. Omitted `radius_km` retains the API's exact-locality behavior. Unresolved names use no invented distance or coverage. Country-only search remains available.
- Recommendations and plan creation accept `categories`, an optional list of up to eight category codes, or the legacy `category`. Catalogue accepts `categories` as repeated query parameters. Results match any selected category. Preferences can also supply `reusability` for a reusable-only or disposable-only filter independent of category. Snapshot and retry canonicalization preserve existing clients. Consented multi-category plans contribute once to the broad `either` category.
- `free_only` limits results to offers with a known applicable total of zero, including conditional offers clearly marked for verification. It accepts a zero or missing budget only. A blank or omitted budget leaves prices visible without an affordability decision. Catalogue budget ceilings otherwise continue to apply to current pack prices. Recommendations apply the budget to the payable total.
- `display_currency` is separate from the budget. Responses with it include `display_price` giving the selected currency, decimal rate from CRC, reference date and source where available. Listings retain `currency: "CRC"` and their original amounts. A missing display conversion returns `rate_from_crc: null`. A missing budget conversion returns `budget_conversion_unavailable: true` and leaves original offers visible without applying the unavailable comparison. A free-only search can still use zero without an exchange rate.

## Market intelligence in 1.4.0

Recommendations add `discovery_outcome` alongside the legacy outcome. Consumer preferences may use `discovery_channel: "assistant"` for the guide-to-search path. The existing demand POST alone confirms consent and handles equivalent retries. Both paths write through the same service. See [consent and reporting rules](MARKET_INTELLIGENCE.md).

`GET /analytics/overview` returns the applied filters and scope, disjoint released counts, outcome and budget partitions, supply observations and ranked opportunities. Month bounds are inclusive `YYYY-MM` values. Totals describe released records. Unsupported or withheld metrics are null. The mode parameter selects one data source. A missing live feed remains empty.

The assistant classifies a question up to 500 characters and returns text, basis, suggested action and sources. With eligible evidence, the configured provider can write an answer under the market analyst skill. Provider failure keeps the reviewed answer. The route has a per-process request allowance and may return 429. Private demand signals and consumer text are unavailable to the assistant.

Report creation is idempotent under the existing session and client request ID rules. Report snapshots include the server-applied filters and computed evidence. Other sessions cannot list or read a report through its ID alone. The separate production-plan endpoints preserve existing sourcing keys.

## External research observations

The research archive uses the existing prototype catalogue contract. `GET /api/v1/products?country=GT&group_by_product=true` returns imported offers under unique products and their variants when the prototype is enabled. A price without an observation date returns `price_status: "unverified"` and `price_observed_at: null`. The amount and retailer source URL remain available for browsing. Confirmed budget filters exclude these amounts. Price history retains the undated observation. Held offers and private programme leads stay outside consumer responses. [Import evidence](RESEARCH_IMPORT.md)

## Market intelligence extensions

`GET /api/v1/analytics/overview` adds retailer assortment, price freshness, canonical variant comparisons, median released budget bands, affordability comparisons and geographic coverage. The geographic coverage layer uses public locality positions. Existing report snapshots remain readable with defaults for the additional fields.

`GET /api/v1/analytics/export` accepts overview filters and returns UTF-8 CSV with the same business session requirement, release thresholds and rate limit. `GET /api/v1/reports/{report_id}/export` accepts the saved report's owner session or valid recovery key. Both omit withheld values and individual events. Report creation also accepts `category`, `affordability` and `pricing`.

The market assistant accepts `assist: false` for a reviewed evidence response without a provider call. `ai_status` indicates `ready`, `assisted`, `unavailable` or `no_evidence`. Existing callers that omit the flag may request optional enrichment as before. An empty evidence selection returns immediately.

## Published country research in 1.10.0

`GET /api/v1/analytics/overview` adds the optional `research` array. Each row identifies the country, geography, evidence type, stable source code, bilingual label and notes, verification date, source URL, reference period and limitations. Numeric rows include an exact decimal string, unit and relevant currency. Dated series retain earlier observations. Unknown dates and values are nullable. Entries with `verification: "lead"` need commercial or operational confirmation.

The country selector scopes research. Locality, product category and monthly filters continue to scope observed retail and released consumer evidence. Research uses the published reference periods. The array is empty in the fictional demo and in the absence of eligible live sources. Noncommercial entries require `MARKET_NONCOMMERCIAL_RESEARCH=true` and are excluded from saved snapshots, CSV and AI provider prompts. Existing report snapshots can omit the new array.

`POST /api/v1/analytics/assistant` adds `research_sources` alongside the existing dated supply references. Published figures and programme leads remain distinguishable from recorded consumer demand. The same deterministic research and links are available when AI assistance is disabled or unavailable. [Regional coverage](REGIONAL_MARKET_RESEARCH.md)

## Demo readiness in 1.11.0

API v1 responses carry a server-generated `X-Request-ID` for correlation. The consumer guide retrieves eligible options first. On a validated model selection it can return an optional `offer_note` with a reviewed next check, the actual listing source and applicable stock or delivery caveats. The evidence-choice provider calls have an eighteen-second ceiling, at most 512 generated tokens and zero SDK retries. General guide cards remain available.

Live market overviews default to January through the current reporting month in Costa Rica. Explicit future months return `future_period` with HTTP 422. Dated product observations use the inclusive selected interval. `supply_outside_period` counts only previously publication-eligible listings excluded by the dates. `current_month` bounds live date controls and `research_preview` identifies the configured noncommercial research view. Published research keeps its own reference periods and the mapped-place layer keeps its own snapshot date.

## Fictional regional market evidence in 1.12.0

Set `MARKET_REGIONAL_DEMO=true` on the dedicated demo API to populate the existing overview and analyst views for all seven countries. The API returns sample cohorts, supply, comparable prices, and research. Synthetic research has `is_sample: true` and a null `source_url`. Published research requires a source URL. The live research importer rejects sample rows. Reports and CSV retain the existing `demo` mode, and the analyst labels the scenario as fictional.

## Market analyst evidence in 1.13.0

Demand answers include `demand_sources`, the leading threshold-qualified product categories and their released request counts. Where visible, the analyst uses the reported above-budget count to suggest a local price check. Offer citations are limited to supply, comparable pricing and explicit opportunity questions. If the provider selects a second reviewed observation, `related_text` carries it separately from the primary answer and action.

## Market analyst completions in 1.14.0

On `assist: true`, FastAPI sends the market analyst skill, classified question intent, language, reporting scope and eligible facts to the configured Chat Completions endpoint. The request has an eighteen-second ceiling subject to server configuration and an output cap of 700 tokens subject to the configured limit. The model writes the explanation and action using fact keys. FastAPI resolves the keys, rejects unknown keys and direct numerical claims, and attaches dashboard evidence. `ai_status: "assisted"` indicates an accepted draft. Failure leaves the reviewed answer. `related_text` remains in the response contract and defaults to null.

`ai_usage` is nullable. After a provider response its nullable fields contain the returned `model`, `completion_id`, `input_tokens`, `output_tokens` and `total_tokens`, when present. A rejected draft can still have usage. `assist: false` makes no provider request and returns no usage. The fields reflect the completion response. Provider billing and account history are managed by the provider.

## Market question clarification in 1.15.0

Questions without a recognized market topic return `ai_status: "needs_clarification"`, a localized prompt in `text`, empty evidence arrays and null `ai_usage`. Both `assist` modes skip evidence retrieval and the provider in this case. `no_evidence` remains the response for recognized topics with insufficient released evidence.

## Retailer area map in 1.16.0

Market overviews return optional `map_frame` with a public geographic center and zoom. An individual supply row may include a paired `latitude` and `longitude`, a public `address`, and `location_source_url`. Live point data requires an eligible, independently documented branch and retains its own source. `position_approximate: true` is reserved for illustrative fictional branches. Prices remain tied to their original listing and currency. Online offers and mapped places do not establish branch availability.

Recognized market answers include optional `filters` with the business scope used for the answer. An explicit supported locality or administrative area can refine that scope. Clarification responses leave `filters` null. Dates and business publication controls continue to apply.
