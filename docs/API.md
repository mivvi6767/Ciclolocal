# Demo API v1 · contract 1.1.0

FastAPI exposes [the versioned OpenAPI document](../packages/api-client/openapi.json). [The shared API client](../packages/api-client/src/index.ts) reads generated TypeScript types. Use `Accept-Language: es` or `en` for localized API errors. Marketplace writes and real accounts are outside this demo.

## Endpoints

| Method and path | Body / query | Authorization | Result |
| --- | --- | --- | --- |
| GET /health | — | public | Liveness |
| GET /ready | — | public | Database, schema and fixture readiness |
| POST /api/v1/demo/session | role | public in demo mode | Scoped demo session key |
| GET /api/v1/products | q, category, region_id, max_price_crc, reusable, access_type, availability, sort, limit, cursor | public in demo mode | Fictional regions, projected listings and next cursor |
| POST /api/v1/chat | message | public in demo mode | Extraction or manual fallback |
| POST /api/v1/recommendations | preferences | public in demo mode | Confirmed, over-budget, verify-first and community groups |
| POST /api/v1/plans | client_request_id, preferences | consumer session | Saved snapshot and plan key |
| GET /api/v1/plans/{plan_id} | — | consumer plan key | Saved snapshot and optional consent receipt ID |
| POST /api/v1/demand | plan_id, consent=true | consumer plan key | Idempotent contribution receipt |
| DELETE /api/v1/demand/{signal_id} | — | associated consumer plan key | 204 |
| GET /api/v1/analytics/demand | period in YYYY-MM | business session | Region/category groups for one fixed month |
| GET /api/v1/materials | optional material role | business session | Dated fictional lot records |
| GET /api/v1/suppliers | optional region_id | business session | Fictional suppliers |
| POST /api/v1/sourcing | opportunity, material_role, quantity, unit, budget_crc | business session | Eligible, verify-first and excluded lots |
| POST /api/v1/production-plans | sourcing inputs, client_request_id, lot_ids | business session | Saved proposal and proposal key |
| GET /api/v1/production-plans/{plan_id} | — | proposal key | Saved proposal |

A header uses `Authorization: Bearer <key>`. Only the creation response contains a plan key. Authorization scopes consumer plans, proposals, demo roles and demand receipts. Keep successful responses containing keys private. The server records key hashes and uses the submitted owner session key to derive the same scoped plan key on an idempotent creation retry. Reuse the same `client_request_id` for the same body after an uncertain save. Changed inputs require a new ID.

Error shape is `{"error":{"code":"invalid_input","message":"Revisa los datos ingresados."}}`. Common codes include `unauthorized` (401), `forbidden` (403), `not_found` (404), `conflict` (409), `too_large` (413), `invalid_input` (422) and `unavailable` (503). Invalid plan keys and missing plans share a 404. Writes are limited to 16 KiB request bodies. AI has an in-process limit of 30 allowed sample prompts per minute and falls back to the manual form when the limit is reached. Configure edge rate limiting before broadly exposing write routes.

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

## Decision boundaries

Pack affordability uses the whole number of packs required. A current listing, known relevant constraints and a budget are necessary for a confirmed match. Reusable results require an explicit answer about care access. Missing or stale availability, unknown price, and unknown delivery or preference fit remain visible with reasons.

Material comparison uses compatible weight or area units. Estimates include the requested amount and recorded freight, handling and screening charges. Proposals with multiple selected lots split the requested quantity across the lots, with fixed charges per lot. An incomplete estimate remains `null`. A sourcing opportunity must reference a reported cohort.

Demand periods use Costa Rica calendar months. The API returns exact disjoint region/category buckets and supports a single period parameter. The browser filters returned rows without computing totals. Sample baselines and sealed releases are fixed snapshots. Groups below 10 requests are represented by suppressed placeholders with null counts. Reports carry no receipt IDs, plan IDs, raw requests or transcripts.
